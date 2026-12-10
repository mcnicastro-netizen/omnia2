"""GTM-07 V5-R2 — cc_credit_ledger attribution on personal/org consume."""
from __future__ import annotations

from tests.test_b04ii_wallet_ledger import FakeDB, _run, _seed_cc_agency
from tests.test_gtm06b_main_admin_allocation import _seed_user, _topup


def _consumes(db):
    from shared.billing.credit_wallet_service import ENTRY_CONSUME

    return [e for e in db.cc_credit_ledger.docs if e.get("entry_type") == ENTRY_CONSUME]


def test_personal_consume_ledger_has_assignee_and_user_source():
    from shared.billing import credit_wallet_service as mod

    db = FakeDB()
    _seed_cc_agency(db)
    _seed_user(db, user_id="uAgent", agency_ids=["ag1"])
    _topup(db, amount=100, key="r2-tu1")
    _run(
        mod.allocate_credits(
            db,
            commercial_customer_id="cc1",
            organization_id="ag1",
            amount=40,
            idempotency_key="r2-org",
            payload_fingerprint="r2-org",
        )
    )
    _run(
        mod.allocate_credits(
            db,
            commercial_customer_id="cc1",
            organization_id="ag1",
            amount=30,
            assignee_user_id="uAgent",
            idempotency_key="r2-user",
            payload_fingerprint="r2-user",
        )
    )

    _run(
        mod.debit_for_user(
            db,
            user_id="uAgent",
            organization_id="ag1",
            amount=18,
            reason="virtual_staging_render",
            ref_id="job-user-1",
            ref_type="virtual_staging_job",
        )
    )

    assert _run(mod.org_spendable_balance(db, "ag1")) == 40
    assert _run(mod.user_spendable_balance(db, "uAgent")) == 12

    consumes = _consumes(db)
    assert len(consumes) == 1
    row = consumes[0]
    assert row["delta"] == -18
    assert row.get("assignee_user_id") == "uAgent"
    assert row.get("credit_source") == "user"
    assert row.get("ref_id") == "job-user-1"
    assert row.get("organization_id") == "ag1"


def test_org_consume_ledger_has_organization_source_no_assignee():
    from shared.billing import credit_wallet_service as mod

    db = FakeDB()
    _seed_cc_agency(db)
    _seed_user(db, user_id="uAgent", agency_ids=["ag1"])
    _topup(db, amount=100, key="r2-tu2")
    _run(
        mod.allocate_credits(
            db,
            commercial_customer_id="cc1",
            organization_id="ag1",
            amount=40,
            idempotency_key="r2-org2",
            payload_fingerprint="r2-org2",
        )
    )
    _run(
        mod.allocate_credits(
            db,
            commercial_customer_id="cc1",
            organization_id="ag1",
            amount=30,
            assignee_user_id="uAgent",
            idempotency_key="r2-user2",
            payload_fingerprint="r2-user2",
        )
    )

    _run(
        mod.debit_for_organization(
            db,
            organization_id="ag1",
            amount=18,
            reason="virtual_staging_render",
            ref_id="job-org-1",
            ref_type="virtual_staging_job",
        )
    )

    assert _run(mod.org_spendable_balance(db, "ag1")) == 22
    assert _run(mod.user_spendable_balance(db, "uAgent")) == 30

    consumes = _consumes(db)
    assert len(consumes) == 1
    row = consumes[0]
    assert row["delta"] == -18
    assert "assignee_user_id" not in row
    assert row.get("credit_source") == "organization"
    assert row.get("ref_id") == "job-org-1"


def test_mixed_debits_single_charge_each_and_no_source_blend():
    from shared.billing import credit_wallet_service as mod

    db = FakeDB()
    _seed_cc_agency(db)
    _seed_user(db, user_id="uAgent", agency_ids=["ag1"])
    _topup(db, amount=100, key="r2-tu3")
    _run(
        mod.allocate_credits(
            db,
            commercial_customer_id="cc1",
            organization_id="ag1",
            amount=40,
            idempotency_key="r2-o3",
            payload_fingerprint="r2-o3",
        )
    )
    _run(
        mod.allocate_credits(
            db,
            commercial_customer_id="cc1",
            organization_id="ag1",
            amount=40,
            assignee_user_id="uAgent",
            idempotency_key="r2-u3",
            payload_fingerprint="r2-u3",
        )
    )

    _run(
        mod.debit_for_organization(
            db, organization_id="ag1", amount=18, reason="org", ref_id="j-a"
        )
    )
    _run(
        mod.debit_for_user(
            db,
            user_id="uAgent",
            organization_id="ag1",
            amount=18,
            reason="user",
            ref_id="j-b",
        )
    )

    assert _run(mod.org_spendable_balance(db, "ag1")) == 22
    assert _run(mod.user_spendable_balance(db, "uAgent")) == 22

    consumes = _consumes(db)
    assert len(consumes) == 2
    by_ref = {c["ref_id"]: c for c in consumes}
    assert by_ref["j-a"]["credit_source"] == "organization"
    assert "assignee_user_id" not in by_ref["j-a"]
    assert by_ref["j-a"]["delta"] == -18
    assert by_ref["j-b"]["credit_source"] == "user"
    assert by_ref["j-b"]["assignee_user_id"] == "uAgent"
    assert by_ref["j-b"]["delta"] == -18
    # total charged exactly 36 once
    assert sum(-c["delta"] for c in consumes) == 36
