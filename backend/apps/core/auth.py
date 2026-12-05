"""OMNIA — Auth routes (register, login, me, refresh, logout, forgot/reset password)."""
import os
import logging
import secrets
from datetime import datetime, timezone, timedelta
from typing import Optional

from fastapi import APIRouter, Request, Response, HTTPException, status, Header, Depends

from shared.db.connection import Database
from shared.utils.i18n import normalize_lang, t
from shared.auth.hashing import hash_password, verify_password
from shared.auth.jwt_tokens import (
    decode_token,
    ACCESS_TOKEN_MINUTES,
    REFRESH_TOKEN_DAYS,
)
from shared.auth.brute_force import (
    is_locked,
    register_failed_attempt,
    clear_attempts,
)
from shared.auth.dependencies import get_current_user
from shared.auth.session_store import (
    is_refresh_valid,
    revoke_refresh,
    revoke_all_refresh,
    issue_auth_tokens,
    mint_access_for_session,
)
from shared.models.user import (
    UserInDB,
    UserPublic,
    RegisterRequest,
    LoginRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest,
)
from shared.models.base import OmniaBaseModel
from shared.email import send_email
from pydantic import Field

# Google Sign-In (optional — enabled when GOOGLE_CLIENT_ID is set)
from apps.core.google_auth import router as google_auth_router
from apps.core.mfa_routes import router as mfa_router

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["auth"])
router.include_router(google_auth_router)
router.include_router(mfa_router)

ACCESS_COOKIE_MAX_AGE = ACCESS_TOKEN_MINUTES * 60
REFRESH_COOKIE_MAX_AGE = REFRESH_TOKEN_DAYS * 24 * 3600

# L13 — secure cookies by default; COOKIE_SECURE=false only for local plain-HTTP dev
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "true").lower() != "false"
COOKIE_SAMESITE = "none" if COOKIE_SECURE else "lax"


def _cookie_kwargs() -> dict:
    return dict(httponly=True, secure=COOKIE_SECURE, samesite=COOKIE_SAMESITE, path="/")


async def _set_auth_cookies(response: Response, user_id: str, email: str, role: str) -> str:
    """Open Mongo-backed session, set access+refresh cookies; return refresh JWT."""
    access, refresh = await issue_auth_tokens(user_id, email, role)
    kw = _cookie_kwargs()
    response.set_cookie("access_token", access, max_age=ACCESS_COOKIE_MAX_AGE, **kw)
    response.set_cookie("refresh_token", refresh, max_age=REFRESH_COOKIE_MAX_AGE, **kw)
    try:
        from shared.security.csrf import set_csrf_cookie
        set_csrf_cookie(response)
    except Exception:
        pass
    return refresh


def _clear_auth_cookies(response: Response) -> None:
    response.delete_cookie("access_token", path="/")
    response.delete_cookie("refresh_token", path="/")
    response.delete_cookie("omnia_csrf", path="/")


def _public(user: dict) -> dict:
    from shared.notifications.prefs import prefs_from_user
    prefs = prefs_from_user(user)
    # name/created_at/updated_at: .get — un doc incompleto non deve far 500 il login
    # (bug "biglietto d'ingresso": auth ok, poi crash su payload pubblico).
    return {
        "id": user["id"],
        "email": user["email"],
        "name": user.get("name") or user.get("full_name") or "",
        "role": user["role"],
        "lang": user.get("lang", "it"),
        "agency_ids": user.get("agency_ids", []),
        "active_agency_id": user.get("active_agency_id"),
        "is_active": user.get("is_active", True),
        "account_type": user.get("account_type", "agent"),
        "client_code": user.get("client_code"),
        "intents": user.get("intents", []),
        "notification_channels": prefs["notification_channels"],
        "notification_email_types": prefs["notification_email_types"],
        "saved_search_frequency_default": prefs["saved_search_frequency_default"],
        "email_verified": bool(user.get("email_verified")),
        "phone": user.get("phone"),
        "whatsapp": user.get("whatsapp"),
        "group_id": user.get("group_id"),
        "mfa_enabled": bool(user.get("mfa_enabled")),
        "marketing_consent": bool(user.get("marketing_consent")),
        "age_confirmed": bool(user.get("age_confirmed")),
        "ops_impersonation": user.get("ops_impersonation"),
        "must_change_password": bool(user.get("must_change_password")),
        "created_at": user.get("created_at"),
        "updated_at": user.get("updated_at"),
    }


