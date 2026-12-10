"""OMNIA — Billing API endpoints (Stripe checkout, portal, webhook, credits).

M4.S3/S4 — Stripe integrato in test mode (claimable sandbox Emergent).
Il Founder claimerà l'account tramite `onboarding_url` (vedi /app/memory/STRIPE_ONBOARDING.md)
per passare a live mode. Nessuna modifica di codice richiesta.

No brand mentions (D-051) — pricing rispetta LAUNCH_PLANS di plans.py.
"""
import hashlib
import logging
import os
from datetime import datetime, timezone
from typing import Optional

import stripe
from fastapi import APIRouter, Depends, Header, HTTPException, Request

from shared.auth.dependencies import get_current_user, require_roles, require_roles_exact
from shared.auth.tenant import optional_agency_id, require_agency
from shared.db.connection import Database

# D-193: central wallet mutate/read admin — Main Admin binding after exact roles.
# branch_admin/agent are NOT on this gate (they use GET /wallet/organization only).
_WALLET_ADMIN_AUTH = require_roles_exact(
    "super_admin", "agency_admin", "group_admin"
)
# Backward-compat alias (tests / imports): same as admin gate after D-193 harden.
_WALLET_AUTH = _WALLET_ADMIN_AUTH
_OPS_SUPER = require_roles_exact("super_admin")

from apps.billing.plans import (
    get_active_catalog, get_plan, CREDIT_PACKAGES, CREDIT_COSTS,
    STORAGE_ADDONS, STORAGE_INCLUDED_GB,
)
from apps.billing.models import (
    CheckoutSessionRequest,
    CreditPurchaseRequest,
    StoragePurchaseRequest,
)

logger = logging.getLogger("omnia.billing")
router = APIRouter(prefix="/billing", tags=["billing"])

stripe.api_key = os.environ.get("STRIPE_SECRET_KEY", "")
STRIPE_WEBHOOK_SECRET = os.environ.get("STRIPE_WEBHOOK_SECRET", "")


def _refresh_stripe_api_key() -> str:
    """Re-read vault/process env (avoid stale import-time key after materialize)."""
    key = (os.environ.get("STRIPE_SECRET_KEY") or "").strip()
    stripe.api_key = key
    return key


def _is_enabled() -> bool:
    key = _refresh_stripe_api_key()
    return (os.environ.get("STRIPE_ENABLED") or "").lower() == "true" and bool(key)


def _guard_enabled() -> None:
    if not _is_enabled():
        raise HTTPException(
            status_code=503,
            detail={"error": "stripe_not_configured",
                    "message": "Billing è in preparazione."},
        )


def _guard_self_serve() -> None:
    """S5 / D-115 — checkout B2B solo se rubinetto O6 aperto (≠ Stripe sandbox)."""
    from shared.billing.self_serve import guard_self_serve

    guard_self_serve()


def _frontend_origin(origin: str) -> str:
    """Normalize FE origin (strip path noise)."""
    o = (origin or "").strip().rstrip("/")
    if "/it/" in o:
        o = o.split("/it/")[0]
    return o.rstrip("/") or "https://www.omniarealestateecosystem.it"


def _build_success_url(origin: str) -> str:
    base = _frontend_origin(origin)
    return f"{base}/it/app/settings/billing?session_id={{CHECKOUT_SESSION_ID}}&ok=1"


def _build_cancel_url(origin: str) -> str:
    base = _frontend_origin(origin)
    return f"{base}/it/app/settings/billing?cancel=1"


def _build_waiting_success_url(origin: str) -> str:
    """D-157 — post-pagamento onboarding → sala d'attesa."""
    base = _frontend_origin(origin)
    return f"{base}/it/app/waiting-activation?session_id={{CHECKOUT_SESSION_ID}}&paid=1"


def _build_waiting_cancel_url(origin: str) -> str:
    base = _frontend_origin(origin)
    return f"{base}/it/app/waiting-activation?cancel=1"


# --------------- Public: plan catalog (no auth) --------------------

@router.get("/plans")
async def list_plans():
    """Public plan listing — usato da landing e Settings > Billing."""
    from shared.dogfood.perimeter import is_h4_purchase_ready

    catalog = get_active_catalog()
    h4_ready = is_h4_purchase_ready()
    return {
        "plans": [p.model_dump() for p in catalog.values()],
        "credit_packages": [pkg.model_dump() for pkg in CREDIT_PACKAGES],
        "storage_addons": [a.model_dump() for a in STORAGE_ADDONS],
        "storage_included_gb": STORAGE_INCLUDED_GB,
        "credit_costs": CREDIT_COSTS,
        "trial_days": 0,
        "onboarding": "guided_demo",
        "demo_contact_email": (os.environ.get("DEMO_CONTACT_EMAIL") or "mcnicastro@gmail.com").strip(),
        "currency": "eur",
        "enabled": _is_enabled(),
        "self_serve_enabled": (
            (os.environ.get("OMNIA_SELF_SERVE_ENABLED") or "").strip().lower() == "true"
        ),
        # D-175 C1 — dual-gate sealed; env flag alone never unlocks UI
        "h4_purchase_ready": h4_ready,
        "mode": os.environ.get("STRIPE_MODE", "test"),
        "publishable_key": os.environ.get("STRIPE_PUBLISHABLE_KEY", ""),
    }


# --------------- Authenticated: subscription lifecycle -----------

@router.get("/subscription")
async def get_subscription(user: dict = Depends(get_current_user)):
    """Current agency subscription state (if any).

    MC-042: su CC non operativo i campi wallet/saldi sono redatti
    (subscription + stato commerciale restano leggibili).
    """
    db = Database.get()
    aid = optional_agency_id(user)
    if not aid:
        return {
            "subscription": None,
            "wallet": {"balance": 0},
            "demo": None,
            "counters": {"sub": None, "credits": None},
        }
    sub = await db.subscriptions.find_one({"agency_id": aid}, {"_id": 0})
    wallet = await db.credit_wallets.find_one({"agency_id": aid}, {"_id": 0})
    agency = await db.agencies.find_one({"id": aid}, {"_id": 0})
    cc = None
    cc_id = (agency or {}).get("commercial_customer_id") or (sub or {}).get(
        "commercial_customer_id"
    )
    if cc_id:
        cc = await db.commercial_customers.find_one({"id": cc_id}, {"_id": 0})
    from shared.billing.counters import subscription_counter, wallet_counter
    from shared.billing.main_admin_service import cc_is_wallet_operable
    from shared.billing.self_serve import is_self_serve_enabled
    from shared.demo_story import build_demo_status

    w = wallet or {"agency_id": aid, "balance": 0}
    # Deny-by-default: senza CC identificabile/operabile non esporre saldi
    if not cc_id:
        redact_reason = "commercial_customer_required"
        wallet_operable = False
    elif not cc:
        redact_reason = "commercial_customer_not_found"
        wallet_operable = False
    elif not cc_is_wallet_operable(cc):
        redact_reason = "cc_not_operable"
        wallet_operable = False
    else:
        redact_reason = None
        wallet_operable = True
    if not wallet_operable:
        w = {
            "agency_id": aid,
            "redacted": True,
            "reason": redact_reason,
        }
        credits_counter = {
            "redacted": True,
            "reason": redact_reason,
        }
    else:
        credits_counter = wallet_counter(w)
    return {
        "subscription": sub,
        "wallet": w,
        "commercial_customer": (
            {
                "id": cc.get("id"),
                "commercial_status": cc.get("commercial_status"),
                "operational_status": cc.get("operational_status"),
                "stripe_customer_id": cc.get("stripe_customer_id"),
                "first_paid_activated_at": cc.get("first_paid_activated_at"),
                "founder_period_ends_at": cc.get("founder_period_ends_at"),
                "catalog_version_id": (sub or {}).get("catalog_version_id"),
            }
            if cc
            else None
        ),
        "demo": build_demo_status(agency, self_serve_enabled=is_self_serve_enabled()),
        "counters": {
            "sub": subscription_counter(sub),
            "credits": credits_counter,
        },
    }


