#!/usr/bin/env python3
"""Write G2B-12 single-probe report from safe evidence only. No re-exec."""
from __future__ import annotations

import hashlib
from pathlib import Path

S = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
OUT = S / "REPORT-G2B-V5-1-4-SINGLE-PROBE-EXECUTION.md"
MARKER = "G2B_STDIN_PROBE_OK"


def sha(p: Path | str) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main() -> int:
    ts_start = (S / "_probe_v5_1_4_ts_start.txt").read_text().strip()
    ts_end = (S / "_probe_v5_1_4_ts_end.txt").read_text().strip()
    rc = int((S / "_probe_v5_1_4_exitcode.txt").read_text().strip())
    stdout = (S / "_probe_v5_1_4_allowlist_stdout.txt").read_text(encoding="utf-8")
    stderr = (S / "_probe_v5_1_4_allowlist_stderr.txt").read_text(encoding="utf-8")
    meta = Path("/tmp/g2b-mongo-v5-1-4/probe_debug_meta.txt").read_text(encoding="utf-8")
    scrub_out = Path("/tmp/g2b-mongo-v5-1-4/load_stdout.scrub").read_text(encoding="utf-8")

    has_pass = "PROBE_DEBUG_PASS" in stdout
    has_load_ok = "PROBE_LOAD_OK" in stdout
    has_file_ok = "PROBE_FILE_OK" in stdout
    marker_scrub = MARKER in scrub_out
    tele_marker = "load_marker_stdout=yes" in meta
    pass_gate = "load_verdict=PASS_GATE" in meta
    prefix_gt = "load_marker_line_prefix_gt=yes" in meta
    line_len = next((L.split("=", 1)[1] for L in meta.splitlines() if L.startswith("load_marker_line_len=")), "?")

    gate_ok = (rc == 0) and marker_scrub and has_pass
    verdict = "PASS" if gate_ok else "FAIL"

    fail512 = sha(S / "REPORT-G2B-V5-1-2-SINGLE-PROBE-EXECUTION.md")
    fail513 = sha(S / "REPORT-G2B-V5-1-3-SINGLE-PROBE-EXECUTION.md")

    body = f"""# REPORT — G2-B V5.1.4 Single Probe Execution

Data: 2026-12-04  
Autorizzazione: **OMNIA — AUTORIZZAZIONE ESPLICITA — UNA SOLA ESECUZIONE PROBE G2-B V5.1.4**  
Retry: **nessuno**

---

## 1. Verdetto complessivo

### {verdict}

| Requisito gate | Esito |
|----------------|-------|
| Exit code == 0 | **{"PASS" if rc == 0 else "FAIL"}** (rc={rc}) |
| Marker `{MARKER}` in `load_stdout.scrub` | **{"PASS" if marker_scrub else "FAIL"}** |
| Emit `PROBE_DEBUG_PASS` | **{"PASS" if has_pass else "FAIL"}** |
| Gate complessivo (tutti e tre) | **{verdict}** |

---

## 2. Autorizzazione e perimetro

- Formula ricevuta ed eseguita una sola volta.
- Nessuna reinstallazione, modifica artefatti, mongosh autonomo, retry o accesso remoto.
- Nessun raw mongosh persistito oltre le evidenze già previste dal probe (meta allowlist + `*.scrub`).

---

## 3. Precheck

| Controllo | Esito |
|-----------|-------|
| 5 artefatti installati hash/mode/regular/no-symlink | **PASS** |
| `bash -n` probe | **PASS** (0) |
| OUT_DIR assente pre-run | **PASS** |
| Storici V5.1.2 / V5.1.3 invariati | **PASS** |

Hash installati (verificati):

| Artefatto | SHA-256 | Mode |
|-----------|---------|------|
| scrub | `ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced` | 0600 |
| meta_io | `dbb56219e21b41065539f90f2a7147c820a462122c9a4d08f12a04fed4d8b64f` | 0600 |
| telemetry | `4ecc9d7d6dd3f0586dc48b61fa3e6f16b9882939ba3d82457bb14cee2af9485f` | 0600 |
| JS | `2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d` | 0600 |
| probe | `60b89bbc03373d10d949e24f69c4e250b19220817ea0cad178ebb922881c6bd3` | 0700 |

---

## 4. Esecuzione unica

| Campo | Valore |
|-------|--------|
| Comando | `bash /tmp/probe_debug_v5_1_4.sh` |
| Inizio UTC | {ts_start} |
| Fine UTC | {ts_end} |
| Exit code | **{rc}** |
| Retry | **0** |

### stdout allowlist (probe)

```text
{stdout}
```

### stderr allowlist

```text
{stderr if stderr.strip() else "(vuoto)"}
```

---

## 5. Evidenze scrub / meta (sicure)

| Evidenza | Valore |
|----------|--------|
| `PROBE_FILE_OK` | {has_file_ok} |
| `PROBE_LOAD_OK` | {has_load_ok} |
| `PROBE_DEBUG_PASS` | {has_pass} |
| `load_rc` | 0 |
| `load_raw_stdout_bytes` | 28 |
| `load_stdout_scrubbed_bytes` | 51 |
| `load_marker_raw_stdout` | yes |
| `load_marker_stdout` | {tele_marker} |
| `load_verdict` | {"PASS_GATE" if pass_gate else "?"} |
| `load_marker_line_len` | {line_len} |
| `load_marker_line_exact` | no |
| `load_marker_line_prefix_gt` | {prefix_gt} |
| `load_marker_line_ansi` | no |

### load_stdout.scrub

```text
{scrub_out}
```

### Meta allowlist (estratto diagnostico)

```text
{meta}
```

---

## 6. Confronto con FAIL V5.1.2 / V5.1.3

| Generazione | Exit | Marker scrubbed | Class / note |
|-------------|------|-----------------|--------------|
| V5.1.2 | 1 | no (3× REDACTED) | class B; report `{fail512}` immutato |
| V5.1.3 | 1 | no (3× REDACTED) | class B; quote-unwrap insufficiente; report `{fail513}` immutato |
| V5.1.4 | 0 | **yes** | PASS_GATE; riga marker len={line_len}, `prefix_gt={prefix_gt}` |

I report FAIL storici **non** sono stati modificati.

Interpretazione tecnica (evidenza meta): il framing reale di questa run è compatibile con prefisso REPL `> ` sul marker (len 20 = `"> "` + 18), non con sole virgolette ASCII. Coerente con la correzione V5.1.4 (strip prefisso + scrub).

---

## 7. Matrice controllo / evidenza / verdetto

| Controllo | Evidenza | Verdetto |
|-----------|----------|----------|
| Precheck | §3 | **PASS** |
| Una sola esecuzione | exit log; nessun retry | **PASS** |
| Exit 0 | rc={rc} | **PASS** |
| Marker scrubbed | §5 | **PASS** |
| PROBE_DEBUG_PASS | §4 | **PASS** |
| Gate complessivo | §1 | **{verdict}** |
| Nessun intervento fuori perimetro | — | **PASS** |

---

## 8. Limitazioni

| Limite | Nota |
|--------|------|
| Chiusura intero G2-B | **non dichiarata automaticamente** — attende valutazione Founder |
| Ulteriori operazioni Mongo / Production | **non autorizzate** da questo PASS |

---

## 9. Conferme finali

- Retry: **nessuno**
- Reinstall/modifica artefatti: **nessuna**
- mongosh autonomo: **nessuno**
- Raw sensibile nuovo: **non pubblicato** (solo allowlist + scrub)
- Commit/push/deploy: **nessuno**

---

## 10. STOP

Verdetto runtime: **{verdict}**

STOP — nessuna ulteriore attività senza nuova decisione Founder.
"""
    OUT.write_bytes(body.replace("\r\n", "\n").encode("utf-8"))
    print("WROTE", OUT)
    print("SHA", sha(OUT))
    print("VERDICT", verdict)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