def _client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for", "")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


# ---------------- REGISTER ----------------

@router.post("/register")
async def register(req: RegisterRequest, request: Request, response: Response,
                   accept_language: Optional[str] = Header(None)):
    lang = req.lang or normalize_lang(accept_language)
    db = Database.get()
    email = req.email.lower().strip()

    existing = await db.users.find_one({"email": email})
    if existing:
        # Same machine code as B2C cloud register — FE shows localized copy + login CTA
        raise HTTPException(status_code=409, detail="email_already_registered")

    # C1/S2 — public registration can never grant privileged roles.
    # agency_admin viene assegnato SOLO al completamento dell'onboarding (creazione agenzia);
    # agent SOLO via invito (accept-invite).
    _PUBLIC_ROLES = {"client", "student"}
    safe_role = req.role if req.role in _PUBLIC_ROLES else "client"

    preferred = (req.preferred_plan or "").strip().lower()
    if preferred not in ("starter", "pro", "agency"):
        preferred = None
    # B2B agency path: Domain Vault confirm = intent agenzia (non mandare «Benvenuto» prematuro)
    agency_intent = bool(req.domain_sovereignty_confirmed)

    # D-159: B2B sceglie password TEMPORANEA per onboarding/login;
    # a Ops Attiva viene sostituita dalla API key (D-157).
    raw_password = (req.password or "").strip()
    if agency_intent:
        if len(raw_password) < 8:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": "password_required",
                    "hint": "Scegli una password temporanea (min 8) per accedere durante la registrazione",
                },
            )
    elif len(raw_password) < 8:
        raise HTTPException(status_code=400, detail="password_required")

    user = UserInDB(
        email=email,
        password_hash=hash_password(raw_password),
        name=req.name.strip(),
        role=safe_role,
        lang=lang,
        signup_domain_sovereignty_confirmed=agency_intent,
        signup_existing_domain=(req.existing_domain or "").strip().lower() or None,
        signup_preferred_plan=preferred,
        # D-160: flag solo dopo Ops Attiva (API key). In register ha già scelto la temp.
        must_change_password=False,
    )
    doc = user.model_dump()
    await db.users.insert_one(doc)

    await _set_auth_cookies(response, user.id, email, user.role)

    try:
        from shared.privacy.consent_log import log_consent
        await log_consent(
            action="register_consent",
            email=email,
            user_id=user.id,
            source="auth.register",
            ip=_client_ip(request),
            meta={
                "role": user.role,
                "domain_sovereignty": agency_intent,
                "preferred_plan": preferred,
            },
        )
    except Exception:
        pass

    from shared.public_base import get_public_base_url
    frontend = get_public_base_url()

    # Welcome solo B2C/student. B2B: niente mail a register (D-156/D-160).
    # Email «richiesta ricevuta» a fine onboarding (agency_pending).
    # D-161: password del register resta quella di login; Attiva → agency_activated.
    if not agency_intent:
        try:
            await send_email(
                to=email,
                template="welcome",
                lang=lang,
                variables={"name": user.name, "role": user.role, "login_url": f"{frontend}/{lang}/login"},
            )
        except Exception as e:
            logger.warning("Welcome email failed: %s", e)

    return _public(doc)


# ---------------- LOGIN ----------------

