"""AUTH-NAMES-57 vs BACKUP_COLLECTIONS — classificazione esplicita.

Fallisce se il set commerciale noto cambia senza aggiornare:
- fixture nomi, oppure
- KNOWN_JSONL_GAPS / BACKUP_PHANTOMS_NOT_IN_COMMERCIAL_57.

Non modifica la logica di backup runtime.
"""
from __future__ import annotations

from pathlib import Path

from apps.immoweb.backup_scope import BACKUP_COLLECTIONS

FIXTURE = (
    Path(__file__).resolve().parent
    / "fixtures"
    / "omnia_commercial_collections_auth_names_57.txt"
)

# Presenti in DB commerciale 2026-11-30 ma assenti da BACKUP_COLLECTIONS (JSONL).
# Devono rientrare nel mongodump EXT-001 (--db=omnia). Motivazione: gap JSONL.
KNOWN_JSONL_GAPS: frozenset[str] = frozenset(
    {
        "al_audit",
        "al_legal_sessions",
        "credit_compensate_journal",
        "credit_transactions",
        "domain_checks",
        "email_verification_tokens",
        "hal_knowledge_chunks",
        "hal_knowledge_meta",
        "hal_knowledge_sessions",
        "lead_score_cache",
        "login_attempts",
        "matches",
        "mls_document_requests",
        "mls_rating_dispute_audit",
        "mls_visit_feedback",
        "ops_alerts",
        "password_reset_tokens",
        "portal_news_cache",
        "property_stat_days",
        "rate_limit_events",
        "request_match_notifications",
    }
)

# Dichiarate in BACKUP_COLLECTIONS ma assenti dalla lista AUTH-NAMES-57.
BACKUP_PHANTOMS_NOT_IN_COMMERCIAL_57: frozenset[str] = frozenset(
    {
        "activities",
        "ai_client_import_drafts",
        "b2c_visura_orders",
        "commercial_reactivation_derogations",
        "favorites",
        "groups",
        "mls_chat_messages",
        "mls_inventory",
        "mls_offers",
        "mls_partners",
        "modulistica_documents",
        "provider_flags",
        "publishing_connections",
        "saved_searches",
        "security_events",
    }
)


def _load_founder_names() -> set[str]:
    names: set[str] = set()
    for line in FIXTURE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        names.add(line)
    return names


def test_auth_names_57_fixture_count():
    names = _load_founder_names()
    assert len(names) == 57


def test_jsonl_gap_and_phantoms_match_diff():
    db = _load_founder_names()
    bak = set(BACKUP_COLLECTIONS)
    assert db - bak == KNOWN_JSONL_GAPS
    assert bak - db == BACKUP_PHANTOMS_NOT_IN_COMMERCIAL_57


def test_every_commercial_collection_is_classified():
    """Ogni nome in DB deve essere in bak JSONL OPPURE in KNOWN_JSONL_GAPS."""
    db = _load_founder_names()
    bak = set(BACKUP_COLLECTIONS)
    unclassified = db - bak - KNOWN_JSONL_GAPS
    assert not unclassified, f"collection commerciali non classificate: {sorted(unclassified)}"


def test_intersection_size():
    db = _load_founder_names()
    bak = set(BACKUP_COLLECTIONS)
    assert len(db & bak) == 36
    assert len(KNOWN_JSONL_GAPS) == 21
    assert len(BACKUP_PHANTOMS_NOT_IN_COMMERCIAL_57) == 15