@router.get("/demo-status")
async def demo_status(user: dict = Depends(get_current_user)):
    """S7 — stato sandbox demo story (giorni prova / scadenza → Acquista)."""
    db = Database.get()
    aid = optional_agency_id(user)
    if not aid:
        raise HTTPException(
            status_code=400,
            detail={"error": "agency_required", "code": "agency_required",
                    "message": "Serve un'agenzia attiva."},
        )
    agency = await db.agencies.find_one({"id": aid}, {"_id": 0})
    from shared.billing.self_serve import is_self_serve_enabled
    from shared.demo_story import build_demo_status

    return build_demo_status(agency, self_serve_enabled=is_self_serve_enabled())


@router.post("/checkout")
async def create_checkout(
    payload: CheckoutSessionRequest,
    request: Request,
    user: dict = Depends(require_roles_exact("super_admin", "agency_admin", "group_admin")),
):
    """Create a Stripe Checkout session for a subscription tier.

    W3: subscription is a CommercialCustomer commercial act — Main Admin only
    (branch_admin must not inherit via agency_admin alias).
    """
    _guard_enabled()
    agency_id = require_agency(user)
    db = Database.get()
    agency = await db.agencies.find_one(
        {"id": agency_id}, {"_id": 0, "activation_status": 1, "preferred_plan_tier": 1}
    )
    # D-157: primo abbonamento mentre CRM pending = checkout onboarding (anche se self-serve OFF)
    pending_onboarding = (agency or {}).get("activation_status") == "pending"
    if not pending_onboarding:
        _guard_self_serve()
    plan_tier = (payload.plan_tier or (agency or {}).get("preferred_plan_tier") or "pro").strip().lower()
    plan = get_plan(plan_tier)  # type: ignore[arg-type]
    if not plan:
        raise HTTPException(status_code=400, detail="unknown_plan_tier")

    # B04-I — CommercialCustomer + stable Stripe Customer (DES-01)
    from shared.billing.plan_catalog import (
        CATALOG_VERSION_ID,
        ensure_plan_catalog_version,
        resolve_pricing_phase_for_customer,
        snapshot_commercial_terms,
    )
    from shared.billing.stripe_customer_service import (
        get_or_create_stripe_customer,
        resolve_commercial_customer_for_agency,
    )
    from shared.billing import main_admin_service as mas

    cc = await resolve_commercial_customer_for_agency(db, agency_id)
    if user.get("role") != "super_admin":
        await mas.assert_is_main_admin_of(
            db, user, cc["id"], for_mutation=True, require_wallet_operable=False
        )
    await ensure_plan_catalog_version(db)
    stripe_customer_id = await get_or_create_stripe_customer(
        db, cc, email=user.get("email") or "", name=cc.get("legal_name")
    )
    pricing_phase = resolve_pricing_phase_for_customer(
        first_paid_activated_at=cc.get("first_paid_activated_at"),
    )
    terms = snapshot_commercial_terms(
        tier=plan.tier,
        billing_cycle=payload.billing_cycle,
        pricing_phase=pricing_phase,
        catalog_version_id=CATALOG_VERSION_ID,
    )

    lookup_key = f"{plan.tier}_{payload.billing_cycle}"
    prices = stripe.Price.list(lookup_keys=[lookup_key], active=True, limit=1).data
    if not prices:
        raise HTTPException(
            status_code=503,
            detail=f"price_not_found:{lookup_key} — run setup_stripe.py",
        )
    price = prices[0]

    fe_origin = payload.success_url or os.environ.get("FRONTEND_URL") or str(request.base_url)
    if pending_onboarding:
        success_url = _build_waiting_success_url(fe_origin)
        cancel_url = payload.cancel_url or _build_waiting_cancel_url(fe_origin)
    else:
        success_url = _build_success_url(fe_origin)
        cancel_url = payload.cancel_url or _build_cancel_url(fe_origin)

    try:
        sub_meta = {
            "agency_id": agency_id or "",
            "commercial_customer_id": cc["id"],
            "user_id": user["id"],
            "tier": plan.tier,
            "billing_cycle": payload.billing_cycle,
            "kind": "subscription",
            "onboarding": "1" if pending_onboarding else "0",
            "catalog_version_id": CATALOG_VERSION_ID,
            "pricing_phase": pricing_phase,
        }
        session_kwargs = dict(
            line_items=[{"price": price.id, "quantity": 1}],
            mode="subscription",
            success_url=success_url,
            cancel_url=cancel_url,
            customer=stripe_customer_id,
            metadata=sub_meta,
            # D-167: metadata anche sulla Subscription → invoice.paid risolve agency/tier
            subscription_data={"metadata": sub_meta},
        )
        # D-080: no self-serve trial — demo guidata prima dell'abbonamento
        if plan.trial_days and plan.trial_days > 0:
            session_kwargs["subscription_data"]["trial_period_days"] = plan.trial_days
        session = stripe.checkout.Session.create(**session_kwargs)
    except stripe.error.StripeError as e:
        logger.exception("stripe checkout error: %s", e)
        raise HTTPException(status_code=502, detail={"stripe_error": str(e)})

    # persist payment_transactions BEFORE returning
    now = datetime.now(timezone.utc).isoformat()
    await db.payment_transactions.insert_one({
        "session_id": session.id,
        "agency_id": agency_id,
        "commercial_customer_id": cc["id"],
        "user_id": user["id"],
        "lookup_key": lookup_key,
        "amount": (price.unit_amount or 0) / 100.0,
        "currency": price.currency,
        "kind": "subscription",
        "tier": plan.tier,
        "billing_cycle": payload.billing_cycle,
        "catalog_version_id": CATALOG_VERSION_ID,
        "commercial_terms": terms,
        "stripe_customer_id": stripe_customer_id,
        "status": "initiated",
        "payment_status": "pending",
        "created_at": now,
        "updated_at": now,
    })
    return {
        "checkout_url": session.url,
        "session_id": session.id,
        "commercial_customer_id": cc["id"],
        "stripe_customer_id": stripe_customer_id,
        "catalog_version_id": CATALOG_VERSION_ID,
    }