@router.post("/login")
async def login(req: LoginRequest, request: Request, response: Response,
                accept_language: Optional[str] = Header(None)):
    lang = normalize_lang(accept_language)
    email = req.email.lower().strip()
    ip = _client_ip(request)

    if await is_locked(email, ip):
        raise HTTPException(status_code=429, detail=t("auth.too_many_attempts", lang=lang))

    db = Database.get()
    user = await db.users.find_one({"email": email})
    if not user:
        await register_failed_attempt(email, ip)
        raise HTTPException(status_code=401, detail=t("auth.invalid_credentials", lang=lang))

    pw_hash = user.get("password_hash") or ""
    if pw_hash.startswith("!oauth:google"):
        raise HTTPException(status_code=401, detail="use_google_sign_in")

    if not verify_password(req.password, pw_hash):
        await register_failed_attempt(email, ip)
        raise HTTPException(status_code=401, detail=t("auth.invalid_credentials", lang=lang))

    if not user.get("is_active", True):
        raise HTTPException(status_code=403, detail=t("auth.account_disabled", lang=lang))

    # MC-042 v2 — cessazione: login negato (password resta; accesso autonomo no)
    from shared.billing.commercial_access import assert_user_login_allowed

    await assert_user_login_allowed(db, user)

    await clear_attempts(email, ip)

    # MFA gate — do not set session cookies until TOTP verified
    if user.get("mfa_enabled"):
        from apps.core.mfa_routes import create_mfa_challenge_token
        return {
            "mfa_required": True,
            "mfa_token": create_mfa_challenge_token(user["id"], email),
            "email": email,
        }

    # D-106 — init SoT: se manca active valida e c'è esattamente 1 membership, impostala
    ids = user.get("agency_ids") or []
    active = user.get("active_agency_id")
    if ids and (not active or active not in ids) and len(ids) == 1:
        await db.users.update_one(
            {"id": user["id"]},
            {"$set": {"active_agency_id": ids[0], "updated_at": datetime.now(timezone.utc).isoformat()}},
        )
        user = {**user, "active_agency_id": ids[0]}

    await _set_auth_cookies(response, user["id"], email, user["role"])
    return _public(user)


# ---------------- ME ----------------

@router.get("/me")
async def me(user: dict = Depends(get_current_user)):
    return _public(user)


class PatchMeBody(OmniaBaseModel):
    """P-038 — rettifica anagrafica (nome); marketing opt-in/out; D-138 phone/WA B2C."""
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    marketing_consent: Optional[bool] = None
    phone: Optional[str] = Field(default=None, max_length=40)
    whatsapp: Optional[str] = Field(default=None, max_length=40)


@router.patch("/me")
async def patch_me(
    body: PatchMeBody,
    request: Request,
    user: dict = Depends(get_current_user),
):
    updates: dict = {"updated_at": datetime.now(timezone.utc).isoformat()}
    if body.name is not None:
        updates["name"] = body.name.strip()
    if body.marketing_consent is not None:
        updates["marketing_consent"] = bool(body.marketing_consent)
    if body.phone is not None:
        phone = body.phone.strip()
        updates["phone"] = phone or None
    if body.whatsapp is not None:
        wa = body.whatsapp.strip()
        updates["whatsapp"] = wa or None
    if len(updates) == 1:
        return _public(user)
    db = Database.get()
    await db.users.update_one({"id": user["id"]}, {"$set": updates})
    if body.marketing_consent is not None:
        try:
            from shared.privacy.consent_log import log_consent
            await log_consent(
                action="b2c_marketing_consent_update",
                email=user.get("email"),
                user_id=user["id"],
                source="auth.patch_me",
                ip=_client_ip(request),
                meta={"opt_in": bool(body.marketing_consent)},
            )
        except Exception:
            pass
    fresh = await db.users.find_one({"id": user["id"]}) or {**user, **updates}
    return _public(fresh)


@router.get("/me/export")
async def export_my_data(user: dict = Depends(get_current_user)):
    """P-038 — GDPR art. 15/20: export JSON dei dati personali."""
    db = Database.get()
    full = await db.users.find_one({"id": user["id"]}) or user
    from shared.privacy.export_user import build_user_export
    return await build_user_export(full)


class EraseAccountBody(OmniaBaseModel):
    password: Optional[str] = None
    confirm: str = Field(min_length=6, max_length=32)


@router.post("/me/erase")
async def erase_my_account(
    body: EraseAccountBody,
    request: Request,
    response: Response,
    user: dict = Depends(get_current_user),
):
    """GDPR art. 17 — cancel my account and personal data."""
    if (body.confirm or "").strip().upper() != "DELETE":
        raise HTTPException(status_code=400, detail="confirm_must_be_DELETE")

    db = Database.get()
    full = await db.users.find_one({"id": user["id"]}) or user
    pw_hash = full.get("password_hash") or ""
    is_oauth = pw_hash.startswith("!oauth:") or pw_hash.startswith("!erased:")
    if not is_oauth:
        if not body.password or not verify_password(body.password, pw_hash):
            raise HTTPException(status_code=401, detail="invalid_password")

    from shared.privacy.erasure import erase_user_data
    try:
        from shared.privacy.consent_log import log_consent
        await log_consent(
            action="account_erasure",
            email=full.get("email"),
            user_id=full.get("id"),
            source="auth.erase",
            ip=_client_ip(request),
            meta={"confirm": "DELETE"},
        )
    except Exception:
        pass
    report = await erase_user_data(full)
    await revoke_refresh(request.cookies.get("refresh_token"))
    _clear_auth_cookies(response)
    return {"status": "erased", "report": report}


