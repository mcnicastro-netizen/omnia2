"""OMNIA — Agency invitation routes (magic-link invite flow)."""
import os
import secrets
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional, List

from fastapi import APIRouter, HTTPException, Depends, Response, Header

from shared.db.connection import Database
from shared.auth.dependencies import get_current_user, require_roles, require_roles_exact
from shared.auth.hashing import hash_password
from shared.auth.tenant import require_agency
from shared.auth.jwt_tokens import (
    ACCESS_TOKEN_MINUTES,
    REFRESH_TOKEN_DAYS,
)
from shared.auth.membership_service import activate_exclusive_membership
from shared.models.agency import (
    AgencyInviteInDB,
    InviteCreateRequest,
    InviteVerifyResponse,
    InviteAcceptRequest,
)
from shared.models.user import UserInDB
from shared.email import send_email
from shared.utils.i18n import normalize_lang

logger = logging.getLogger(__name__)
router = APIRouter(tags=["invites"])

INVITE_EXPIRY_DAYS = 7
ACCESS_COOKIE_MAX_AGE = ACCESS_TOKEN_MINUTES * 60
REFRESH_COOKIE_MAX_AGE = REFRESH_TOKEN_DAYS * 24 * 3600


# -------------------- CREATE INVITE (owner only) --------------------

@router.post("/agencies/me/invites", status_code=201)
async def create_invite(
    payload: InviteCreateRequest,
    user: dict = Depends(require_roles_exact("agency_admin", "super_admin", "group_admin")),
    accept_language: Optional[str] = Header(None),
):
    """Create invite. W3: no branch_admin via agency_admin alias.

    Inviting ``agency_admin`` requires agency owner or CommercialCustomer Main Admin.
    """
    lang = normalize_lang(accept_language)
    db = Database.get()

    agency_id = require_agency(user)
    agency = await db.agencies.find_one({"id": agency_id})
    if not agency:
        raise HTTPException(status_code=404, detail="agency_not_found")

    invite_role = payload.role or "agent"
    if invite_role == "agency_admin" and user.get("role") != "super_admin":
        is_owner = agency.get("owner_id") == user.get("id")
        is_ma = False
        cc_id = agency.get("commercial_customer_id")
        if cc_id:
            cc = await db.commercial_customers.find_one(
                {"id": cc_id}, {"_id": 0, "main_admin_user_id": 1}
            )
            is_ma = bool(cc and cc.get("main_admin_user_id") == user.get("id"))
        if not (is_owner or is_ma):
            raise HTTPException(
                status_code=403,
                detail={
                    "error": "invite_role_forbidden",
                    "hint": "Solo owner o Main Admin possono invitare agency_admin",
                },
            )

    # D-157 — tetto collaboratori da piano (starter 3 / pro 10 / agency ∞)
    from apps.billing.plans import get_plan

    tier = (
        agency.get("preferred_plan_tier")
        or agency.get("billing_assisted_tier")
        or agency.get("plan")
        or "pro"
    )
    if tier == "free":
        tier = "starter"
    plan = get_plan(str(tier).lower())  # type: ignore[arg-type]
    max_agents = int(getattr(plan, "max_agents", -1) if plan else -1)
    if max_agents >= 0:
        members_n = await db.users.count_documents({"agency_ids": agency_id})
        pending_n = await db.agency_invites.count_documents(
            {"agency_id": agency_id, "status": "pending"}
        )
        if members_n + pending_n >= max_agents:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": "max_agents_reached",
                    "max_agents": max_agents,
                    "members": members_n,
                    "pending_invites": pending_n,
                    "hint": f"Piano {tier}: massimo {max_agents} profili",
                },
            )

    email = payload.email.lower().strip()

    # Block if user already in this agency
    existing_user = await db.users.find_one({"email": email})
    if existing_user and agency_id in (existing_user.get("agency_ids") or []):
        raise HTTPException(status_code=400, detail="user_already_member")

    # If a pending invite exists, refresh it instead of duplicating
    existing_invite = await db.agency_invites.find_one(
        {"agency_id": agency_id, "email": email, "status": "pending"}
    )
    token = secrets.token_urlsafe(32)
    expires_at = (datetime.now(timezone.utc) + timedelta(days=INVITE_EXPIRY_DAYS)).isoformat()

    if existing_invite:
        await db.agency_invites.update_one(
            {"id": existing_invite["id"]},
            {
                "$set": {
                    "token": token,
                    "expires_at": expires_at,
                    "name_hint": payload.name_hint,
                    "role": payload.role,
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                }
            },
        )
        invite_id = existing_invite["id"]
    else:
        invite = AgencyInviteInDB(
            agency_id=agency_id,
            email=email,
            role=payload.role,
            token=token,
            expires_at=expires_at,
            invited_by=user["id"],
            name_hint=payload.name_hint,
        )
        doc = invite.model_dump()
        await db.agency_invites.insert_one(doc)
        invite_id = invite.id

    # Send magic-link email (skip if existing user opted out of agency_invite)
    # GTM-05C-INVITE-05: prefer ?token= so email clients that strip URL fragments
    # still deliver a usable link. FE still accepts legacy #token= for old emails.
    frontend = os.environ.get("FRONTEND_URL", "").rstrip("/")
    accept_url = f"{frontend}/{lang}/accept-invite?token={token}"
    try:
        from shared.notifications.prefs import user_allows_email
        existing_user = await db.users.find_one(
            {"email": email},
            {"_id": 0, "notification_channels": 1, "notification_email_types": 1},
        )
        if existing_user and not user_allows_email(existing_user, "agency_invite"):
            logger.info("Invite email skipped (prefs): %s", email)
        else:
            await send_email(
                to=email,
                template="agency_invite",
                lang=lang,
                variables={
                    "agency_name": agency.get("display_name", "OMNIA"),
                    "inviter_name": user.get("name", "OMNIA"),
                    "role_label": payload.role,
                    "accept_url": accept_url,
                    "expires_days": INVITE_EXPIRY_DAYS,
                },
            )
    except Exception as e:
        logger.warning("Invite email failed: %s", e)

    logger.info("Invite created: agency=%s email=%s id=%s", agency_id, email, invite_id)
    return {
        "id": invite_id,
        "email": email,
        "role": payload.role,
        "expires_at": expires_at,
        "status": "pending",
    }


