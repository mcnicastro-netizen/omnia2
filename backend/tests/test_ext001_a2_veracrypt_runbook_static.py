"""Static coherence checks for EXT-001 A2 VeraCrypt runbook (docs only).

No Railway, no Mongo commercial, no Toshiba. Pure filesystem assertions.
"""
from __future__ import annotations

from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
RUNBOOK = REPO / "docs/ops/EXT001-A2-WINDOWS-VERACRYPT-RUNBOOK.md"
AUTH_REQ = REPO / "docs/ops/FOUNDER-AUTH-REQUEST-COMMERCIAL-MONGO-COPY.md"
AUTH_B_REQ = REPO / "docs/ops/FOUNDER-AUTH-REQUEST-EXT001-A2-AUTH-B.md"
REGISTRY = REPO / "docs/ops/EXTERNAL-OPERATIONS-AUTH-REGISTRY.md"
COMPLETION = REPO / "docs/reports/EXT001-A2-VERACRYPT-COMPLETION-2026-12-01.md"
BITLOCKER = REPO / "docs/ops/EXT001-A2-WINDOWS-BITLOCKER-RUNBOOK.md"
DR_COMPLETE = REPO / "docs/reports/OMNIA-DR-COMPLETE-RECOVERY-AND-GTM-READINESS.md"


@pytest.fixture(scope="module")
def runbook() -> str:
    assert RUNBOOK.is_file(), f"missing {RUNBOOK}"
    return RUNBOOK.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def auth_req() -> str:
    assert AUTH_REQ.is_file()
    return AUTH_REQ.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def registry() -> str:
    assert REGISTRY.is_file()
    return REGISTRY.read_text(encoding="utf-8")


def test_runbook_version_is_1_4_final(runbook: str):
    assert "**Versione:** **1.4 FINAL**" in runbook
    assert "AUTH A PASS" in runbook
    assert "Auth B:" in runbook and "non concessa" in runbook


def test_auth_a_b_c_templates_present(runbook: str):
    assert "AUTORIZZAZIONE PREFLIGHT READ-ONLY EXT-001 A2" in runbook
    assert "AUTORIZZAZIONE ESPLICITA AUTH B" in runbook
    assert "FOUNDER-AUTH-REQUEST-EXT001-A2-AUTH-B.md" in runbook
    assert "AUTORIZZAZIONE RESTORE DRILL EXT-001 / EXT-003" in runbook
    assert "Auth A = **PASS**" in runbook
    assert "Auth B = **non concessa**" in runbook
    assert "Auth C = **non concessa**" in runbook


def test_auth_a_does_not_require_mount(runbook: str):
    assert "non** richiede montare il Toshiba" in runbook or "non richiede montare" in runbook.lower()
    assert "solo prima di Auth B" in runbook


def test_mongo_identity_two_services(runbook: str):
    assert "MongoDB-mkOx" in runbook
    assert "omnia-api" in runbook
    assert "${{NomeServizio.MONGO_URL}}" in runbook or "${{" in runbook


def test_mongodump_complete_command(runbook: str):
    assert "mongodump --host 127.0.0.1 --port 27017" in runbook
    assert "--db omnia" in runbook
    assert "--gzip --archive=" in runbook
    assert "authenticationDatabase admin" in runbook


def test_dryrun_requires_explicit_host_port(runbook: str):
    assert "mongorestore --host 127.0.0.1 --port 27018" in runbook
    assert "VIETATO** omettere `--host`/`--port`" in runbook or "VIETATO" in runbook
    assert "--dryRun" in runbook
    # Auth B: no commercial/tunnel dryRun command as default path
    assert "fuori Auth B" in runbook
    assert "Nessun** dryRun via tunnel" in runbook or "nessun** dryRun via tunnel" in runbook.lower()


def test_dbpath_never_on_v(runbook: str):
    assert "mai** su `V:`" in runbook or "Mai" in runbook
    assert "LOCALAPPDATA" in runbook
    assert "--dbpath" in runbook
    assert "201 MB" in runbook
    # Forbid instructing mongod --dbpath V:
    for line in runbook.splitlines():
        low = line.lower().replace(" ", "")
        if "mongod" in low and "--dbpath" in low:
            assert "v:\\" not in low and "v:/" not in low and 'dbpath"v:' not in low


def test_no_format_d_or_overwrite_container(runbook: str):
    assert "non** formattato" in runbook or "no** format" in runbook.lower() or "non formattato" in runbook.lower()
    assert "omnia-ext001.hc" in runbook
    assert "512 MB" in runbook
    assert "formattare `D:`" in runbook or "format `D:`" in runbook.lower() or "formattare D:" in runbook


def test_railway_connect_explicit_flags(runbook: str):
    assert "railway connect $RailMongo --project $RailProject --environment $RailEnv --tunnel-only -P 27017" in runbook
    assert "railway link" in runbook  # as forbidden
    assert "`railway link`" in runbook or "railway link" in runbook
    assert "VIETATO: railway connect MongoDB --tunnel-only -P 27017" in runbook


