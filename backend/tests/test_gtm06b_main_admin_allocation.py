"""GTM-06B — Main Admin allocation to org and collaborator (no auto-allocate)."""
from __future__ import annotations

import pytest
from fastapi import HTTPException

from tests.test_b04ii_wallet_ledger import FakeDB, _run, _seed_cc_agency


def _seed_user(db, *, user_id, agency_ids, email=None):
    if not hasattr(db, "users"):
        from tests.test_b04ii_wallet_ledger import FakeColl

        db.users = FakeColl()
    db.users.docs.append(
        {
            "id": user_id,
            "email": email or f"{user_id}@test.it",
            "agency_ids": list(agency_ids),
            "role": "agent",
            "is_active": True,
            "full_name": user_id,
        }
    )


def _topup(db, *, cc_id="cc1", amount=100, key="t1"):
    from shared.billing import credit_wallet_service as mod

    return _run(
        mod.grant_lot(
            db,
            commercial_customer_id=cc_id,
            amount=amount,
            origin="stripe_topup",
            reason="h4",
            idempotency_key=key,
            allocate_to_organization_id=None,
        )
    )


def test_topup_stays_unallocated():
    from shared.billing import credit_wallet_service as mod

    db = FakeDB()
    _seed_cc_agency(db)
    _topup(db, amount=50, key="tu1")
    w = db.cc_credit_wallets.docs[0]
    assert w["balance_unallocated"] == 50
    assert len(db.credit_allocations.docs) == 0
    assert _run(mod.org_spendable_balance(db, "ag1")) == 0


def test_allocate_to_organization():
    from shared.billing import credit_wallet_service as mod

    db = FakeDB()
    _seed_cc_agency(db)
    _topup(db, amount=40, key="tu2")
    created = _run(
        mod.allocate_credits(
            db,
            commercial_customer_id="cc1",
            organization_id="ag1",
            amount=25,
            idempotency_key="ao1",
            payload_fingerprint="fp-ao1",
        )
    )
    assert created
    assert created[0].get("allocation_kind") == "organization"
    assert not created[0].get("assignee_user_id")
    assert _run(mod.org_spendable_balance(db, "ag1")) == 25
    assert db.cc_credit_wallets.docs[0]["balance_unallocated"] == 15


def test_allocate_to_collaborator():
    from shared.billing import credit_wallet_service as mod

    db = FakeDB()
    _seed_cc_agency(db)
    _seed_user(db, user_id="uAgent", agency_ids=["ag1"])
    _topup(db, amount=60, key="tu3")
    created = _run(
        mod.allocate_credits(
            db,
            commercial_customer_id="cc1",
            organization_id="ag1",
            amount=20,
            assignee_user_id="uAgent",
            idempotency_key="au1",
            payload_fingerprint="fp-au1",
        )
    )
    assert created[0]["assignee_user_id"] == "uAgent"
    assert created[0]["allocation_kind"] == "user"
    assert _run(mod.org_spendable_balance(db, "ag1")) == 0
    assert _run(mod.user_spendable_balance(db, "uAgent")) == 20
    assert db.cc_credit_wallets.docs[0]["balance_unallocated"] == 40


def test_allocate_org_and_user_distinct_pools():
    from shared.billing import credit_wallet_service as mod

    db = FakeDB()
    _seed_cc_agency(db)
    _seed_user(db, user_id="uAgent", agency_ids=["ag1"])
    _topup(db, amount=100, key="tu4")
    _run(
        mod.allocate_credits(
            db,
            commercial_customer_id="cc1",
            organization_id="ag1",
            amount=30,
            idempotency_key="m1",
            payload_fingerprint="m1",
        )
    )
    _run(
        mod.allocate_credits(
            db,
            commercial_customer_id="cc1",
            organization_id="ag1",
            amount=15,
            assignee_user_id="uAgent",
            idempotency_key="m2",
            payload_fingerprint="m2",
        )
    )
    assert _run(mod.org_spendable_balance(db, "ag1")) == 30
    assert _run(mod.user_spendable_balance(db, "uAgent")) == 15
    assert db.cc_credit_wallets.docs[0]["balance_unallocated"] == 55


def test_reject_over_unallocated():
    from shared.billing import credit_wallet_service as mod

    db = FakeDB()
    _seed_cc_agency(db)
    _topup(db, amount=10, key="tu5")
    with pytest.raises(HTTPException) as ei:
        _run(
            mod.allocate_credits(
                db,
                commercial_customer_id="cc1",
                organization_id="ag1",
                amount=11,
            )
        )
    assert ei.value.status_code == 409
    assert ei.value.detail["error"] == "insufficient_unallocated_credits"


def test_reject_foreign_collaborator():
    from shared.billing import credit_wallet_service as mod

    db = FakeDB()
    _seed_cc_agency(db, cc_id="cc1", agency_id="ag1")
    _seed_cc_agency(db, cc_id="cc2", agency_id="ag2")
    _seed_user(db, user_id="uOther", agency_ids=["ag2"])
    _topup(db, amount=20, key="tu6")
    with pytest.raises(HTTPException) as ei:
        _run(
            mod.allocate_credits(
                db,
                commercial_customer_id="cc1",
                organization_id="ag1",
                amount=5,
                assignee_user_id="uOther",
            )
        )
    assert ei.value.detail["error"] in (
        "assignee_not_in_commercial_customer",
        "assignee_not_in_organization",
    )