@router.get("/purchase-context")
async def purchase_context(user: dict = Depends(get_current_user)):
    """D-175 C5 — CommercialCustomers where the user is nominated Main Admin.

    Supports MA without Membership (no active agency) selecting a CC for H4 purchase.
    """
    db = Database.get()
    cursor = db.commercial_customers.find(
        {"main_admin_user_id": user["id"]},
        {
            "_id": 0,
            "id": 1,
            "legal_name": 1,
            "vat_number_normalized": 1,
            "commercial_status": 1,
            "operational_status": 1,
            "stripe_customer_id": 1,
        },
    )
    ccs = await cursor.to_list(50)
    return {
        "commercial_customers": ccs,
        "active_agency_id": optional_agency_id(user),
        "role": user.get("role"),
    }


@router.post("/credits/purchase")
async def buy_credits(
    payload: CreditPurchaseRequest,
    request: Request,
    user: dict = Depends(get_current_user),
):
    """Buy a credit package (one-off) — D-175 C5 Main Admin + CC only.

    Order (rev.2.2): H4 → package → SA/MA auth → service guards → Stripe.
    DENY ⇒ zero Stripe calls (Price/Customer/Session/helpers).
    Does not credit wallet (C6) and does not mint H4 sealed.
    """
    from shared.billing.main_admin_service import authorize_h4_purchase
    from shared.billing.stripe_customer_service import get_or_create_stripe_customer
    from shared.dogfood.perimeter import guard_h4_purchase_or_raise

    guard_h4_purchase_or_raise()

    pkg = next((p for p in CREDIT_PACKAGES if p.key == payload.package_key), None)
    if not pkg:
        raise HTTPException(status_code=400, detail="unknown_package")

    db = Database.get()
    # Commercial auth BEFORE service/Stripe (DENY must not skip MA for soft/hard service blocks)
    cc = await authorize_h4_purchase(
        db,
        user,
        payload.commercial_customer_id,
        agency_id=payload.agency_id,
    )
    _guard_enabled()
    _guard_self_serve()
    ctx_agency = (payload.agency_id or "").strip() or None

    # Stripe only after ALLOW
    prices = stripe.Price.list(lookup_keys=[pkg.key], active=True, limit=1).data
    if not prices:
        raise HTTPException(status_code=503, detail=f"price_not_found:{pkg.key}")
    price = prices[0]

    stripe_customer_id = await get_or_create_stripe_customer(
        db, cc, email=user.get("email") or "", name=cc.get("legal_name")
    )
    # Do not trust client success_url/cancel_url (open-redirect / phishing).
    origin = os.environ.get("FRONTEND_URL") or str(request.base_url)
    meta = {
        "commercial_customer_id": cc["id"],
        "stripe_customer_id": stripe_customer_id,
        "agency_id": ctx_agency or "",
        "user_id": user["id"],
        "package_key": pkg.key,
        "credits": str(pkg.credits),
        "kind": "credits_topup",
    }
    try:
        session = stripe.checkout.Session.create(
            line_items=[{"price": price.id, "quantity": 1}],
            mode="payment",
            success_url=_build_success_url(origin),
            cancel_url=_build_cancel_url(origin),
            customer=stripe_customer_id,
            metadata=meta,
        )
    except stripe.error.StripeError as e:
        logger.exception("stripe checkout credits error: %s", e)
        raise HTTPException(status_code=502, detail={"stripe_error": str(e)})

    now = datetime.now(timezone.utc).isoformat()
    await db.payment_transactions.insert_one({
        "session_id": session.id,
        "commercial_customer_id": cc["id"],
        "stripe_customer_id": stripe_customer_id,
        "agency_id": ctx_agency,
        "user_id": user["id"],
        "lookup_key": pkg.key,
        "amount": pkg.price_eur,
        "currency": price.currency,
        "kind": "credits_topup",
        "credits": pkg.credits,
        "status": "initiated",
        "payment_status": "pending",
        "created_at": now,
        "updated_at": now,
    })
    return {
        "checkout_url": session.url,
        "session_id": session.id,
        "commercial_customer_id": cc["id"],
        "stripe_customer_id": stripe_customer_id,
    }


@router.post("/storage/purchase")
async def buy_storage(
    payload: StoragePurchaseRequest,
    request: Request,
    user: dict = Depends(get_current_user),
):
    """Buy archive storage addon — D-175 C5 Main Admin + CC only (C5-D03 tx binding).

    Create-session only (C5). Post-pay storage SoT = CC.storage_extra_gb (C6).
    """
    from shared.billing.main_admin_service import authorize_h4_purchase
    from shared.billing.stripe_customer_service import get_or_create_stripe_customer
    from shared.dogfood.perimeter import guard_h4_purchase_or_raise

    from shared.billing.self_serve import is_self_serve_enabled

    guard_h4_purchase_or_raise()

    addon = next((a for a in STORAGE_ADDONS if a.key == payload.package_key), None)
    if not addon:
        raise HTTPException(status_code=400, detail="unknown_storage_addon")

    db = Database.get()
    # Auth FIRST — soft assistito paths must not bypass Main Admin / SA DENY
    cc = await authorize_h4_purchase(
        db,
        user,
        payload.commercial_customer_id,
        agency_id=payload.agency_id,
    )
    ctx_agency = (payload.agency_id or "").strip() or None

    if not _is_enabled():
        return {
            "ok": False,
            "stripe_required": True,
            "message": (
                f"Per aggiungere {addon.gb} GB (€{addon.price_eur:.0f}/mese) "
                "completa il pagamento da Piano & Crediti quando Stripe è attivo, "
                "oppure contatta il supporto OMNIA."
            ),
            "addon": addon.model_dump(),
            "demo_contact_email": (os.environ.get("DEMO_CONTACT_EMAIL") or "[REDACTED]").strip(),
            "commercial_customer_id": cc["id"],
        }

    if not is_self_serve_enabled():
        return {
            "ok": False,
            "self_serve_blocked": True,
            "message": (
                f"Self-serve non aperto (D-115 / O6). Per +{addon.gb} GB "
                f"(€{addon.price_eur:.0f}/mese) richiedi provisioning assistito."
            ),
            "addon": addon.model_dump(),
            "demo_contact_email": (os.environ.get("DEMO_CONTACT_EMAIL") or "[REDACTED]").strip(),
            "commercial_customer_id": cc["id"],
        }

    lookup = f"{addon.key}_monthly"
    prices = stripe.Price.list(lookup_keys=[lookup, addon.key], active=True, limit=2).data
    if not prices:
        raise HTTPException(status_code=503, detail=f"price_not_found:{lookup}")
    price = prices[0]

    stripe_customer_id = await get_or_create_stripe_customer(
        db, cc, email=user.get("email") or "", name=cc.get("legal_name")
    )
    # Do not trust client success_url/cancel_url (open-redirect / phishing).
    origin = os.environ.get("FRONTEND_URL") or str(request.base_url)
    meta = {
        "commercial_customer_id": cc["id"],
        "stripe_customer_id": stripe_customer_id,
        "agency_id": ctx_agency or "",
        "user_id": user["id"],
        "package_key": addon.key,
        "storage_gb": str(addon.gb),
        "kind": "storage_addon",
    }
    try:
        session = stripe.checkout.Session.create(
            line_items=[{"price": price.id, "quantity": 1}],
            mode="subscription",
            success_url=_build_success_url(origin),
            cancel_url=_build_cancel_url(origin),
            customer=stripe_customer_id,
            metadata=meta,
        )
    except stripe.error.StripeError as e:
        logger.exception("stripe checkout storage error: %s", e)
        raise HTTPException(status_code=502, detail={"stripe_error": str(e)})

    now = datetime.now(timezone.utc).isoformat()
    await db.payment_transactions.insert_one({
        "session_id": session.id,
        "commercial_customer_id": cc["id"],
        "stripe_customer_id": stripe_customer_id,
        "agency_id": ctx_agency,
        "user_id": user["id"],
        "lookup_key": addon.key,
        "amount": addon.price_eur,
        "currency": price.currency,
        "kind": "storage_addon",
        "storage_gb": addon.gb,
        "status": "initiated",
        "payment_status": "pending",
        "created_at": now,
        "updated_at": now,
    })
    return {
        "checkout_url": session.url,
        "session_id": session.id,
        "commercial_customer_id": cc["id"],
        "stripe_customer_id": stripe_customer_id,
    }