@router.get("/me/notification-preferences")
async def get_notification_preferences(user: dict = Depends(get_current_user)):
    from shared.notifications.prefs import prefs_from_user
    return prefs_from_user(user)


@router.patch("/me/notification-preferences")
async def patch_notification_preferences(
    request: Request,
    user: dict = Depends(get_current_user),
):
    """A-021 — update channels + email type toggles (+ B2C default digest freq)."""
    from shared.notifications.prefs import (
        normalize_channels,
        normalize_email_types,
        normalize_frequency,
        prefs_from_user,
    )
    body = await request.json()
    if not isinstance(body, dict):
        raise HTTPException(400, detail="invalid_body")

    updates: dict = {"updated_at": datetime.now(timezone.utc).isoformat()}
    if "notification_channels" in body:
        updates["notification_channels"] = normalize_channels(body.get("notification_channels"))
    if "notification_email_types" in body:
        updates["notification_email_types"] = normalize_email_types(
            body.get("notification_email_types")
        )
    if "saved_search_frequency_default" in body:
        updates["saved_search_frequency_default"] = normalize_frequency(
            body.get("saved_search_frequency_default")
        )

    if len(updates) == 1:
        return prefs_from_user(user)

    db = Database.get()
    await db.users.update_one({"id": user["id"]}, {"$set": updates})
    fresh = await db.users.find_one({"id": user["id"]})
    return prefs_from_user(fresh or {**user, **updates})


# ---------------- REFRESH ----------------

@router.post("/refresh")
async def refresh(request: Request, response: Response,
                  accept_language: Optional[str] = Header(None)):
    lang = normalize_lang(accept_language)
    token = request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(status_code=401, detail=t("auth.no_refresh_token", lang=lang))

    payload = decode_token(token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail=t("auth.invalid_token", lang=lang))

    # L12 — refresh valido solo se il jti non è stato revocato (logout)
    if not await is_refresh_valid(payload):
        raise HTTPException(status_code=401, detail=t("auth.invalid_token", lang=lang))

    db = Database.get()
    user = await db.users.find_one({"id": payload["sub"]})
    if not user:
        raise HTTPException(status_code=401, detail=t("auth.user_not_found", lang=lang))
    if not user.get("is_active", True):
        raise HTTPException(status_code=403, detail=t("auth.account_disabled", lang=lang))

    # MC-042 v2 / R-01 — cease: nessun rinnovo sessione autonomo
    from shared.billing.commercial_access import assert_user_login_allowed

    await assert_user_login_allowed(db, user)

    sid = payload.get("sid")
    if not sid:
        raise HTTPException(status_code=401, detail=t("auth.invalid_token", lang=lang))
    access = await mint_access_for_session(user, session_id=sid)
    response.set_cookie(
        "access_token", access,
        max_age=ACCESS_COOKIE_MAX_AGE,
        **_cookie_kwargs(),
    )
    return _public(user)


# ---------------- LOGOUT ----------------

@router.post("/logout")
async def logout(request: Request, response: Response):
    """Revoke current session (access + refresh). B14 immediate invalidation."""
    await revoke_refresh(request.cookies.get("refresh_token"))
    # Also drop access sid if refresh cookie missing but access present
    access = request.cookies.get("access_token")
    if access:
        ap = decode_token(access) or {}
        sid = ap.get("sid")
        uid = ap.get("sub")
        if sid and uid:
            from shared.auth.session_store import revoke_session

            try:
                await revoke_session(uid, sid, reason="logout")
            except HTTPException:
                pass
    _clear_auth_cookies(response)
    return {"status": "ok"}


@router.post("/logout-all")
async def logout_all(request: Request, response: Response, user: dict = Depends(get_current_user)):
    """Revoke every session for the authenticated account."""
    await revoke_all_refresh(user["id"])
    _clear_auth_cookies(response)
    return {"status": "ok", "revoked": "all"}


# ---------------- ACTIVE AGENCY (M5 multi-agency switcher) ----------------

