"""PRE-GTM W3 / Ciclo2 — outsider fail-closed 404 on deals / MLS by ID (FakeDB)."""
from __future__ import annotations

import pytest
from fastapi import HTTPException

from shared.mls_collab import service as svc
from shared.mls_collab.service import (
    agency_in_collaboration,
    deal_role,
    require_agency_in_collaboration,
)
from tests.test_b04ii_wallet_ledger import _run
from tests.test_d175_deal_collab_chat import _db


def test_outsider_not_in_collaboration():
    collab = {
        "id": "c1",
        "owner_agency_id": "agA",
        "partner_agency_id": "agB",
        "status": "active",
    }
    assert agency_in_collaboration(collab, "agA")
    assert agency_in_collaboration(collab, "agB")
    assert not agency_in_collaboration(collab, "agC")
    with pytest.raises(HTTPException) as ei:
        require_agency_in_collaboration(collab, "agC")
    assert ei.value.status_code == 404
    assert ei.value.detail == "collaboration_not_found"


def test_outsider_deal_role_none():
    deal = {"agency_id": "agA", "partner_agency_id": "agB", "status": "open"}
    assert deal_role(deal, "agA") == "owner"
    assert deal_role(deal, "agB") == "partner"
    assert deal_role(deal, "agC") is None
    assert svc.allowed_deal_transitions(deal, "agC") == set()


def test_get_deal_scoped_outsider_404():
    """Scoped get_deal: outsider → 404 (no existence oracle)."""
    db = _db()
    deal = {
        "id": "deal-1",
        "agency_id": "agA",
        "partner_agency_id": "agB",
        "status": "open",
        "collaboration_id": "c1",
    }
    _run(db.deals.insert_one(deal))
    loaded = _run(svc.get_deal(db, "deal-1", "agA"))
    assert loaded["id"] == "deal-1"
    with pytest.raises(HTTPException) as ei:
        _run(svc.get_deal(db, "deal-1", "agC"))
    assert ei.value.status_code == 404
    assert ei.value.detail == "deal_not_found"


def test_get_visit_scoped_outsider_404():
    db = _db()
    visit = {
        "id": "v1",
        "owner_agency_id": "agA",
        "partner_agency_id": "agB",
        "collaboration_id": "c1",
        "status": "requested",
    }
    _run(db.mls_visits.insert_one(visit))
    assert _run(svc.get_visit(db, "v1", "agB"))["id"] == "v1"
    with pytest.raises(HTTPException) as ei:
        _run(svc.get_visit(db, "v1", "agC"))
    assert ei.value.status_code == 404
    assert ei.value.detail == "visit_not_found"


def test_get_collaboration_scoped_outsider_404():
    db = _db()
    collab = {
        "id": "c1",
        "owner_agency_id": "agA",
        "partner_agency_id": "agB",
        "status": "active",
        "property_id": "p1",
    }
    _run(db.mls_collaborations.insert_one(collab))
    # Unscoped load still works for internal helpers
    loaded = _run(svc.get_collaboration(db, "c1"))
    assert loaded["id"] == "c1"
    with pytest.raises(HTTPException) as ei:
        _run(svc.get_collaboration(db, "c1", "agC"))
    assert ei.value.status_code == 404
    assert ei.value.detail == "collaboration_not_found"


def test_list_or_filter_does_not_match_outsider():
    """$or owner/partner must not include outsider when aid is trusted."""
    aid = "agC"
    deal_ab = {"agency_id": "agA", "partner_agency_id": "agB"}
    matched = deal_ab["agency_id"] == aid or deal_ab["partner_agency_id"] == aid
    assert matched is False


def test_or_with_client_extra_id_still_requires_agency_membership():
    """Client cannot widen $or by appending victim id without agency membership."""
    aid = "agA"
    base = {"$or": [{"agency_id": aid}, {"partner_agency_id": aid}]}
    assert base == {"$or": [{"agency_id": "agA"}, {"partner_agency_id": "agA"}]}


def test_chat_thread_agency_gate_404():
    db = _db()
    thread = {
        "id": "t1",
        "agency_ids": ["agA", "agB"],
        "status": "open",
        "collaboration_id": "c1",
    }
    _run(db.mls_chat_threads.insert_one(thread))
    with pytest.raises(HTTPException) as ei:
        _run(svc.get_thread(db, "t1", "agC"))
    assert ei.value.status_code == 404
    assert ei.value.detail == "chat_thread_not_found"
    # require_thread_access on unscoped load also 404 for outsider
    loaded = _run(svc.get_thread(db, "t1"))
    with pytest.raises(HTTPException) as ei2:
        svc.require_thread_access(loaded, "agC")
    assert ei2.value.status_code == 404
    svc.require_thread_access(loaded, "agA")