def _stripe_sub_period_iso(sub_obj) -> tuple:
    """Stripe API 2025+: period lives on subscription items, not root.

    Returns (current_period_start_iso|None, current_period_end_iso|None).
    """
    start = None
    end = None
    try:
        raw = sub_obj.to_dict() if hasattr(sub_obj, "to_dict") else dict(sub_obj)
    except Exception:
        raw = {}
    start = raw.get("current_period_start")
    end = raw.get("current_period_end")
    if start is None or end is None:
        items = ((raw.get("items") or {}) if isinstance(raw, dict) else {}).get("data") or []
        if items:
            start = start if start is not None else items[0].get("current_period_start")
            end = end if end is not None else items[0].get("current_period_end")
    def _iso(ts):
        if not ts:
            return None
        try:
            return datetime.fromtimestamp(int(ts), tz=timezone.utc).isoformat()
        except Exception:
            return None
    return _iso(start), _iso(end)


@router.get("/status/{session_id}")
async def get_session_status(session_id: str, user: dict = Depends(get_current_user)):
    """Frontend polling on success page. Auth-bound (H15): only the initiating
    user/agency (or super_admin) can read the transaction status."""
    db = Database.get()
    record = await db.payment_transactions.find_one(
        {"session_id": session_id},
        {"_id": 0, "session_id": 1, "status": 1, "payment_status": 1, "kind": 1,
         "tier": 1, "credits": 1, "user_id": 1, "agency_id": 1, "applied_at": 1,
         "stripe_subscription_id": 1},
    )
    if not record:
        raise HTTPException(status_code=404, detail="transaction_not_found")
    if user.get("role") != "super_admin":
        if record.get("user_id") != user["id"] and record.get("agency_id") not in (user.get("agency_ids") or []):
            raise HTTPException(status_code=403, detail="forbidden")
    record.pop("user_id", None)
    record.pop("agency_id", None)

    # Webhook fallback: if still pending, ask Stripe directly.
    if record.get("payment_status") != "paid":
        try:
            s = stripe.checkout.Session.retrieve(session_id)
            if s.payment_status == "paid" or s.status == "complete":
                now = datetime.now(timezone.utc).isoformat()
                await db.payment_transactions.update_one(
                    {"session_id": session_id, "payment_status": {"$ne": "paid"}},
                    {"$set": {"status": "completed", "payment_status": "paid",
                              "stripe_subscription_id": s.subscription,
                              "stripe_payment_intent_id": s.payment_intent,
                              "updated_at": now}},
                )
                session_customer = getattr(s, "customer", None) or None
                if isinstance(session_customer, dict):
                    session_customer = session_customer.get("id")
                await _apply_session_side_effects(
                    session_id, session_customer=session_customer
                )
                record = await db.payment_transactions.find_one(
                    {"session_id": session_id},
                    {"_id": 0, "session_id": 1, "status": 1, "payment_status": 1,
                     "kind": 1, "tier": 1, "credits": 1, "applied_at": 1},
                )
        except stripe.error.StripeError:
            pass
    elif not record.get("applied_at"):
        # Paid ma side-effect fallito → riprova; retrieve customer for matching
        session_customer = None
        try:
            s = stripe.checkout.Session.retrieve(session_id)
            session_customer = getattr(s, "customer", None) or None
            if isinstance(session_customer, dict):
                session_customer = session_customer.get("id")
        except stripe.error.StripeError:
            pass
        await _apply_session_side_effects(
            session_id, session_customer=session_customer
        )
        record = await db.payment_transactions.find_one(
            {"session_id": session_id},
            {"_id": 0, "session_id": 1, "status": 1, "payment_status": 1,
             "kind": 1, "tier": 1, "credits": 1, "applied_at": 1},
        )
    return record


@router.post("/portal")
async def customer_portal(request: Request, user: dict = Depends(get_current_user)):
    """Return a Stripe Customer Portal link — reuse CommercialCustomer Stripe Customer (DES-01)."""
    _guard_enabled()
    db = Database.get()
    agency_id = require_agency(user)
    from shared.billing.stripe_customer_service import resolve_commercial_customer_for_agency

    stripe_customer_id = None
    try:
        cc = await resolve_commercial_customer_for_agency(db, agency_id)
        stripe_customer_id = (cc.get("stripe_customer_id") or "").strip() or None
    except HTTPException:
        cc = None
    if not stripe_customer_id:
        sub = await db.subscriptions.find_one(
            {"agency_id": agency_id}, {"stripe_customer_id": 1}
        )
        stripe_customer_id = (sub or {}).get("stripe_customer_id")
    if not stripe_customer_id:
        raise HTTPException(status_code=400, detail="no_stripe_customer")
    origin = str(request.base_url).rstrip("/")
    try:
        portal = stripe.billing_portal.Session.create(
            customer=stripe_customer_id,
            return_url=f"{origin}/it/app/settings/billing",
        )
    except stripe.error.StripeError as e:
        raise HTTPException(status_code=502, detail={"stripe_error": str(e)})
    return {
        "portal_url": portal.url,
        "stripe_customer_id": stripe_customer_id,
        "commercial_customer_id": (cc or {}).get("id") if cc else None,
    }


# --------------- Webhook (signature-verified) --------------------

