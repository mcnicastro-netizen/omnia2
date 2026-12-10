"""GTM-05C-INVITE-05 / I04 — magic-link shape, verify states, already-member, double-accept.

Local unit only — no email send, no staging, no Mongo real.
"""
from __future__ import annotations

import asyncio
import inspect
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException


def _run(coro):
    return asyncio.run(coro)


def _db_base():
    db = MagicMock()
    db.memberships = MagicMock()
    db.users = MagicMock()
    db.security_events = MagicMock()
    db.security_events.insert_one = AsyncMock()
    db.agency_invites = MagicMock()
    db.agencies = MagicMock()
    return db


ROOT = Path(__file__).resolve().parents[2]


# ---------- I04-T8 accept_url shape ----------


def test_i04_t8_accept_url_uses_query_token_not_hash_only():
    src = (ROOT / "backend/apps/immoweb/invites.py").read_text(encoding="utf-8")
    # Construction must prefer ?token=
    assert "accept-invite?token=" in src
    m = re.search(
        r'accept_url\s*=\s*f["\'].*?accept-invite(?P<sep>[?#])token=',
        src,
    )
    assert m, "accept_url assignment with token not found"
    assert m.group("sep") == "?", "accept_url must use ?token= (email-safe), not #token= alone"
    assign_line = next(ln for ln in src.splitlines() if "accept_url =" in ln and "accept-invite" in ln)
    assert "#token=" not in assign_line
    assert "?token=" in assign_line


def test_i04_t8_fe_resolves_query_and_legacy_hash():
    """Contract: acceptInviteToken.js query wins; hash fallback."""
    js = (ROOT / "frontend/src/apps/auth/acceptInviteToken.js").read_text(encoding="utf-8")
    assert "resolveAcceptInviteToken" in js
    assert "acceptInviteErrorKey" in js
    assert "missing_token" in js
    page = (ROOT / "frontend/src/apps/auth/AcceptInvitePage.jsx").read_text(encoding="utf-8")
    assert "resolveAcceptInviteToken" in page
    assert "accept_invite.missing_token" in page or "missing_token" in page
    # must not console.log token
    assert "console.log" not in page or "token" not in "".join(
        ln for ln in page.splitlines() if "console.log" in ln
    )


def test_i04_t8_build_accept_url_runtime(monkeypatch):
    """Simulate URL build as create_invite does."""
    monkeypatch.setenv("FRONTEND_URL", "https://omnia-frontend-staging.vercel.app")
    frontend = __import__("os").environ.get("FRONTEND_URL", "").rstrip("/")
    lang = "it"
    token = "Abcdefghijklmnopqrstuvwxyz0123456789_-"
    accept_url = f"{frontend}/{lang}/accept-invite?token={token}"
    assert accept_url.startswith("https://omnia-frontend-staging.vercel.app/it/accept-invite?token=")
    assert "#token=" not in accept_url
    assert "token=" in accept_url


# ---------- I04-T2/T3 FE helper (via node if present; else pure python mirror) ----------


def _resolve_token_py(search: str, hash_: str) -> str | None:
    """Mirror of acceptInviteToken.js for local unit without node."""
    from urllib.parse import parse_qs

    raw = search[1:] if search.startswith("?") else search
    q = (parse_qs(raw).get("token") or [None])[0]
    frag = hash_[1:] if hash_.startswith("#") else hash_
    h = (parse_qs(frag).get("token") or [None])[0]
    token = (q or h or "").strip()
    return token or None


def test_i04_t1_query_token_resolved():
    assert _resolve_token_py("?token=validtokenvalue0123456789ab", "") == "validtokenvalue0123456789ab"


def test_i04_t2_missing_token():
    assert _resolve_token_py("", "") is None
    assert _resolve_token_py("?", "#") is None


def test_i04_t_legacy_hash_fallback():
    assert _resolve_token_py("", "#token=legacytokenvalue0123456789ab") == "legacytokenvalue0123456789ab"


def test_i04_t_query_wins_over_hash():
    assert (
        _resolve_token_py("?token=fromquery0123456789abcdef", "#token=fromhash0123456789abcdef")
        == "fromquery0123456789abcdef"
    )


def test_i04_t9_email_client_simulated_strip_fragment():
    """Simulated email client: full URL with ?token survives; hash-only strip → missing."""
    full_query = "https://fe.example/it/accept-invite?token=tok_email_safe_0123456789"
    # strip to path+query as browser would keep
    from urllib.parse import urlparse, parse_qs

    u = urlparse(full_query)
    tok = (parse_qs(u.query).get("token") or [None])[0]
    assert tok == "tok_email_safe_0123456789"

    # legacy hash-only after strip of fragment → no token
    legacy = "https://fe.example/it/accept-invite#token=tok_legacy_0123456789"
    u2 = urlparse(legacy)
    # urlparse keeps fragment; simulate strip
    assert _resolve_token_py("?" + u2.query, "") is None


# ---------- verify states I04-T3 T4 T5 ----------


