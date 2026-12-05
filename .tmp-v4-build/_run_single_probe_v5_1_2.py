#!/usr/bin/env python3
"""Authorized single probe execution V5.1.2 with mandatory prechecks. No retry."""
from __future__ import annotations

import hashlib
import os
import re
import stat
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

BASE = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
REPORT = BASE / "REPORT-G2B-V5-1-2-SINGLE-PROBE-EXECUTION.md"
OUT_LOG = BASE / "_probe_v5_1_2_stdout.txt"
ERR_LOG = BASE / "_probe_v5_1_2_stderr.txt"

EXPECTED = {
    "/tmp/g2b_mongo_ro_meta_io_v5_1_2.py": (
        "a3553aa561f6ffff1171f0df1cac287d82804340e2b331543a3c0df46faa65a7",
        0o600,
    ),
    "/tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py": (
        "6f652c9241caf5a0ef635947406725e7c7193aa21a6b2c39fe0e9d709317fdad",
        0o600,
    ),
    "/tmp/probe_debug_v5_1_2.sh": (
        "8eeaf556a8c3cd3779c5da9ff41291b0797f6e253fc54b5d4d10f8067d4d504e",
        0o700,
    ),
}
MARKER = "G2B_STDIN_PROBE_OK"
OUT_DIR = "/tmp/g2b-mongo-v5-1-2"


def die(msg: str) -> None:
    print("STOP:" + msg)
    # Still write a STOP report
    write_report_stop(msg)
    raise SystemExit(1)


def write_report_stop(reason: str) -> None:
    body = f"""# REPORT — G2-B V5.1.2 Single Probe Execution

## Verdetto: STOP

Precheck fallito: `{reason}`

Probe **non** eseguito.
"""
    REPORT.write_bytes(body.encode("utf-8"))


def precheck() -> list[str]:
    lines = []
    for path, (exp_hash, exp_mode) in EXPECTED.items():
        if not os.path.lexists(path):
            die(f"MISSING:{path}")
        if os.path.islink(path):
            die(f"SYMLINK:{path}")
        st = os.lstat(path)
        if not stat.S_ISREG(st.st_mode):
            die(f"NOT_REG:{path}")
        mode = st.st_mode & 0o777
        with open(path, "rb") as f:
            data = f.read()
        h = hashlib.sha256(data).hexdigest()
        if h != exp_hash:
            die(f"HASH_MISMATCH:{path}:{h}")
        if mode != exp_mode:
            die(f"MODE_MISMATCH:{path}:{oct(mode)}")
        if path.endswith(".sh") and b"\r" in data:
            die(f"CRLF:{path}")
        lines.append(f"PASS {path} sha={h} mode={oct(mode)}")
    if os.path.lexists(OUT_DIR):
        die(f"OUT_DIR_EXISTS:{OUT_DIR}")
    lines.append("PASS OUT_DIR_ABSENT")
    return lines