async def _apply_session_side_effects(
    session_id: str,
    *,
    session_customer: str | None = None,
) -> None:
    """Apply paid checkout side-effects.

    D-175 C6: credits_topup / storage_addon → central CC (claim + match + no auto-alloc).
    Subscription path remains agency-scoped (outside H4 topup).
    ``session_customer`` = Checkout Session.customer (webhook obj or Session.retrieve).
    """
    db = Database.get()
    tx = await db.payment_transactions.find_one({"session_id": session_id})
    if not tx or tx.get("payment_status") != "paid":
        return

    kind = tx.get("kind")
    if kind in ("credits_topup", "storage_addon"):
        from shared.billing.checkout_fulfillment import apply_h4_session_side_effects

        await apply_h4_session_side_effects(
            db,
            session_id,
            session_customer=session_customer,
            require_session_customer=True,
        )
        return

    if tx.get("applied_at"):
        return
    now = datetime.now(timezone.utc).isoformat()

    if kind == "subscription":
        # Load Stripe subscription for period info
        agency_id = tx.get("agency_id")
        if not agency_id:
            return
        stripe_sub_id = tx.get("stripe_subscription_id")
        stripe_customer_id = tx.get("stripe_customer_id")
        commercial_customer_id = tx.get("commercial_customer_id")
        current_period_start = None
        current_period_end = None
        status = "active"
        if stripe_sub_id:
            try:
                s = stripe.Subscription.retrieve(stripe_sub_id)
                stripe_customer_id = getattr(s, "customer", None) or stripe_customer_id
                status = getattr(s, "status", None) or "active"
                current_period_start, current_period_end = _stripe_sub_period_iso(s)
                md = getattr(s, "metadata", None) or {}
                if not commercial_customer_id:
                    commercial_customer_id = md.get("commercial_customer_id")
            except stripe.error.StripeError:
                pass
            except Exception as exc:  # noqa: BLE001 — non bloccare grant/finalize
                logger.warning("stripe sub period parse failed: %s", exc)

        if not commercial_customer_id:
            agency = await db.agencies.find_one(
                {"id": agency_id}, {"commercial_customer_id": 1}
            )
            commercial_customer_id = (agency or {}).get("commercial_customer_id")

        terms = tx.get("commercial_terms")
        catalog_version_id = tx.get("catalog_version_id")
        if commercial_customer_id and stripe_customer_id:
            from shared.billing.stripe_customer_service import (
                attach_stripe_customer_id_if_missing,
                mark_first_paid_activation,
            )

            await attach_stripe_customer_id_if_missing(
                db, commercial_customer_id, stripe_customer_id
            )
            await mark_first_paid_activation(db, commercial_customer_id)

        await db.subscriptions.update_one(
            {"agency_id": agency_id},
            {"$set": {
                "agency_id": agency_id,
                "commercial_customer_id": commercial_customer_id,
                "tier": tx.get("tier"),
                "stripe_customer_id": stripe_customer_id,
                "stripe_subscription_id": stripe_sub_id,
                "status": status,
                "stripe_status": status,
                "current_period_start": current_period_start,
                "current_period_end": current_period_end,
                "cancel_at_period_end": False,
                "commercial_terms": terms,
                "catalog_version_id": catalog_version_id,
                "updated_at": now,
            }, "$setOnInsert": {"id": __import__("uuid").uuid4().hex, "created_at": now}},
            upsert=True,
        )
        logger.info(
            "Subscription applied: agency=%s cc=%s tier=%s",
            agency_id,
            commercial_customer_id,
            tx.get("tier"),
        )
        # D-163 — auto-Attiva se KYC match; altrimenti pending (D-162)
        try:
            from shared.auth.kyc_auto_activate import maybe_finalize_agency_onboarding

            await maybe_finalize_agency_onboarding(db, agency_id)
        except Exception as exc:  # noqa: BLE001
            logger.warning("finalize after subscription failed: %s", exc)

        await db.payment_transactions.update_one(
            {"session_id": session_id},
            {"$set": {"applied_at": now}},
        )