def test_debit_uses_single_source_only():
    from shared.billing import credit_wallet_service as mod

    db = FakeDB()
    _seed_cc_agency(db)
    _seed_user(db, user_id="uAgent", agency_ids=["ag1"])
    _topup(db, amount=100, key="tu7")
    _run(
        mod.allocate_credits(
            db,
            commercial_customer_id="cc1",
            organization_id="ag1",
            amount=40,
            idempotency_key="d1",
            payload_fingerprint="d1",
        )
    )
    _run(
        mod.allocate_credits(
            db,
            commercial_customer_id="cc1",
            organization_id="ag1",
            amount=25,
            assignee_user_id="uAgent",
            idempotency_key="d2",
            payload_fingerprint="d2",
        )
    )
    # Org debit must not touch personal pool
    _run(
        mod.debit_for_organization(
            db, organization_id="ag1", amount=10, reason="org_spend"
        )
    )
    assert _run(mod.org_spendable_balance(db, "ag1")) == 30
    assert _run(mod.user_spendable_balance(db, "uAgent")) == 25
    # User debit must not touch org pool
    _run(
        mod.debit_for_user(
            db,
            user_id="uAgent",
            organization_id="ag1",
            amount=5,
            reason="user_spend",
        )
    )
    assert _run(mod.org_spendable_balance(db, "ag1")) == 30
    assert _run(mod.user_spendable_balance(db, "uAgent")) == 20


def test_revoke_unconsumed_user_allocation():
    from shared.billing import credit_wallet_service as mod

    db = FakeDB()
    _seed_cc_agency(db)
    _seed_user(db, user_id="uAgent", agency_ids=["ag1"])
    _topup(db, amount=50, key="tu8")
    created = _run(
        mod.allocate_credits(
            db,
            commercial_customer_id="cc1",
            organization_id="ag1",
            amount=18,
            assignee_user_id="uAgent",
            idempotency_key="r1",
            payload_fingerprint="r1",
        )
    )
    alloc_id = created[0]["id"]
    _run(
        mod.revoke_allocation(
            db,
            allocation_id=alloc_id,
            commercial_customer_id="cc1",
            reason="revoke_test",
        )
    )
    assert _run(mod.user_spendable_balance(db, "uAgent")) == 0
    assert db.cc_credit_wallets.docs[0]["balance_unallocated"] == 50


def test_allocate_idempotent_replay():
    from shared.billing import credit_wallet_service as mod

    db = FakeDB()
    _seed_cc_agency(db)
    _seed_user(db, user_id="uAgent", agency_ids=["ag1"])
    _topup(db, amount=30, key="tu9")
    a = _run(
        mod.allocate_credits(
            db,
            commercial_customer_id="cc1",
            organization_id="ag1",
            amount=12,
            assignee_user_id="uAgent",
            idempotency_key="idem-u",
            payload_fingerprint="fp-u",
        )
    )
    b = _run(
        mod.allocate_credits(
            db,
            commercial_customer_id="cc1",
            organization_id="ag1",
            amount=12,
            assignee_user_id="uAgent",
            idempotency_key="idem-u",
            payload_fingerprint="fp-u",
        )
    )
    assert [x["id"] for x in a] == [x["id"] for x in b]
    assert _run(mod.user_spendable_balance(db, "uAgent")) == 12
    assert db.cc_credit_wallets.docs[0]["balance_unallocated"] == 18


def test_balances_square_after_mixed_ops():
    from shared.billing import credit_wallet_service as mod

    db = FakeDB()
    _seed_cc_agency(db)
    _seed_user(db, user_id="uAgent", agency_ids=["ag1"])
    _topup(db, amount=100, key="tu10")
    _run(
        mod.allocate_credits(
            db,
            commercial_customer_id="cc1",
            organization_id="ag1",
            amount=40,
            idempotency_key="sq1",
            payload_fingerprint="sq1",
        )
    )
    _run(
        mod.allocate_credits(
            db,
            commercial_customer_id="cc1",
            organization_id="ag1",
            amount=20,
            assignee_user_id="uAgent",
            idempotency_key="sq2",
            payload_fingerprint="sq2",
        )
    )
    _run(mod.debit_for_organization(db, organization_id="ag1", amount=5, reason="x"))
    _run(
        mod.debit_for_user(
            db, user_id="uAgent", organization_id="ag1", amount=3, reason="y"
        )
    )
    w = db.cc_credit_wallets.docs[0]
    org_sp = _run(mod.org_spendable_balance(db, "ag1"))
    user_sp = _run(mod.user_spendable_balance(db, "uAgent"))
    # total = unallocated + org remaining + user remaining
    assert w["balance_unallocated"] + org_sp + user_sp == w["balance_total"]
    assert org_sp == 35
    assert user_sp == 17
    assert w["balance_unallocated"] == 40
