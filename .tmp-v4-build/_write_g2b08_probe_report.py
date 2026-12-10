#!/usr/bin/env python3
"""Write G2B-08 single-probe report from captured artifacts. No re-exec."""
from __future__ import annotations

import hashlib
from pathlib import Path

S = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
OUT = S / "REPORT-G2B-V5-1-3-SINGLE-PROBE-EXECUTION.md"
MARKER = "G2B_STDIN_PROBE_OK"


def sha(p: Path | str) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main() -> int:
    ts = (S / "_probe_v5_1_3_timestamp.txt").read_text().strip()
    rc = int((S / "_probe_v5_1_3_exitcode.txt").read_text().strip())
    stdout = (S / "_probe_v5_1_3_stdout.txt").read_text(encoding="utf-8", errors="replace")
    stderr = (S / "_probe_v5_1_3_stderr.txt").read_text(encoding="utf-8", errors="replace")
    meta = Path("/tmp/g2b-mongo-v5-1-3/probe_debug_meta.txt").read_text(encoding="utf-8")
    scrub_out = Path("/tmp/g2b-mongo-v5-1-3/load_stdout.scrub").read_text(encoding="utf-8")
    scrub_err = Path("/tmp/g2b-mongo-v5-1-3/load_stderr.scrub").read_text(encoding="utf-8")
    staged_scrub = sha("/tmp/g2b-mongo-v5-1-3/scrub_staged.py")
    installed_scrub = sha("/tmp/g2b_mongo_ro_scrub_v5_1_3.py")

    marker_scrub = MARKER in scrub_out
    has_pass = "PROBE_DEBUG_PASS" in stdout
    has_load_ok = "PROBE_LOAD_OK" in stdout
    has_file_ok = "PROBE_FILE_OK" in stdout
    tele_raw = "load_marker_raw_stdout=yes" in meta
    tele_out = "load_marker_stdout=yes" in meta
    root = next((L.split("=", 1)[1] for L in meta.splitlines() if L.startswith("load_root_cause_class=")), "?")
    verdict_meta = next((L.split("=", 1)[1] for L in meta.splitlines() if L.startswith("load_verdict=")), "?")

    # Decisive gate
    verdict = "PASS" if (rc == 0 and marker_scrub and has_pass) else "FAIL"
    cause = (
        "N/A"
        if verdict == "PASS"
        else (
            "FAIL_LOAD_MARKER / class B: marker in raw stdout (28B) but absent after scrub "
            "(48B = 3×[REDACTED_LINE]). File-branch OK. Scrub staged == V5.1.3 install hash; "
            "therefore actual mongosh load framing is NOT the simple ASCII quote-wrap handled "
            "by V5.1.3 unwrap (residual: prefix/ANSI/embedding/other non-quote frame)."
        )
    )

    fail_sha = sha(S / "REPORT-G2B-V5-1-2-SINGLE-PROBE-EXECUTION.md")
    hist_ok = fail_sha == "b342a83dc233a81f8cc7a1ed13d5bedee0f76b3dff7c38382e860ba900feab2e"

    body = f"""# REPORT — G2-B V5.1.3 Single Probe Execution

Data: 2026-12-04  
Autorizzazione: **STEP G2B-08 — una sola esecuzione**  
Retry: **nessuno**

---

## 1. Verdetto complessivo

### {verdict}

| Criterio | Esito |
|----------|-------|
| Exit code == 0 | **FAIL** (rc={rc}) |
| Marker `{MARKER}` in `load_stdout.scrub` | **FAIL** ({marker_scrub}) |
| Emit `PROBE_DEBUG_PASS` | **FAIL** ({has_pass}) |
| Emit `PROBE_LOAD_OK` | **FAIL** ({has_load_ok}) |
| Gate (rc0 ∧ marker scrubbed ∧ pass emit) | **FAIL** |

**Nota:** marker solo nel raw / solo stderr / solo `load_rc=0` **non** costituiscono PASS.

**Causa FAIL:** {cause}

---

## 2. Precheck (prima dell'esecuzione)

Tutti **PASS** (hash/mode/regular/no-symlink dei 4 artefatti; OUT_DIR V5.1.3 assente; V5.1.2 e FAIL report invariati; `bash -n` 0; path coherence).

| Artefatto installato | SHA-256 | Mode |
|----------------------|---------|------|
| scrub | `6c17ff21d54ff65cbfc98287ba4c7f73189f4dfa4cf1892e8d0a5ccea3ce5249` | 0600 |
| meta_io | `09b3f7ca4135feb3e032c9a49cb45e36bdaf1af7f3b6ad425c63c9a2e7c44182` | 0600 |
| telemetry | `8c1c94a90e1b17a1884e3819125fa90ed7792599aff986811d83032344bad6f6` | 0600 |
| probe_debug | `1cef3bcc170d36e4f4f4440a2aacaadef4b766b9bc53ad80fd569bdaa6663f0a` | 0700 |

FAIL report V5.1.2: `{fail_sha}` — **invariato**.

---

## 3. Esecuzione unica

| Campo | Valore |
|-------|--------|
| Comando | `bash /tmp/probe_debug_v5_1_3.sh` |
| Timestamp UTC | {ts} |
| Exit code | **{rc}** |
| Retry | **0** |

### stdout

```text
{stdout}
```

### stderr

```text
{stderr if stderr.strip() else "(vuoto)"}
```

---

## 4. Marker / scrub / meta (evidenze consentite)

| Evidenza | Valore |
|----------|--------|
| `PROBE_FILE_OK` | {has_file_ok} |
| `PROBE_LOAD_OK` | {has_load_ok} |
| `PROBE_DEBUG_PASS` | {has_pass} |
| `load_rc` | 0 (meta) |
| `load_raw_stdout_bytes` | 28 |
| `load_stdout_scrubbed_bytes` | 48 |
| `load_marker_raw_stdout` | {tele_raw} |
| `load_marker_stdout` | {tele_out} |
| `load_root_cause_class` | {root} |
| `load_verdict` | {verdict_meta} |
| Marker in scrub file | {marker_scrub} |
| scrub_staged.py SHA | `{staged_scrub}` |
| scrub installato SHA | `{installed_scrub}` |
| Match scrub staged↔install | {"YES" if staged_scrub == installed_scrub else "NO"} |

### Meta allowlist

```text
{meta}
```

### load_stdout.scrub

```text
{scrub_out}
```

### load_stderr.scrub

```text
{scrub_err if scrub_err.strip() else "(vuoto)"}
```

Nessun raw mongosh pubblicato.

---

## 5. Classificazione causa

1. Ramo `--file`: **OK** (`PROBE_FILE_OK`) — marker nudo sopravvive allo scrub V5.1.3.
2. Ramo `load()`: `load_rc=0`, marker **presente nel grezzo**, **assente dopo scrub** → class **B** → `FAIL_LOAD_MARKER`.
3. Scrub usato = V5.1.3 validato (hash match) → la correzione quote-unwrap **è attiva** ma **non sufficiente** per il framing reale di questa run.
4. Firma identica al FAIL V5.1.2 (28→48, 3×`[REDACTED_LINE]`, class B) ⇒ framing mongosh load **non** ridotto alla sola coppia ASCII di virgolette (o non solo a quella).

Ipotesi residue (non determinate byte-for-byte; raw non persistito): prefisso REPL, ANSI, embedding, virgolette non-ASCII, o altra struttura a 3 linee.

---

## 6. Matrice controllo / evidenza / verdetto

| Controllo | Evidenza | Verdetto |
|-----------|----------|----------|
| Precheck | §2 | **PASS** |
| Una sola esecuzione | exit log; nessun retry | **PASS** |
| Exit code 0 | rc={rc} | **FAIL** |
| Marker scrubbed stdout | §4 | **FAIL** |
| Gate complessivo | §1 | **FAIL** |
| Conservazione V5.1.2 / FAIL | hist_ok={hist_ok} | **{"PASS" if hist_ok else "FAIL"}** |
| Nessuna reinstall/modifica | — | **PASS** |

---

## 7. Conservazione storici

| Artefatto | Stato |
|-----------|-------|
| Report FAIL V5.1.2 | invariato |
| Helper / OUT_DIR V5.1.2 | non modificati da G2B-08 |
| Artefatti installati V5.1.3 | non reinstallati; non modificati |
| OUT_DIR V5.1.3 | creato dal probe (evidenza FAIL conservata) |

---

## 8. Attività non eseguite

- nessun retry
- nessuna reinstall/modifica artefatti
- nessun mongosh fuori dal probe
- nessun accesso Railway/Production
- nessun commit/push

---

## 9. Conclusione

Verdetto: **{verdict}**

La correzione V5.1.3 (quote-unwrap) **non** ha prodotto PASS runtime sul ramo `load()`. Gate correttamente fallito.

STOP — nessuna ulteriore attività senza nuova autorizzazione Founder.
"""
    OUT.write_bytes(body.replace("\r\n", "\n").encode("utf-8"))
    print("WROTE", OUT)
    print("SHA", sha(OUT))
    print("VERDICT", verdict)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