@router.post("/webhook")
async def stripe_webhook(request: Request):
    """Stripe webhook handler with signature verification."""
    if not _is_enabled():
        raise HTTPException(status_code=503, detail="stripe_not_configured")
    if not STRIPE_WEBHOOK_SECRET:
        raise HTTPException(status_code=503, detail="webhook_secret_missing")

    payload = await request.body()
    sig = request.headers.get("stripe-signature", "")
    try:
        event = stripe.Webhook.construct_event(payload, sig, STRIPE_WEBHOOK_SECRET)
    except (ValueError, stripe.error.SignatureVerificationError) as e:
        logger.warning("webhook invalid sig: %s", e)
        try:
            from shared.ops_alerts import record_alert
            await record_alert(
                kind="stripe_webhook",
                severity="error",
                message="Webhook Stripe: firma non valida",
                meta={"error": str(e)[:200]},
            )
        except Exception:
            pass
        raise HTTPException(status_code=400, detail="invalid_signature")

    db = Database.get()
    obj = event["data"]["object"]
    etype = event["type"]
    now = datetime.now(timezone.utc).isoformat()

    if etype == "checkout.session.completed":
        session_id = obj["id"]
        await db.payment_transactions.update_one(
            {"session_id": session_id, "payment_status": {"$ne": "paid"}},
            {"$set": {"status": "completed",
                      "payment_status": obj.get("payment_status", "paid"),
                      "stripe_subscription_id": obj.get("subscription"),
                      "stripe_payment_intent_id": obj.get("payment_intent"),
                      "updated_at": now}},
        )
        # C6 — pass Session.customer for Stripe↔CC matching
        session_customer = obj.get("customer")
        if isinstance(session_customer, dict):
            session_customer = session_customer.get("id")
        await _apply_session_side_effects(
            session_id, session_customer=session_customer
        )
        # Cap. 21 · B2C one-shot (valuator UNI PDF, staging, legal — future)
        md = obj.get("metadata") or {}
        if md.get("b2c_product_key"):
            from apps.billing.b2c_checkout import apply_b2c_purchase_side_effects
            await apply_b2c_purchase_side_effects(obj)

    elif etype == "customer.subscription.updated":
        # DES-02: mirror Stripe onto stripe_status/status only — do NOT mutate
        # CommercialCustomer.commercial_status / operational_status here (Slice B04-V).
        agency_id = (obj.get("metadata") or {}).get("agency_id")
        current_period_start, current_period_end = _stripe_sub_period_iso(obj)
        upd = {
            "status": obj.get("status"),
            "stripe_status": obj.get("status"),
            "current_period_start": current_period_start,
            "current_period_end": current_period_end,
            "cancel_at_period_end": obj.get("cancel_at_period_end", False),
            "updated_at": now,
        }
        cc_id = (obj.get("metadata") or {}).get("commercial_customer_id")
        if cc_id:
            upd["commercial_customer_id"] = cc_id
        q = {"stripe_subscription_id": obj["id"]} if not agency_id else {"agency_id": agency_id}
        await db.subscriptions.update_one(q, {"$set": upd})

    elif etype == "invoice.paid":
        # Upsert: sync Founder Ops può già aver importato la stessa invoice.
        from shared.billing.plan_credits import (
            grant_plan_credits_from_stripe_invoice,
            resolve_agency_id_for_invoice,
        )

        inv_desc = obj.get("description")
        if not inv_desc:
            lines = obj.get("lines") or {}
            line_rows = lines.get("data") if isinstance(lines, dict) else []
            if line_rows:
                inv_desc = line_rows[0].get("description")
        agency_id_inv = (obj.get("metadata") or {}).get("agency_id") or None
        if not agency_id_inv:
            try:
                agency_id_inv = await resolve_agency_id_for_invoice(db, obj)
            except Exception:  # noqa: BLE001
                agency_id_inv = None
        inv_doc = {
            "agency_id": agency_id_inv,
            "stripe_invoice_id": obj["id"],
            "number": obj.get("number"),
            "customer_email": obj.get("customer_email"),
            "customer_name": obj.get("customer_name"),
            "description": inv_desc,
            "amount_paid": (obj.get("amount_paid") or 0) / 100.0,
            "amount_due": (obj.get("amount_due") or 0) / 100.0,
            "currency": obj.get("currency", "eur"),
            "status": "paid",
            "billing_reason": obj.get("billing_reason"),
            "hosted_invoice_url": obj.get("hosted_invoice_url"),
            "pdf_url": obj.get("invoice_pdf"),
            "period_start": datetime.fromtimestamp(obj["period_start"], tz=timezone.utc).isoformat() if obj.get("period_start") else None,
            "period_end": datetime.fromtimestamp(obj["period_end"], tz=timezone.utc).isoformat() if obj.get("period_end") else None,
            "updated_at": now,
        }
        existing = await db.invoices.find_one({"stripe_invoice_id": obj["id"]})
        if existing:
            await db.invoices.update_one({"stripe_invoice_id": obj["id"]}, {"$set": inv_doc})
        else:
            inv_doc["id"] = __import__("uuid").uuid4().hex
            inv_doc["created_at"] = now
            await db.invoices.insert_one(inv_doc)

        # D-167 — crediti listino piano a ogni invoice abbonamento (primo + rinnovo)
        try:
            grant = await grant_plan_credits_from_stripe_invoice(
                db, obj, agency_id=agency_id_inv
            )
            if grant.get("ok") and not grant.get("skipped"):
                logger.info(
                    "invoice.paid plan credits: agency=%s +%s",
                    grant.get("agency_id"),
                    grant.get("credits_added"),
                )
            elif grant.get("skipped"):
                logger.info(
                    "invoice.paid plan credits skipped: %s invoice=%s",
                    grant.get("skipped"),
                    obj.get("id"),
                )
        except Exception as exc:  # noqa: BLE001
            logger.warning("invoice.paid plan credits failed: %s", exc)

        # MC-055 — saldo / invoice.paid → riattivazione CC se sospeso
        try:
            from shared.billing.commercial_access import reactivate_cc_on_full_payment

            cc_id_paid = (obj.get("metadata") or {}).get("commercial_customer_id")
            if not cc_id_paid and agency_id_inv:
                agency_paid = await db.agencies.find_one(
                    {"id": agency_id_inv}, {"commercial_customer_id": 1}
                )
                cc_id_paid = (agency_paid or {}).get("commercial_customer_id")
            if cc_id_paid:
                await reactivate_cc_on_full_payment(
                    db,
                    cc_id_paid,
                    exclude_stripe_invoice_id=obj.get("id"),
                )
        except Exception as exc:  # noqa: BLE001
            logger.warning("invoice.paid reactivate failed: %s", exc)

    elif etype == "invoice.payment_failed":
        stripe_sub_id = obj.get("subscription")
        if stripe_sub_id:
            await db.subscriptions.update_one(
                {"stripe_subscription_id": stripe_sub_id},
                {
                    "$set": {
                        "status": "past_due",
                        "payment_failed_at": now,
                        "updated_at": now,
                    }
                },
            )
        try:
            from shared.ops_alerts import record_alert
            await record_alert(
                kind="stripe_payment",
                severity="error",
                message="Pagamento Stripe fallito (invoice.payment_failed)",
                meta={"subscription": stripe_sub_id or "", "invoice": obj.get("id")},
            )
        except Exception:
            pass

    elif etype in ("checkout.session.expired", "checkout.session.async_payment_failed"):
        session_id = obj["id"]
        await db.payment_transactions.update_one(
            {"session_id": session_id},
            {"$set": {"status": "failed", "payment_status": "failed", "updated_at": now}},
        )

    elif etype == "customer.subscription.deleted":
        # Mirror cancel only — do NOT auto-mutate CommercialCustomer operational status.
        # FIX-01: primary key is Stripe subscription id. agency_id is fallback ONLY
        # when obj.id is missing — never cancel a newer active sub via stale agency match.
        sub_id = obj.get("id")
        meta = obj.get("metadata") or {}
        agency_id = meta.get("agency_id")
        cc_id = meta.get("commercial_customer_id")
        upd = {
            "status": "canceled",
            "stripe_status": "canceled",
            "canceled_at": now,
            "updated_at": now,
        }
        if cc_id:
            upd["commercial_customer_id"] = cc_id

        if sub_id:
            q: dict = {"stripe_subscription_id": sub_id}
            row = await db.subscriptions.find_one(q, {"_id": 0})
            if row and cc_id and row.get("commercial_customer_id") and row["commercial_customer_id"] != cc_id:
                logger.warning(
                    "subscription.deleted incoherent CC: sub=%s row_cc=%s event_cc=%s",
                    sub_id,
                    row.get("commercial_customer_id"),
                    cc_id,
                )
                return {"received": True, "ignored": "incoherent_commercial_customer"}
            if row and agency_id and row.get("agency_id") and row["agency_id"] != agency_id:
                logger.warning(
                    "subscription.deleted incoherent agency: sub=%s row_ag=%s event_ag=%s",
                    sub_id,
                    row.get("agency_id"),
                    agency_id,
                )
                return {"received": True, "ignored": "incoherent_agency"}
            # Idempotent: already canceled → no-op side effects
            if row and row.get("status") == "canceled" and row.get("stripe_status") == "canceled":
                return {"received": True, "idempotent": True}
            await db.subscriptions.update_one(q, {"$set": upd})
        elif agency_id:
            # Controlled fallback — only if no Stripe subscription id on the event.
            logger.warning(
                "subscription.deleted missing sub id; fallback agency_id=%s", agency_id
            )
            await db.subscriptions.update_one({"agency_id": agency_id}, {"$set": upd})
        else:
            logger.warning("subscription.deleted missing identifiers; ignored")
            return {"received": True, "ignored": "missing_identifiers"}

    return {"received": True}


# --------------- B04-II / H2 Main Admin Wallet API --------------------

async def _authorize_wallet_admin(
    db,
    user: dict,
    *,
    agency_id: Optional[str],
    commercial_customer_id: Optional[str],
    for_mutation: bool,
    extraordinary_reason: Optional[str] = None,
    organization_id: Optional[str] = None,
    amount: Optional[int] = None,
    operation: str = "wallet_admin",
) -> str:
    """Return cc_id after Main Admin (or D07 emergency) authorization.

    MC-042: ogni accesso operativo al wallet (read o mutate) richiede CC operable.
    """
    from shared.billing import main_admin_service as mas

    cc_id = await mas.resolve_wallet_cc_id(
        db,
        user,
        agency_id=agency_id,
        commercial_customer_id=commercial_customer_id,
    )
    # MC-042 — deny wallet operativo su CC non operable (anche Super Admin read)
    await mas.assert_cc_wallet_operable(
        db,
        cc_id,
        actor_user_id=user.get("id"),
        operation=operation,
    )
    if user.get("role") == "super_admin" and for_mutation:
        # D07 — ordinary Main Admin path preferred; emergency only with reason
        if extraordinary_reason:
            await mas.assert_super_admin_emergency_mutate(
                db,
                user,
                cc_id,
                reason=extraordinary_reason,
                organization_id=organization_id,
                amount=amount,
                operation=operation,
            )
            return cc_id
        # Super Admin without emergency reason: allow read-only elsewhere; mutate denied
        # unless they are also the nominated Main Admin
        try:
            await mas.assert_is_main_admin_of(
                db,
                user,
                cc_id,
                for_mutation=for_mutation,
                require_wallet_operable=True,
            )
            return cc_id
        except HTTPException as exc:
            if isinstance(exc.detail, dict) and exc.detail.get("error") == "cc_not_operable":
                raise
            raise HTTPException(
                status_code=403,
                detail={"error": "extraordinary_reason_required"},
            )
    if user.get("role") == "super_admin" and not for_mutation:
        # Ops consultation read — solo se CC operable (già gated sopra)
        return cc_id
    await mas.assert_is_main_admin_of(
        db,
        user,
        cc_id,
        for_mutation=for_mutation,
        require_wallet_operable=True,
    )
    return cc_id