# -------------------- LIST INVITES (owner only) --------------------

@router.get("/agencies/me/invites")
async def list_invites(
    user: dict = Depends(require_roles("agency_admin", "super_admin")),
):
    db = Database.get()
    agency_id = require_agency(user)
    cursor = db.agency_invites.find(
        {"agency_id": agency_id},
        {"_id": 0, "token": 0},  # never leak token
    ).sort("created_at", -1)
    invites = await cursor.to_list(length=200)
    return invites


# -------------------- REVOKE INVITE --------------------

@router.delete("/agencies/me/invites/{invite_id}")
async def revoke_invite(
    invite_id: str,
    user: dict = Depends(require_roles("agency_admin", "super_admin")),
):
    db = Database.get()
    agency_id = require_agency(user)
    invite = await db.agency_invites.find_one({"id": invite_id})
    if not invite or invite["agency_id"] != agency_id:
        raise HTTPException(status_code=404, detail="invite_not_found")
    await db.agency_invites.update_one(
        {"id": invite_id},
        {"$set": {"status": "revoked", "updated_at": datetime.now(timezone.utc).isoformat()}},
    )
    return {"status": "ok"}


# -------------------- VERIFY TOKEN (public, by token) --------------------

@router.get("/invites/verify")
async def verify_invite(token: str):
    """Public endpoint: invitee visits accept page with ?token=... and we return invite info."""
    # Public path: no JWT agency context — use raw DB (agency_invites is tenant-guarded).
    db = Database.get_raw()
    invite = await db.agency_invites.find_one({"token": token})
    if not invite:
        raise HTTPException(status_code=404, detail="invite_invalid")
    if invite["status"] != "pending":
        raise HTTPException(status_code=400, detail="invite_used_or_revoked")

    expires_at = invite["expires_at"]
    if isinstance(expires_at, str):
        expires_at_dt = datetime.fromisoformat(expires_at)
    else:
        expires_at_dt = expires_at
    if expires_at_dt.tzinfo is None:
        expires_at_dt = expires_at_dt.replace(tzinfo=timezone.utc)
    if datetime.now(timezone.utc) >= expires_at_dt:
        await db.agency_invites.update_one(
            {"id": invite["id"]}, {"$set": {"status": "expired"}}
        )
        raise HTTPException(status_code=400, detail="invite_expired")

    agency = await db.agencies.find_one({"id": invite["agency_id"]})
    existing = await db.users.find_one({"email": invite["email"]}, {"_id": 1})
    return InviteVerifyResponse(
        invite_id=invite["id"],
        agency_name=agency.get("display_name", "OMNIA") if agency else "OMNIA",
        role=invite["role"],
        email=invite["email"],
        expires_at=invite["expires_at"],
        user_exists=bool(existing),
    )


# -------------------- ACCEPT INVITE (public) --------------------