@router.get("/my-agencies")
async def my_agencies(user: dict = Depends(get_current_user)):
    """List id+name of every agency the user belongs to (for the switcher)."""
    ids = user.get("agency_ids") or []
    if not ids:
        return {"items": [], "active_agency_id": None}
    db = Database.get()
    cursor = db.agencies.find(
        {"id": {"$in": ids}},
        {"_id": 0, "id": 1, "display_name": 1, "slug": 1, "group_id": 1, "name": 1},
    )
    items = await cursor.to_list(length=100)
    from shared.auth.tenant import optional_agency_id
    return {"items": items, "active_agency_id": optional_agency_id(user)}


@router.post("/active-agency")
async def set_active_agency(payload: dict, user: dict = Depends(get_current_user)):
    """Set active agency — B01: must match the exclusive active membership org.

    Legacy ``agency_ids`` alone is not enough: stale multi-org lists must not
    allow switching into an organization without an active membership.
    """
    agency_id = (payload or {}).get("agency_id")
    if not agency_id:
        raise HTTPException(status_code=403, detail="agency_not_in_memberships")
    db = Database.get()
    from shared.auth.membership_service import get_active_membership
    from shared.auth.security_audit import record_security_event

    membership = await get_active_membership(db, user["id"])
    if membership:
        if agency_id != membership.get("organization_id"):
            raise HTTPException(status_code=403, detail="agency_not_active_membership")
    elif agency_id not in (user.get("agency_ids") or []):
        raise HTTPException(status_code=403, detail="agency_not_in_memberships")

    prev = user.get("active_agency_id")
    await db.users.update_one(
        {"id": user["id"]},
        {"$set": {"active_agency_id": agency_id, "updated_at": datetime.now(timezone.utc).isoformat()}},
    )
    await record_security_event(
        db,
        event="active_agency_set",
        actor_user_id=user.get("id"),
        actor_role=user.get("role"),
        target_user_id=user.get("id"),
        organization_id=agency_id,
        detail={"previous_active_agency_id": prev},
    )
    return {"status": "ok", "active_agency_id": agency_id}


# ---------------- FORGOT PASSWORD ----------------