def _wallet_idempotency_key(
    payload: dict,
    header_key: Optional[str],
) -> Optional[str]:
    """D-193: prefer Idempotency-Key header, else body.idempotency_key. Legacy = None.

    When routes are invoked outside FastAPI (unit tests), ``Header(...)`` may be
    passed as the default — treat non-str values as absent.
    """
    if not isinstance(header_key, str):
        header_key = None
    raw = (header_key or "").strip() or (str(payload.get("idempotency_key") or "").strip())
    return raw[:200] or None


def _wallet_payload_fingerprint(*parts: object) -> str:
    blob = "|".join("" if p is None else str(p) for p in parts)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:32]


@router.get("/wallet")
async def get_central_wallet(
    commercial_customer_id: Optional[str] = None,
    user: dict = Depends(_WALLET_ADMIN_AUTH),
):
    """Central wallet — Main Admin binding only (D12). Super Admin: read ops."""
    db = Database.get()
    agency_id = optional_agency_id(user)
    cc_id = await _authorize_wallet_admin(
        db,
        user,
        agency_id=agency_id,
        commercial_customer_id=commercial_customer_id,
        for_mutation=False,
        operation="wallet_read",
    )
    from shared.billing.credit_wallet_service import (
        wallet_summary,
        org_spendable_balance,
        user_spendable_balance,
    )

    summary = await wallet_summary(db, cc_id)
    summary["mode"] = "commercial_customer"
    if agency_id:
        summary["organization_spendable"] = await org_spendable_balance(db, agency_id)
        summary["viewer_organization_id"] = agency_id
    summary["commercial_customer_id"] = cc_id
    # Organizations under this CC (for Main Admin UI allocate targets)
    orgs = await db.agencies.find(
        {"commercial_customer_id": cc_id},
        {"_id": 0, "id": 1, "display_name": 1, "name": 1, "slug": 1},
    ).to_list(length=500)
    org_ids = set()
    for org in orgs:
        oid = org.get("id")
        if oid:
            org_ids.add(oid)
        org["spendable"] = await org_spendable_balance(db, oid) if oid else 0
    summary["organizations"] = orgs

    # GTM-06B — collaboratori registrati sul CC (membership ∩ org CC)
    members: list[dict] = []
    if org_ids:
        users = await db.users.find(
            {},
            {
                "_id": 0,
                "id": 1,
                "email": 1,
                "full_name": 1,
                "name": 1,
                "role": 1,
                "agency_ids": 1,
                "is_active": 1,
            },
        ).to_list(length=5000)
        for u in users:
            if u.get("is_active") is False:
                continue
            u_agencies = set(u.get("agency_ids") or [])
            linked = sorted(u_agencies & org_ids)
            if not linked:
                continue
            uid = u.get("id")
            members.append(
                {
                    "id": uid,
                    "email": u.get("email"),
                    "display_name": u.get("full_name") or u.get("name") or u.get("email") or uid,
                    "role": u.get("role"),
                    "organization_ids": linked,
                    "spendable": await user_spendable_balance(db, uid) if uid else 0,
                }
            )
    summary["collaborators"] = members

    # Classify allocations for audit UI
    for a in summary.get("allocations") or []:
        if a.get("assignee_user_id"):
            a["allocation_kind"] = a.get("allocation_kind") or "user"
        else:
            a["allocation_kind"] = a.get("allocation_kind") or "organization"
    return summary


@router.get("/wallet/organization")
async def get_org_wallet(
    user: dict = Depends(require_roles(
        "super_admin", "agency_admin", "group_admin", "branch_admin", "agent"
    )),
):
    """Organization spendable — scoped to require_agency; MC-042 gate su CC."""
    db = Database.get()
    agency_id = require_agency(user)
    from shared.billing import main_admin_service as mas
    from shared.billing.credit_wallet_service import org_spendable_balance

    # Deny-by-default: senza CC collegato → 403 (nessun saldo legacy esposto)
    await mas.assert_agency_wallet_operable(
        db,
        agency_id,
        actor_user_id=user.get("id"),
        operation="org_wallet_read",
    )

    allocs = await db.credit_allocations.find(
        {"organization_id": agency_id}, {"_id": 0}
    ).to_list(length=5000)
    return {
        "organization_id": agency_id,
        "spendable": await org_spendable_balance(db, agency_id),
        "allocations": allocs,
    }


@router.post("/wallet/allocate")
async def allocate_wallet_credits(
    payload: dict,
    user: dict = Depends(_WALLET_ADMIN_AUTH),
    idempotency_key_header: Optional[str] = Header(None, alias="Idempotency-Key"),
):
    """Allocate — Main Admin or Super Admin extraordinary (D07).

    GTM-06B targets (mutually exclusive):
    - ``organization_id`` → quota filiale (org pool)
    - ``user_id`` / ``assignee_user_id`` → quota collaboratore (personale)
      optional ``organization_id`` = filiale di appartenenza; altrimenti prima membership CC

    D-193 idempotency: header ``Idempotency-Key`` or body ``idempotency_key``.
    Legacy requests without key remain allowed (no automatic key).
    No auto-allocate after top-up.
    """
    db = Database.get()
    agency_id = optional_agency_id(user)
    target_org = (payload.get("organization_id") or "").strip()
    target_user = (
        (payload.get("user_id") or payload.get("assignee_user_id") or "").strip()
    )
    amount = int(payload.get("amount") or 0)
    if amount <= 0:
        raise HTTPException(status_code=400, detail="amount_required")
    if target_org and target_user:
        # Allowed: user + org together (org = home membership). Not two destinations.
        pass
    if not target_org and not target_user:
        raise HTTPException(
            status_code=400,
            detail="organization_id_or_user_id_required",
        )
    from shared.billing.credit_wallet_service import (
        allocate_credits,
        assert_user_linked_to_cc,
    )

    cc_id = await _authorize_wallet_admin(
        db,
        user,
        agency_id=agency_id,
        commercial_customer_id=(payload.get("commercial_customer_id") or "").strip() or None,
        for_mutation=True,
        extraordinary_reason=(payload.get("extraordinary_reason") or "").strip() or None,
        organization_id=target_org or None,
        amount=amount,
        operation="allocate",
    )
    assignee = None
    if target_user:
        linked = await assert_user_linked_to_cc(
            db,
            commercial_customer_id=cc_id,
            user_id=target_user,
            organization_id=target_org or None,
        )
        target_org = linked["organization_id"]
        assignee = target_user
    elif not target_org:
        raise HTTPException(status_code=400, detail="organization_id_required")

    idem = _wallet_idempotency_key(payload, idempotency_key_header)
    fp = _wallet_payload_fingerprint(cc_id, target_org, assignee or "", amount)
    created = await allocate_credits(
        db,
        commercial_customer_id=cc_id,
        organization_id=target_org,
        amount=amount,
        assignee_user_id=assignee,
        reason=f"allocate_by:{user.get('id')}",
        idempotency_key=idem,
        payload_fingerprint=fp if idem else None,
    )
    return {
        "ok": True,
        "allocations": created,
        "allocation_kind": "user" if assignee else "organization",
        "organization_id": target_org,
        "assignee_user_id": assignee,
        "idempotent": bool(idem),
        "idempotency_key": idem,
    }


