"""GTM-06 — pilot wallet spend gate: unallocated centrale ≠ spendibile filiale.

B04-DES-04: Main Admin alloca; Branch spende solo allocazioni.
Non auto-alloca top-up (D-175 C6 invariato).
"""
from __future__ import annotations

import pytest
from fastapi import HTTPException

from tests.test_b04ii_wallet_ledger import FakeDB, _run, _seed_cc_agency


def test_snapshot_unallocated_vs_spendable_after_grant_no_allocate():
    from shared.billing import credit_wallet_service as mod

    db = FakeDB()
    _seed_cc_agency(db, cc_id="cc1", agency_id="ag1")
    _run(
        mod.grant_lot(
            db,
            commercial_customer_id="cc1",
            amount=100,
            origin="stripe_topup",
            reason="h4",
            idempotency_key="topup-1",
            allocate_to_organization_id=None,
        )
    )
    snap = _run(mod.agency_spend_gate_snapshot(db, "ag1"))
    assert snap["spendable"] == 0
    assert snap["unallocated"] == 100
    assert snap["commercial_customer_id"] == "cc1"


def test_snapshot_after_allocate_is_spendable():
    from shared.billing import credit_wallet_service as mod

    db = FakeDB()
    _seed_cc_agency(db, cc_id="cc1", agency_id="ag1")
    _run(
        mod.grant_lot(
            db,
            commercial_customer_id="cc1",
            amount=40,
            origin="stripe_topup",
            reason="h4",
            idempotency_key="topup-2",
            allocate_to_organization_id="ag1",
        )
    )
    snap = _run(mod.agency_spend_gate_snapshot(db, "ag1"))
    assert snap["spendable"] == 40
    assert snap["unallocated"] == 0


def test_insufficient_detail_credits_unallocated_code():
    from shared.billing.credit_wallet_service import insufficient_credits_detail

    d = insufficient_credits_detail(required=10, spendable=0, unallocated=50)
    assert d["error"] == "credits_unallocated"
    assert d["unallocated"] == 50
    assert d["spendable"] == 0
    assert "Main Admin" in d["message"]

    d2 = insufficient_credits_detail(required=10, spendable=0, unallocated=0)
    assert d2["error"] == "insufficient_credits"


def test_debit_reports_credits_unallocated_when_central_has_pool():
    from shared.billing import credit_wallet_service as mod

    db = FakeDB()
    _seed_cc_agency(db, cc_id="cc1", agency_id="ag1")
    _run(
        mod.grant_lot(
            db,
            commercial_customer_id="cc1",
            amount=80,
            origin="stripe_topup",
            reason="h4",
            idempotency_key="topup-3",
            allocate_to_organization_id=None,
        )
    )
    with pytest.raises(HTTPException) as ei:
        _run(
            mod.debit_for_organization(
                db, organization_id="ag1", amount=5, reason="staging"
            )
        )
    assert ei.value.status_code == 402
    assert ei.value.detail["error"] == "credits_unallocated"
    assert ei.value.detail["unallocated"] == 80


def test_debit_cross_cc_still_isolated():
    """Una P.IVA non spende il wallet di un'altra (allocazioni solo sulla propria org)."""
    from shared.billing import credit_wallet_service as mod

    db = FakeDB()
    _seed_cc_agency(db, cc_id="ccA", agency_id="agA")
    _seed_cc_agency(db, cc_id="ccB", agency_id="agB")
    _run(
        mod.grant_lot(
            db,
            commercial_customer_id="ccA",
            amount=50,
            origin="stripe_topup",
            reason="h4",
            idempotency_key="a1",
            allocate_to_organization_id="agA",
        )
    )
    # agB has no allocations — must fail; cannot see ccA pool as spendable
    snap_b = _run(mod.agency_spend_gate_snapshot(db, "agB"))
    assert snap_b["spendable"] == 0
    assert snap_b["unallocated"] == 0  # ccB empty
    with pytest.raises(HTTPException) as ei:
        _run(
            mod.debit_for_organization(
                db, organization_id="agB", amount=1, reason="steal"
            )
        )
    assert ei.value.detail["error"] == "insufficient_credits"


def test_no_autonomous_branch_wallet_on_grant_without_allocate():
    """Grant senza allocate non crea credit_allocations per la filiale."""
    from shared.billing import credit_wallet_service as mod

    db = FakeDB()
    _seed_cc_agency(db, cc_id="cc1", agency_id="ag1")
    _run(
        mod.grant_lot(
            db,
            commercial_customer_id="cc1",
            amount=10,
            origin="stripe_topup",
            reason="h4",
            idempotency_key="na1",
            allocate_to_organization_id=None,
        )
    )
    assert db.cc_credit_wallets.docs[0]["commercial_customer_id"] == "cc1"
    assert len(db.credit_allocations.docs) == 0
    # mirror filiale resta 0
    mirrors = [w for w in db.credit_wallets.docs if w.get("agency_id") == "ag1"]
    bal = int((mirrors[0].get("balance") if mirrors else 0) or 0)
    assert bal == 0


def test_staging_api_wires_spend_gate_helpers():
    """Static wiring check — evita import fal/PIL/httpx assenti nel venv minimo."""
    from pathlib import Path

    src = Path(__file__).resolve().parents[1] / "apps" / "immoweb" / "staging_api.py"
    text = src.read_text(encoding="utf-8")
    assert "agency_spend_gate_snapshot" in text
    assert "insufficient_credits_detail" in text
    assert "needs_allocation" in text
    assert 'credit_wallets.find_one({"agency_id"' not in text