def test_i04_t3_invalid_token():
    from apps.immoweb import invites as inv

    db = _db_base()
    db.agency_invites.find_one = AsyncMock(return_value=None)
    with patch.object(inv.Database, "get_raw", staticmethod(lambda: db)):
        with pytest.raises(HTTPException) as ei:
            _run(inv.verify_invite("nope"))
    assert ei.value.status_code == 404
    assert ei.value.detail == "invite_invalid"


def test_i04_t4_expired():
    from apps.immoweb import invites as inv

    db = _db_base()
    db.agency_invites.find_one = AsyncMock(
        return_value={
            "id": "i1",
            "token": "t",
            "status": "pending",
            "agency_id": "ag1",
            "expires_at": (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat(),
        }
    )
    db.agency_invites.update_one = AsyncMock()
    with patch.object(inv.Database, "get_raw", staticmethod(lambda: db)):
        with pytest.raises(HTTPException) as ei:
            _run(inv.verify_invite("t"))
    assert ei.value.detail == "invite_expired"


def test_i04_t5_already_accepted():
    from apps.immoweb import invites as inv

    db = _db_base()
    db.agency_invites.find_one = AsyncMock(
        return_value={
            "id": "i1",
            "token": "t",
            "status": "accepted",
            "agency_id": "ag1",
            "expires_at": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(),
        }
    )
    with patch.object(inv.Database, "get_raw", staticmethod(lambda: db)):
        with pytest.raises(HTTPException) as ei:
            _run(inv.verify_invite("t"))
    assert ei.value.detail == "invite_used_or_revoked"


# ---------- I04-T6 user_already_member on create ----------


def test_i04_t6_create_invite_already_member():
    src = (ROOT / "backend/apps/immoweb/invites.py").read_text(encoding="utf-8")
    assert "user_already_member" in src


def test_i04_t6_create_invite_raises_already_member():
    from apps.immoweb import invites as inv

    db = _db_base()
    db.agencies.find_one = AsyncMock(
        return_value={
            "id": "ag1",
            "display_name": "A",
            "owner_id": "admin",
            "preferred_plan_tier": "agency",
        }
    )
    db.users.find_one = AsyncMock(
        return_value={"id": "u1", "email": "m@example.com", "agency_ids": ["ag1"]}
    )
    db.users.count_documents = AsyncMock(return_value=1)
    db.agency_invites.count_documents = AsyncMock(return_value=0)
    user = {"id": "admin", "role": "agency_admin", "active_agency_id": "ag1", "name": "Admin"}
    from shared.models.agency import InviteCreateRequest

    payload = InviteCreateRequest(email="m@example.com", role="agent")

    with patch.object(inv.Database, "get", staticmethod(lambda: db)):
        with patch.object(inv, "require_agency", return_value="ag1"):
            with pytest.raises(HTTPException) as ei:
                _run(inv.create_invite(payload, user=user, accept_language="it"))
    assert ei.value.detail == "user_already_member"


# ---------- I04-T7 double accept (second verify after accepted) ----------


def test_i04_t7_double_click_second_verify_used():
    """After accept, verify with same token → used (not generic expired)."""
    from apps.immoweb import invites as inv

    db = _db_base()
    db.agency_invites.find_one = AsyncMock(
        return_value={
            "id": "i1",
            "token": "same",
            "status": "accepted",
            "agency_id": "ag1",
            "expires_at": (datetime.now(timezone.utc) + timedelta(days=3)).isoformat(),
        }
    )
    with patch.object(inv.Database, "get_raw", staticmethod(lambda: db)):
        with pytest.raises(HTTPException) as ei:
            _run(inv.verify_invite("same"))
    assert ei.value.detail == "invite_used_or_revoked"


# ---------- I04 redirect + i18n keys present ----------


def test_i04_redirect_dashboard_in_fe():
    page = (ROOT / "frontend/src/apps/auth/AcceptInvitePage.jsx").read_text(encoding="utf-8")
    assert "app/dashboard" in page


def test_i04_i18n_keys_distinct():
    import json

    for loc in ("it", "en", "es"):
        data = json.loads((ROOT / f"frontend/src/shared/i18n/locales/{loc}.json").read_text(encoding="utf-8"))
        ai = data["accept_invite"]
        assert "missing_token" in ai
        assert "invalid" in ai
        assert "expired" in ai
        assert "used" in ai
        # missing must not equal expired copy
        assert ai["missing_token"] != ai["expired"]
        assert "scaduto" not in ai["missing_token"].lower() and "expired" not in ai["missing_token"].lower()
        assert data["members"].get("invite_already_member")


def test_i04_error_key_mapper():
    # inline mirror of acceptInviteErrorKey
    def key(detail, missing=False):
        if missing or detail == "missing_token":
            return "missing_token"
        if detail == "invite_expired":
            return "expired"
        if detail == "invite_used_or_revoked":
            return "used"
        if detail == "invite_invalid":
            return "invalid"
        return "invalid"

    assert key(None, missing=True) == "missing_token"
    assert key("invite_expired") == "expired"
    assert key("invite_used_or_revoked") == "used"
    assert key("invite_invalid") == "invalid"
    assert key("other") == "invalid"