@router.post("/wallet/revoke")
async def revoke_wallet_allocation(
    payload: dict,
    user: dict = Depends(_WALLET_ADMIN_AUTH),
    idempotency_key_header: Optional[str] = Header(None, alias="Idempotency-Key"),
):
    """Revoke — Main Admin + H1 CC bind, or Super Admin extraordinary (D07).

    D-193 idempotency: header ``Idempotency-Key`` or body ``idempotency_key``.
    """
    db = Database.get()
    agency_id = optional_agency_id(user)
    allocation_id = (payload.get("allocation_id") or "").strip()
    if not allocation_id:
        raise HTTPException(status_code=400, detail="allocation_id_required")
    from shared.billing.credit_wallet_service import revoke_allocation

    cc_id = await _authorize_wallet_admin(
        db,
        user,
        agency_id=agency_id,
        commercial_customer_id=(payload.get("commercial_customer_id") or "").strip() or None,
        for_mutation=True,
        extraordinary_reason=(payload.get("extraordinary_reason") or "").strip() or None,
        operation="revoke",
    )
    idem = _wallet_idempotency_key(payload, idempotency_key_header)
    fp = _wallet_payload_fingerprint(cc_id, allocation_id)
    entry = await revoke_allocation(
        db,
        allocation_id=allocation_id,
        commercial_customer_id=cc_id,
        reason=f"revoke_by:{user.get('id')}",
        idempotency_key=idem,
        payload_fingerprint=fp if idem else None,
    )
    return {
        "ok": True,
        "ledger_entry": entry,
        "idempotent": bool(idem),
        "idempotency_key": idem,
    }


@router.post("/wallet/compensate-journal/recover")
async def recover_wallet_compensate_journal(
    payload: Optional[dict] = None,
    user: dict = Depends(_OPS_SUPER),
):
    """D-193 ops — replay pending debit compensate journals (Super Admin only).

    Invocabile dopo restart/timeout per chiudere journal ``pending`` senza
    doppio accredito (step machine alloc_restored → lot_restored → completed).
    """
    db = Database.get()
    from shared.billing.credit_wallet_service import recover_pending_debit_compensations

    body = payload or {}
    cc_id = (body.get("commercial_customer_id") or "").strip() or None
    limit = int(body.get("limit") or 100)
    result = await recover_pending_debit_compensations(
        db,
        limit=max(1, min(limit, 500)),
        commercial_customer_id=cc_id,
    )
    return {
        "ok": True,
        "actor": user.get("id"),
        "commercial_customer_id": cc_id,
        **result,
    }


# --------------- Main Admin lifecycle (D01 / D08–D11) -----------------

@router.get("/commercial/main-admin")
async def get_main_admin_status(
    commercial_customer_id: Optional[str] = None,
    user: dict = Depends(_WALLET_ADMIN_AUTH),
):
    db = Database.get()
    from shared.billing import main_admin_service as mas

    agency_id = optional_agency_id(user)
    cc_id = await mas.resolve_wallet_cc_id(
        db,
        user,
        agency_id=agency_id,
        commercial_customer_id=commercial_customer_id,
    )
    cc = await mas.get_commercial_customer(db, cc_id)
    if not cc:
        raise HTTPException(status_code=404, detail={"error": "commercial_customer_not_found"})
    is_ma = cc.get("main_admin_user_id") == user.get("id")
    is_ops = user.get("role") == "super_admin"
    if not (is_ma or is_ops):
        raise HTTPException(status_code=403, detail={"error": "forbidden"})
    return {
        "commercial_customer_id": cc_id,
        "main_admin_user_id": cc.get("main_admin_user_id"),
        "main_admin_appointed_at": cc.get("main_admin_appointed_at"),
        "commercial_status": cc.get("commercial_status"),
        "operational_status": cc.get("operational_status"),
        # D-193 UI: explicit flag (200 alone already implies MA or SA ops)
        "is_main_admin": bool(is_ma),
        "is_ops_super_admin": bool(is_ops),
    }


@router.post("/commercial/main-admin/transfer")
async def propose_main_admin_transfer(
    payload: dict,
    user: dict = Depends(_WALLET_ADMIN_AUTH),
):
    db = Database.get()
    from shared.billing import main_admin_service as mas

    cc_id = (payload.get("commercial_customer_id") or "").strip()
    to_user_id = (payload.get("to_user_id") or "").strip()
    if not cc_id or not to_user_id:
        raise HTTPException(status_code=400, detail="commercial_customer_id_and_to_user_required")
    return await mas.propose_transfer(
        db,
        commercial_customer_id=cc_id,
        to_user_id=to_user_id,
        actor=user,
        reason=(payload.get("reason") or "transfer_propose").strip(),
    )


@router.post("/commercial/main-admin/transfer/accept")
async def accept_main_admin_transfer(
    payload: dict,
    user: dict = Depends(_WALLET_ADMIN_AUTH),
):
    db = Database.get()
    from shared.billing import main_admin_service as mas

    transfer_id = (payload.get("transfer_id") or "").strip()
    token = (payload.get("token") or "").strip()
    if not transfer_id or not token:
        raise HTTPException(status_code=400, detail="transfer_id_and_token_required")
    return await mas.accept_transfer(
        db, transfer_id=transfer_id, token=token, actor=user
    )


@router.post("/commercial/main-admin/transfer/cancel")
async def cancel_main_admin_transfer(
    payload: dict,
    user: dict = Depends(_WALLET_ADMIN_AUTH),
):
    db = Database.get()
    from shared.billing import main_admin_service as mas

    transfer_id = (payload.get("transfer_id") or "").strip()
    if not transfer_id:
        raise HTTPException(status_code=400, detail="transfer_id_required")
    return await mas.cancel_transfer(db, transfer_id=transfer_id, actor=user)


# --------------- Credit consumption (internal API) -----------------

async def debit_credits(
    agency_id: str,
    amount: int,
    reason: str,
    ref_id: str = None,
    ref_type: str = None,
    assignee_user_id: str = None,
) -> int:
    """Atomic debit — B04-II FIFO via CC wallet when linked; else legacy agency wallet.

    GTM-06B: optional ``assignee_user_id`` selects personal collaborator pool only
    (never blends with org pool).

    Returns new balance. Raises HTTPException(402) if insufficient / not spendable.
    Called by internal services (valuator, HAL, virtual staging, ...).
    """
    from shared.billing.credit_wallet_service import debit_for_organization

    db = Database.get()
    return await debit_for_organization(
        db,
        organization_id=agency_id,
        amount=amount,
        reason=reason,
        ref_id=ref_id,
        ref_type=ref_type,
        assignee_user_id=(assignee_user_id or "").strip() or None,
    )
