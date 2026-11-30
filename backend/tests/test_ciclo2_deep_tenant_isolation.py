"""Ciclo 2 — deep tenant isolation + B01 membership bind + RBAC endpoint guards."""
from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException


def _run(coro):
    return asyncio.run(coro)


# ---------- B01 request-scoped tenant bind ----------


def test_get_current_user_binds_agency_to_active_membership_only():
    """Stale agency_ids must not widen tenant context beyond active membership."""
    from shared.auth import dependencies as dep

    class DB:
        users = MagicMock()
        users.find_one = AsyncMock(
            return_value={
                "id": "u1",
                "email": "a@x.it",
                "role": "agency_admin",
                "is_active": True,
                # Stale multi-org list (legacy / attack surface)
                "agency_ids": ["ag-A1", "ag-A2", "ag-B1"],
                "active_agency_id": "ag-A2",
            }
        )

    fake_request = MagicMock()
    with (
        patch.object(dep, "get_token_from_request", AsyncMock(return_value="tok")),
        patch.object(dep, "decode_token", return_value={"type": "access", "sub": "u1"}),
        patch.object(dep.Database, "get", staticmethod(lambda: DB())),
        patch("shared.auth.session_store.assert_access_session", lambda u, p: None),
        patch(
            "shared.auth.membership_service.get_active_membership",
            AsyncMock(
                return_value={
                    "id": "m1",
                    "organization_id": "ag-A1",
                    "operational_role": "agent",
                    "membership_status": "active",
                }
            ),
        ),
        patch("shared.db.tenant_guard.set_current_role") as set_role,
        patch.object(dep, "set_current_agency_id") as set_aid,
        patch(
            "shared.billing.commercial_access.enforce_commercial_access",
            AsyncMock(),
        ),
    ):
        user = _run(dep.get_current_user(fake_request))

    assert user["role"] == "agent"
    assert user["agency_ids"] == ["ag-A1"]
    assert user["active_agency_id"] == "ag-A1"
    assert user.get("membership_id") == "m1"
    set_aid.assert_called_with("ag-A1")
    set_role.assert_called()


def test_set_active_agency_rejects_org_without_active_membership():
    from apps.core import auth as auth_mod

    db = MagicMock()
    db.users = MagicMock()
    db.users.update_one = AsyncMock()
    db.security_events = MagicMock()
    db.security_events.insert_one = AsyncMock()

    user = {
        "id": "u1",
        "role": "agency_admin",
        "agency_ids": ["ag-A1"],  # get_current_user already bound
        "active_agency_id": "ag-A1",
    }
    with (
        patch.object(auth_mod.Database, "get", staticmethod(lambda: db)),
        patch(
            "shared.auth.membership_service.get_active_membership",
            AsyncMock(
                return_value={
                    "organization_id": "ag-A1",
                    "operational_role": "agency_admin",
                }
            ),
        ),
    ):
        with pytest.raises(HTTPException) as ei:
            _run(auth_mod.set_active_agency({"agency_id": "ag-A2"}, user=user))
    assert ei.value.status_code == 403
    assert ei.value.detail == "agency_not_active_membership"
    db.users.update_one.assert_not_awaited()


def test_set_active_agency_allows_matching_membership():
    from apps.core import auth as auth_mod

    db = MagicMock()
    db.users = MagicMock()
    db.users.update_one = AsyncMock()
    db.security_events = MagicMock()
    db.security_events.insert_one = AsyncMock()

    user = {
        "id": "u1",
        "role": "agency_admin",
        "agency_ids": ["ag-A1"],
        "active_agency_id": "ag-A1",
    }
    with (
        patch.object(auth_mod.Database, "get", staticmethod(lambda: db)),
        patch(
            "shared.auth.membership_service.get_active_membership",
            AsyncMock(
                return_value={
                    "organization_id": "ag-A1",
                    "operational_role": "agency_admin",
                }
            ),
        ),
    ):
        out = _run(auth_mod.set_active_agency({"agency_id": "ag-A1"}, user=user))
    assert out["active_agency_id"] == "ag-A1"
    db.users.update_one.assert_awaited()
    db.security_events.insert_one.assert_awaited()


# ---------- Tenant guard still forces agency_id (A vs B) ----------


def test_tenant_inject_overwrites_client_supplied_agency_id():
    from shared.db import tenant_guard as tg
    from shared.db.connection import set_current_agency_id

    set_current_agency_id("ag-A1")
    tg.set_tenant_enforce(True)
    tg.tenant_bypass(False)
    tg.set_current_role("agent")
    try:
        flt = tg._inject_filter({"id": "client-B", "agency_id": "ag-B1"})
        assert flt["agency_id"] == "ag-A1"
        assert flt["id"] == "client-B"
    finally:
        tg.set_tenant_enforce(False)
        set_current_agency_id(None)


def test_same_cc_orgs_a1_a2_remain_isolated_by_inject():
    """Same CommercialCustomer, different orgs: inject never trusts foreign agency_id."""
    from shared.db import tenant_guard as tg
    from shared.db.connection import set_current_agency_id

    tg.set_tenant_enforce(True)
    tg.tenant_bypass(False)
    tg.set_current_role("agency_admin")
    try:
        set_current_agency_id("ag-A1")
        assert tg._inject_filter({"agency_id": "ag-A2"})["agency_id"] == "ag-A1"
        set_current_agency_id("ag-A2")
        assert tg._inject_filter({"agency_id": "ag-A1"})["agency_id"] == "ag-A2"
        set_current_agency_id("ag-B1")
        assert tg._inject_filter({"agency_id": "ag-A1"})["agency_id"] == "ag-B1"
    finally:
        tg.set_tenant_enforce(False)
        set_current_agency_id(None)


