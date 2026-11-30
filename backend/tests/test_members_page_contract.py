"""FE contract — MembersPage RBAC controls present (Ciclo 1B / #249).

Static scan: no browser. Ensures suspend/unsuspend/revoke/role controls
remain wired with stable data-testid for future E2E.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MEMBERS = ROOT / "frontend" / "src" / "apps" / "immoweb" / "MembersPage.jsx"


def test_members_page_file_exists():
    assert MEMBERS.is_file(), f"missing {MEMBERS}"


def test_members_page_exposes_rbac_actions():
    src = MEMBERS.read_text(encoding="utf-8")
    for needle in (
        "suspendMember",
        "unsuspendMember",
        "changeRole",
        "revoke",
        "data-testid={`suspend-member-${m.id}`}",
        "data-testid={`unsuspend-member-${m.id}`}",
        "data-testid={`revoke-invite-${inv.id}`}",
        "/app/agencies/me/members/",
    ):
        assert needle in src, f"MembersPage missing: {needle}"


def test_members_page_self_and_owner_guards_surfaced():
    src = MEMBERS.read_text(encoding="utf-8")
    assert "self_suspend_forbidden" in src
    assert "owner_suspend_forbidden" in src