@router.post("/forgot-password")
async def forgot_password(req: ForgotPasswordRequest,
                          accept_language: Optional[str] = Header(None)):
    lang = normalize_lang(accept_language)
    email = req.email.lower().strip()
    db = Database.get()
    user = await db.users.find_one({"email": email})

    # Always 200 to prevent enumeration
    if user:
        token = secrets.token_urlsafe(32)
        expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        await db.password_reset_tokens.insert_one({
            "token": token,
            "user_id": user["id"],
            "expires_at": expires_at,
            "used": False,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        from shared.public_base import get_public_base_url
        frontend = get_public_base_url()
        reset_url = f"{frontend}/{lang}/reset-password?token={token}"
        logger.info("Password reset link generated for %s", email)
        try:
            await send_email(
                to=email,
                template="password_reset",
                lang=lang,
                variables={"name": user["name"], "reset_url": reset_url},
            )
        except Exception as e:
            logger.warning("Reset email failed: %s", e)

    return {"status": "ok", "message": t("auth.reset_link_sent", lang=lang)}


# ---------------- RESET PASSWORD ----------------

@router.post("/reset-password")
async def reset_password(req: ResetPasswordRequest,
                         accept_language: Optional[str] = Header(None)):
    lang = normalize_lang(accept_language)
    db = Database.get()
    token_doc = await db.password_reset_tokens.find_one({"token": req.token})
    if not token_doc or token_doc.get("used"):
        raise HTTPException(status_code=400, detail=t("auth.invalid_or_used_token", lang=lang))

    expires_at = token_doc["expires_at"]
    if isinstance(expires_at, str):
        expires_at = datetime.fromisoformat(expires_at)
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if datetime.now(timezone.utc) >= expires_at:
        raise HTTPException(status_code=400, detail=t("auth.token_expired", lang=lang))

    new_hash = hash_password(req.new_password)
    user_id = token_doc["user_id"]
    await db.users.update_one(
        {"id": user_id},
        {
            "$set": {
                "password_hash": new_hash,
                "must_change_password": False,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
        },
    )
    await db.password_reset_tokens.update_one(
        {"token": req.token}, {"$set": {"used": True}}
    )
    # B03-DEC-02 — invalidate all refresh sessions after password reset
    await revoke_all_refresh(user_id)
    return {"status": "ok", "message": t("auth.password_updated", lang=lang)}


# ---------------- CHANGE PASSWORD (logged-in) ----------------

class ChangePasswordBody(OmniaBaseModel):
    current_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=8, max_length=200)


@router.post("/me/change-password")
async def change_password(
    body: ChangePasswordBody,
    user: dict = Depends(get_current_user),
):
    """D-160 — dopo Attiva (API=password) il titolare sceglie la propria password."""
    db = Database.get()
    full = await db.users.find_one({"id": user["id"]})
    if not full:
        raise HTTPException(status_code=404, detail="user_not_found")
    pw_hash = full.get("password_hash") or ""
    if pw_hash.startswith("!oauth:"):
        raise HTTPException(
            status_code=400,
            detail={
                "error": "oauth_account",
                "hint": "Account Google: gestisci l'accesso dal provider",
            },
        )
    if not verify_password(body.current_password, pw_hash):
        raise HTTPException(status_code=400, detail="current_password_wrong")
    new_pw = (body.new_password or "").strip()
    if len(new_pw) < 8:
        raise HTTPException(status_code=400, detail="password_too_short")
    if body.current_password == new_pw:
        raise HTTPException(status_code=400, detail="password_unchanged")
    now = datetime.now(timezone.utc).isoformat()
    await db.users.update_one(
        {"id": user["id"]},
        {
            "$set": {
                "password_hash": hash_password(new_pw),
                "must_change_password": False,
                "password_changed_at": now,
                "updated_at": now,
            }
        },
    )
    # B03-DEC-02 — invalidate all refresh sessions after password change
    await revoke_all_refresh(user["id"])
    fresh = await db.users.find_one({"id": user["id"]}) or {**full, "must_change_password": False}
    return _public(fresh)


# ---------------- EMAIL VERIFICATION (D-174 / B03-DEC-01) ----------------

_EMAIL_VERIFY_HOURS = 48


class VerifyEmailRequest(OmniaBaseModel):
    token: str = Field(min_length=16, max_length=200)


async def _issue_email_verification(
    db, *, user_id: str, email: str, name: str, lang: str
) -> None:
    """Create a one-shot verification token and send the email (best-effort)."""
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=_EMAIL_VERIFY_HOURS)
    await db.email_verification_tokens.insert_one({
        "token": token,
        "user_id": user_id,
        "email": email,
        "expires_at": expires_at,
        "used": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    from shared.public_base import get_public_base_url
    frontend = get_public_base_url()
    verify_url = f"{frontend}/{lang}/verify-email?token={token}"
    try:
        await send_email(
            to=email,
            template="email_verification",
            lang=lang,
            variables={"name": name or email, "verify_url": verify_url},
        )
    except Exception as e:
        logger.warning("Email verification send failed: %s", e)


@router.post("/request-email-verification")
async def request_email_verification(
    user: dict = Depends(get_current_user),
    accept_language: Optional[str] = Header(None),
):
    """Authenticated: (re)send verification email. Always 200 to avoid enumeration noise."""
    lang = normalize_lang(accept_language) or user.get("lang") or "it"
    if user.get("email_verified") is True:
        return {"status": "ok", "already_verified": True}
    db = Database.get()
    await _issue_email_verification(
        db,
        user_id=user["id"],
        email=user["email"],
        name=user.get("name") or "",
        lang=lang,
    )
    return {"status": "ok", "already_verified": False}


@router.post("/verify-email")
async def verify_email(
    req: VerifyEmailRequest,
    accept_language: Optional[str] = Header(None),
):
    """Public: consume one-shot token and set email_verified=True."""
    lang = normalize_lang(accept_language)
    db = Database.get()
    token_doc = await db.email_verification_tokens.find_one({"token": req.token})
    if not token_doc or token_doc.get("used"):
        raise HTTPException(status_code=400, detail="invalid_or_used_token")

    expires_at = token_doc["expires_at"]
    if isinstance(expires_at, str):
        expires_at = datetime.fromisoformat(expires_at)
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if datetime.now(timezone.utc) >= expires_at:
        raise HTTPException(status_code=400, detail="token_expired")

    now = datetime.now(timezone.utc).isoformat()
    await db.users.update_one(
        {"id": token_doc["user_id"]},
        {"$set": {"email_verified": True, "email_verified_at": now, "updated_at": now}},
    )
    await db.email_verification_tokens.update_one(
        {"token": req.token}, {"$set": {"used": True, "used_at": now}}
    )
    return {"status": "ok", "email_verified": True}