# ---------- RBAC endpoints: cross-org / escalation ----------


def test_change_role_cross_org_member_404():
    from apps.immoweb import agencies as ag
    from apps.immoweb.agencies import MemberRoleBody

    db = MagicMock()
    db.users = MagicMock()
    db.users.find_one = AsyncMock(return_value=None)  # not in this agency
    actor = {"id": "adminA1", "role": "agency_admin", "active_agency_id": "ag-A1"}
    with (
        patch.object(ag.Database, "get", staticmethod(lambda: db)),
        patch.object(ag, "require_agency", return_value="ag-A1"),
    ):
        with pytest.raises(HTTPException) as ei:
            _run(
                ag.change_member_role(
                    "user-B1",
                    MemberRoleBody(role="agent"),
                    user=actor,
                )
            )
    assert ei.value.status_code == 404


def test_suspend_rejects_self_and_owner():
    from apps.immoweb import agencies as ag

    db = MagicMock()
    db.users = MagicMock()
    db.agencies = MagicMock()
    db.agencies.find_one = AsyncMock(return_value={"owner_id": "owner1"})
    actor = {"id": "owner1", "role": "agency_admin", "active_agency_id": "ag-A1"}
    with (
        patch.object(ag.Database, "get", staticmethod(lambda: db)),
        patch.object(ag, "require_agency", return_value="ag-A1"),
    ):
        with pytest.raises(HTTPException) as ei:
            _run(ag.suspend_member("owner1", user=actor))
    assert ei.value.detail in ("self_suspend_forbidden", "owner_suspend_forbidden")


def test_branch_admin_cannot_change_roles():
    from shared.auth.dependencies import require_roles_exact

    guard = require_roles_exact("agency_admin", "super_admin", "group_admin")

    class DB:
        users = MagicMock()
        users.find_one = AsyncMock(
            return_value={
                "id": "u",
                "role": "branch_admin",
                "is_active": True,
                "email_verified": True,
                "agency_ids": ["ag1"],
                "active_agency_id": "ag1",
            }
        )

    req = MagicMock()
    with (
        patch("shared.auth.dependencies.get_token_from_request", AsyncMock(return_value="tok")),
        patch("shared.auth.dependencies.decode_token", return_value={"type": "access", "sub": "u"}),
        patch("shared.auth.dependencies.Database.get", staticmethod(lambda: DB())),
        patch("shared.auth.session_store.assert_access_session", lambda u, p: None),
        patch(
            "shared.auth.membership_service.get_active_membership",
            AsyncMock(
                return_value={
                    "organization_id": "ag1",
                    "operational_role": "branch_admin",
                    "id": "m",
                }
            ),
        ),
        patch("shared.db.tenant_guard.set_current_role"),
        patch("shared.db.connection.set_current_agency_id"),
        patch(
            "shared.billing.commercial_access.enforce_commercial_access",
            AsyncMock(),
        ),
    ):
        with pytest.raises(HTTPException) as ei:
            _run(guard(req))
    assert ei.value.status_code == 403


# ---------- security_events anti-forgery ----------


def test_security_event_strips_forged_actor_from_detail():
    from shared.auth import security_audit as sa

    db = MagicMock()
    db.security_events = MagicMock()
    db.security_events.insert_one = AsyncMock()

    _run(
        sa.record_security_event(
            db,
            event="role_changed",
            actor_user_id="real-admin",
            actor_role="agency_admin",
            target_user_id="u2",
            organization_id="ag1",
            detail={
                "actor_user_id": "attacker",
                "actor_role": "super_admin",
                "reason": "ok-reason",
                "password": "should-drop",
            },
        )
    )
    doc = db.security_events.insert_one.await_args[0][0]
    assert doc["actor_user_id"] == "real-admin"
    assert doc["actor_role"] == "agency_admin"
    assert "actor_user_id" not in doc["detail"]
    assert "password" not in doc["detail"]
    assert doc["detail"].get("reason") == "ok-reason"
    assert doc.get("source") == "server"


# ---------- wallet: branch_admin still blocked (regression pointer) ----------


def test_require_roles_exact_blocks_branch_admin_for_wallet_style():
    from shared.auth.dependencies import require_roles_exact

    guard = require_roles_exact("agency_admin", "group_admin", "super_admin")

    class DB:
        users = MagicMock()
        users.find_one = AsyncMock(
            return_value={
                "id": "ba",
                "role": "branch_admin",
                "is_active": True,
                "email_verified": True,
                "agency_ids": ["ag1"],
                "active_agency_id": "ag1",
            }
        )

    with (
        patch("shared.auth.dependencies.get_token_from_request", AsyncMock(return_value="tok")),
        patch("shared.auth.dependencies.decode_token", return_value={"type": "access", "sub": "ba"}),
        patch("shared.auth.dependencies.Database.get", staticmethod(lambda: DB())),
        patch("shared.auth.session_store.assert_access_session", lambda u, p: None),
        patch(
            "shared.auth.membership_service.get_active_membership",
            AsyncMock(
                return_value={
                    "organization_id": "ag1",
                    "operational_role": "branch_admin",
                    "id": "m",
                }
            ),
        ),
        patch("shared.db.tenant_guard.set_current_role"),
        patch("shared.db.connection.set_current_agency_id"),
        patch(
            "shared.billing.commercial_access.enforce_commercial_access",
            AsyncMock(),
        ),
    ):
        with pytest.raises(HTTPException) as ei:
            _run(guard(MagicMock()))
    assert ei.value.status_code == 403