def test_mode_b_non_pit_declared(runbook: str):
    assert "non-PIT" in runbook or "non_PIT" in runbook
    assert "standalone" in runbook
    assert "no `--oplog`" in runbook or "no --oplog" in runbook or "`--oplog`" in runbook


def test_dump_not_without_auth_b(runbook: str):
    assert "solo Auth B" in runbook or "Solo Auth B" in runbook or "**solo Auth B**" in runbook
    assert "Prerequisiti: Auth B firmata" in runbook
    assert "Auth A **PASS**" in runbook or "Auth A PASS" in runbook
    assert "vietato** passare la password su argv" in runbook or "vietato" in runbook.lower()


def test_no_dangerous_destructive_commands(runbook: str):
    # Comandi distruttivi non devono apparire come istruzioni operative.
    # "railway up" / redeploy possono comparire solo in elenchi VIETATO.
    hard_forbidden = [
        "Format-Volume",
        "diskpart",
        "Remove-Item D:\\",
        "rm -rf /",
        "mongorestore --drop",
    ]
    for frag in hard_forbidden:
        assert frag not in runbook, f"dangerous fragment present: {frag}"

    for frag in ("railway up", "railway redeploy"):
        if frag not in runbook:
            continue
        for line in runbook.splitlines():
            if frag in line:
                low = line.lower()
                assert any(
                    m in low
                    for m in ("vietato", "diviet", "non", "stop", "`up`", "mutate")
                ), f"unforbidden operational use of {frag!r}: {line}"


def test_never_delete_only_l1_pass_copy(runbook: str):
    assert "unica copia" in runbook.lower() or "unica copia L1" in runbook
    assert "non cancellare" in runbook.lower() or "**non** cancellare" in runbook


def test_auth_req_aligned_to_v1_4(auth_req: str):
    assert "v1.4 FINAL" in auth_req
    assert "Auth A **PASS**" in auth_req or "Auth A PASS" in auth_req
    assert "Auth C" in auth_req
    assert "v1.3.1" not in auth_req.split("Versione:")[0]  # header must not pin 1.3.1 as SoT
    assert "**v1.4 FINAL**" in auth_req
    assert "MongoDB-mkOx" in auth_req


def test_registry_has_a2v4(registry: str):
    assert "EXT-001-A2V4" in registry
    assert "EXT-001-A2-AUTH-A" in registry
    assert "EXT-001-A2-AUTH-B-REQ" in registry
    assert "NON concessa" in registry or "NON concesse" in registry


def test_auth_b_request_ready_no_dump_authorization():
    text = AUTH_B_REQ.read_text(encoding="utf-8")
    assert "Auth B **NON concessa**" in text or "NON concessa" in text
    assert "Auth A **PASS**" in text or "Auth A PASS" in text
    assert "non-PIT" in text or "non_PIT" in text or "point-in-time" in text
    assert "mongodump" in text
    assert "VIETATO" in text
    assert "Auth C" in text
    assert "password su argv" in text.lower() or "password su argv" in text
    assert "AUTORIZZAZIONE ESPLICITA AUTH B" in text
    assert "Cursor non avvia il dump" in text or "non avvia il dump" in text.lower()
    # Must not claim dump already authorized
    assert "**AUTORIZZATA**" not in text.split("## 10")[0]
    # §9 verification path must be unambiguous
    assert "127.0.0.1:27018" in text
    assert "nessuna connessione al database" in text
    assert "STOP" in text and "nuova autorizzazione" in text
    assert "nessuna scrittura sul database commerciale" in text
    assert "dryRun via tunnel o Mongo commerciale" in text or "dryRun via tunnel" in text


def test_completion_report_verdict():
    text = COMPLETION.read_text(encoding="utf-8")
    assert "PRONTA PER AUTH A" in text
    assert "v1.4 FINAL" in text
    assert "Nessuna operazione esterna" in text or "nessun" in text.lower()


def test_bitlocker_points_to_veracrypt_v1_4():
    text = BITLOCKER.read_text(encoding="utf-8")
    assert "VERACRYPT-RUNBOOK.md` v1.4 FINAL" in text or "v1.4 FINAL" in text


def test_dr_complete_mentions_a2_veracrypt():
    text = DR_COMPLETE.read_text(encoding="utf-8")
    assert "VeraCrypt" in text
    assert "Auth A" in text and "PASS" in text
    assert "Auth B" in text


def test_size_thresholds_are_estimates(runbook: str):
    assert "STIMA" in runbook
    assert "100 MB" in runbook
    assert "15 MB" in runbook or "~15 MB" in runbook


def test_veracrypt_hash_calculated_vs_matched(runbook: str):
    assert "hash_matched_official" in runbook
    assert "hash_calculated" in runbook or "CALCOLATO" in runbook
    assert "veracrypt.io" in runbook