@router.post("/invites/accept")
async def accept_invite(
    payload: InviteAcceptRequest,
    response: Response,
    accept_language: Optional[str] = Header(None),
):
    """Public: create new user (password required) or link existing user (D-100: never overwrite password).

    Slice 1 (scope ristretto Founder):
    - exclusive Membership + dual-write agency_ids (B01)
    - NO store_refresh, NO atomic claim, NO email_verified=True (fuori scope / non dimostrato D-174)
    Auto-login after accept; sets active_agency_id via membership helper.
    """
    lang = normalize_lang(accept_language)
    # Public path: no JWT agency context — use raw DB (agency_invites is tenant-guarded).
    db = Database.get_raw()
    invite = await db.agency_invites.find_one({"token": payload.token})
    if not invite:
        raise HTTPException(status_code=404, detail="invite_invalid")
    if invite["status"] != "pending":
        raise HTTPException(status_code=400, detail="invite_used_or_revoked")

    expires_at = invite["expires_at"]
    if isinstance(expires_at, str):
        expires_at_dt = datetime.fromisoformat(expires_at)
    else:
        expires_at_dt = expires_at
    if expires_at_dt.tzinfo is None:
        expires_at_dt = expires_at_dt.replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc).isoformat()
    if datetime.now(timezone.utc) >= expires_at_dt:
        await db.agency_invites.update_one(
            {"id": invite["id"]}, {"$set": {"status": "expired", "updated_at": now}}
        )
        raise HTTPException(status_code=400, detail="invite_expired")

    email = invite["email"]
    agency_id = invite["agency_id"]
    role = invite["role"]
    if role not in ("agency_admin", "agent", "branch_admin", "branch_agent", "group_admin"):
        role = "agent"

    member_name = (payload.name or "").strip()
    user = await db.users.find_one({"email": email})
    if user:
        # D-100 — link membership only; NEVER overwrite password_hash
        # Upgrade client → invite role; keep existing operational role otherwise.
        if user.get("role") == "client":
            user_role = role
        else:
            user_role = user.get("role") or role
        set_fields = {
            "role": user_role,
            "updated_at": now,
        }
        if member_name:
            set_fields["name"] = member_name
        await db.users.update_one({"id": user["id"]}, {"$set": set_fields})
        user_id = user["id"]
        member_name = member_name or user.get("name") or email
    else:
        # D-161 — collaboratore sceglie la password nell'invito (niente API=password)
        member_name = (
            member_name or (invite.get("name_hint") or "").strip() or email.split("@")[0]
        ).strip()
        if not member_name:
            raise HTTPException(status_code=400, detail="name_required")
        bootstrap = (payload.password or "").strip()
        if len(bootstrap) < 8:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": "password_required",
                    "hint": "Scegli una password (min 8 caratteri)",
                },
            )
        new_user = UserInDB(
            email=email,
            password_hash=hash_password(bootstrap),
            name=member_name,
            role=role,
            lang=lang,
            agency_ids=[agency_id],
            must_change_password=False,
            # email_verified left default False — invite ≠ verified email (Founder Slice 1)
        )
        doc = new_user.model_dump()
        doc["active_agency_id"] = agency_id
        await db.users.insert_one(doc)
        user_id = new_user.id
        user_role = role

    op_role = user_role if user_role in (
        "agency_admin", "agent", "branch_admin", "branch_agent", "group_admin"
    ) else "agent"
    # B01 — exclusive active Membership + legacy dual-write (authorized Slice 1)
    await activate_exclusive_membership(
        db,
        user_id=user_id,
        organization_id=agency_id,
        operational_role=op_role,
    )
    await db.users.update_one(
        {"id": user_id},
        {"$set": {"role": op_role, "updated_at": now}},
    )
    user_role = op_role

    # W3 — atomic claim: only one accept wins if two clients race.
    claimed = await db.agency_invites.find_one_and_update(
        {"id": invite["id"], "status": "pending"},
        {"$set": {"status": "accepted", "updated_at": now}},
    )
    if not claimed:
        raise HTTPException(status_code=400, detail="invite_used_or_revoked")

    # A-017 — notify inviter (and owner fallback) that invite was accepted
    try:
        from shared.notifications.center import (
            TYPE_INVITE_ACCEPTED,
            create_notification,
            resolve_agency_owner_and_admins,
        )
        accept_name = (payload.name or email or "Nuovo membro").strip()
        notify_ids = []
        if invite.get("invited_by"):
            notify_ids.append(invite["invited_by"])
        else:
            notify_ids.extend(await resolve_agency_owner_and_admins(agency_id))
        for nid in dict.fromkeys(notify_ids):  # unique, preserve order
            if nid == user_id:
                continue
            await create_notification(
                user_id=nid,
                type=TYPE_INVITE_ACCEPTED,
                title="Invito accettato",
                body=f"{accept_name} ha accettato l'invito ({role}).",
                link="/app/members",
                agency_id=agency_id,
                meta={"invite_id": invite["id"], "accepted_user_id": user_id, "role": role},
            )
    except Exception as e:  # noqa: BLE001
        logger.warning("in-app invite-accepted notification failed: %s", e)

    # Auto-login: B14 session-bound cookies (Mongo SoT)
    from shared.auth.session_store import issue_auth_tokens

    access, refresh = await issue_auth_tokens(user_id, email, user_role)
    cookie_kwargs = dict(httponly=True, secure=True, samesite="none", path="/")
    response.set_cookie("access_token", access, max_age=ACCESS_COOKIE_MAX_AGE, **cookie_kwargs)
    response.set_cookie("refresh_token", refresh, max_age=REFRESH_COOKIE_MAX_AGE, **cookie_kwargs)

    return {"status": "ok", "user_id": user_id, "role": user_role}