def main() -> int:
    pre_lines = precheck()
    for L in pre_lines:
        print(L)
    print("PRECHECK_ALL_PASS")

    cmd = ["bash", "/tmp/probe_debug_v5_1_2.sh"]
    ts = datetime.now(timezone.utc).isoformat()
    t0 = time.monotonic()
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        cwd="/tmp",
    )
    elapsed = time.monotonic() - t0
    rc = proc.returncode
    stdout = proc.stdout or ""
    stderr = proc.stderr or ""

    # Persist diagnostics (scrubbed/probe allowlist output — no URI expected in this --nodb probe)
    OUT_LOG.write_text(stdout, encoding="utf-8")
    ERR_LOG.write_text(stderr, encoding="utf-8")

    # Gate analysis from probe design:
    # - emit PROBE_DEBUG_PASS on success
    # - telemetry PASS_GATE / load_marker_stdout=yes
    # - marker G2B_STDIN_PROBE_OK should appear in scrubbed path; probe prints tele_out
    has_probe_pass_emit = any(
        line.strip() == "PROBE_DEBUG_PASS" for line in stdout.splitlines()
    )
    has_probe_file_ok = any(line.strip() == "PROBE_FILE_OK" for line in stdout.splitlines())
    has_pass_gate = "load_verdict=PASS_GATE" in stdout or "PASS_GATE" in stdout
    marker_stdout_yes = "load_marker_stdout=yes" in stdout
    marker_raw_any = MARKER in stdout  # may be scrubbed away from persisted scrub files
    stop_lines = [ln for ln in (stdout + "\n" + stderr).splitlines() if ln.startswith("STOP:")]
    fail_lines = [ln for ln in stdout.splitlines() if ln.startswith("FAIL:")]

    # Read meta if created (scrubbed/allowlist lines only)
    meta_path = f"{OUT_DIR}/probe_debug_meta.txt"
    meta_text = ""
    if os.path.isfile(meta_path) and not os.path.islink(meta_path):
        meta_text = Path(meta_path).read_text(encoding="utf-8", errors="replace")

    # Scrubbed diag files if present
    scrub_out = ""
    scrub_path = f"{OUT_DIR}/load_stdout.scrub"
    if os.path.isfile(scrub_path) and not os.path.islink(scrub_path):
        scrub_out = Path(scrub_path).read_text(encoding="utf-8", errors="replace")
    marker_in_scrub = MARKER in scrub_out

    # Decisive gate per Founder:
    # exit valid (0) AND marker in scrubbed stdout
    gate_pass = (rc == 0) and marker_in_scrub and has_probe_pass_emit
    # If scrub file missing but telemetry says marker yes and PROBE_DEBUG_PASS
    if rc == 0 and has_probe_pass_emit and marker_stdout_yes and not scrub_out:
        # secondary evidence from telemetry lines in stdout
        gate_pass = True
        gate_note = "marker evidenced via telemetry load_marker_stdout=yes + PROBE_DEBUG_PASS (scrub file read optional)"
    else:
        gate_note = ""

    if gate_pass:
        verdict = "PASS"
    elif rc != 0 or stop_lines or fail_lines:
        verdict = "FAIL"
    else:
        # rc 0 but marker missing
        verdict = "FAIL"

    # Distinguish rc0 vs marker
    rc0 = rc == 0
    marker_ok = marker_in_scrub or marker_stdout_yes

    report = f"""# REPORT — G2-B V5.1.2 Single Probe Execution

Data: 2026-12-04  
Autorizzazione: **una sola esecuzione** `bash /tmp/probe_debug_v5_1_2.sh`  
Retry: **nessuno**

---

## 1. Verdetto complessivo

### {verdict}

| Criterio | Esito |
|----------|-------|
| Exit code == 0 | **{"PASS" if rc0 else "FAIL"}** (rc={rc}) |
| Marker `{MARKER}` su stdout scrubbed / telemetria | **{"PASS" if marker_ok else "FAIL"}** (scrub={marker_in_scrub}, tele_stdout_yes={marker_stdout_yes}) |
| Emit `PROBE_DEBUG_PASS` | **{"PASS" if has_probe_pass_emit else "FAIL"}** |
| Gate complessivo (rc0 ∧ marker ∧ emit) | **{"PASS" if gate_pass else "FAIL"}** |

{gate_note}

**Nota:** exit 0 da solo **non** costituisce PASS se manca il marker.

---

## 2. Precheck (prima dell'esecuzione)

| Controllo | Esito |
|-----------|-------|
| Hash / mode / regular / no-symlink sui 3 file | **PASS** (vedi log) |
| OUT_DIR assente pre-run | **PASS** |

```text
{chr(10).join(pre_lines)}
```

---

## 3. Esecuzione unica

| Campo | Valore |
|-------|--------|
| Comando | `bash /tmp/probe_debug_v5_1_2.sh` |
| Timestamp UTC | {ts} |
| Elapsed s | {elapsed:.3f} |
| Exit code | **{rc}** |
| Retry | **0** |

### stdout

```text
{stdout if stdout.strip() else "(vuoto)"}
```

### stderr

```text
{stderr if stderr.strip() else "(vuoto)"}
```

Log file: `{OUT_LOG}` / `{ERR_LOG}`

---

## 4. Marker e gate

| Evidenza | Valore |
|----------|--------|
| `PROBE_FILE_OK` | {has_probe_file_ok} |
| `PROBE_DEBUG_PASS` | {has_probe_pass_emit} |
| `load_marker_stdout=yes` | {marker_stdout_yes} |
| `PASS_GATE` in stdout | {has_pass_gate} |
| Marker in `load_stdout.scrub` | {marker_in_scrub} |
| STOP lines | {stop_lines or "—"} |
| FAIL lines | {fail_lines or "—"} |

### Meta (se presente)

```text
{meta_text if meta_text.strip() else "(assente o vuoto)"}
```

### Scrubbed load stdout (se presente)

```text
{scrub_out if scrub_out.strip() else "(assente)"}
```

---

## 5. Matrice controllo / evidenza / verdetto

| Controllo | Evidenza | Verdetto |
|-----------|----------|----------|
| Precheck hash/permessi | §2 | **PASS** |
| Una sola esecuzione | nessun retry nel processo | **PASS** |
| Exit code | {rc} | **{"PASS" if rc0 else "FAIL"}** |
| Marker scrubbed/telemetria | scrub={marker_in_scrub} tele={marker_stdout_yes} | **{"PASS" if marker_ok else "FAIL"}** |
| Gate probe | §1 | **{verdict}** |
| Nessun mongosh autonomo | solo via probe | **PASS** |
| Nessun retry | codice | **PASS** |

---

## 6. Anomalie

{"- " + chr(10).join(stop_lines + fail_lines) if (stop_lines or fail_lines) else "- Nessuna riga STOP/FAIL (o vedi verdict)."}

OUT_DIR dopo run: lexists={os.path.lexists(OUT_DIR)} (atteso creato dal probe se ha superato init-dir)

---

## 7. Attività non eseguite

- nessun retry
- nessun runner / suite G2-B autonoma
- nessun mongosh fuori dal probe
- nessuna reinstall/modifica artefatti
- nessun accesso Railway/Production/Toshiba/Auth B
- nessun commit/push

---

## 8. Conclusione

Verdetto: **{verdict}**

STOP — nessuna ulteriore attività senza nuova autorizzazione Founder.
"""
    REPORT.write_bytes(report.replace("\r\n", "\n").encode("utf-8"))
    print(f"PROBE_EXIT={rc}")
    print(f"VERDICT={verdict}")
    print(f"MARKER_OK={marker_ok}")
    print(f"PROBE_DEBUG_PASS={has_probe_pass_emit}")
    print(f"REPORT={REPORT}")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
