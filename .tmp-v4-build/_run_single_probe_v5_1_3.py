#!/usr/bin/env python3
"""G2B-08: precheck + ONE execution of /tmp/probe_debug_v5_1_3.sh. No retry."""
from __future__ import annotations

import hashlib
import os
import stat
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

S = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
REPORT = S / "REPORT-G2B-V5-1-3-SINGLE-PROBE-EXECUTION.md"
STDOUT_LOG = S / "_probe_v5_1_3_stdout.txt"
STDERR_LOG = S / "_probe_v5_1_3_stderr.txt"
MARKER = "G2B_STDIN_PROBE_OK"
PROBE = "/tmp/probe_debug_v5_1_3.sh"
OUT_DIR = "/tmp/g2b-mongo-v5-1-3"
OUT_DIR_512 = "/tmp/g2b-mongo-v5-1-2"

INSTALLED = [
    ("/tmp/g2b_mongo_ro_scrub_v5_1_3.py", "6c17ff21d54ff65cbfc98287ba4c7f73189f4dfa4cf1892e8d0a5ccea3ce5249", 0o600),
    ("/tmp/g2b_mongo_ro_meta_io_v5_1_3.py", "09b3f7ca4135feb3e032c9a49cb45e36bdaf1af7f3b6ad425c63c9a2e7c44182", 0o600),
    ("/tmp/g2b_mongo_ro_load_telemetry_v5_1_3.py", "8c1c94a90e1b17a1884e3819125fa90ed7792599aff986811d83032344bad6f6", 0o600),
    ("/tmp/probe_debug_v5_1_3.sh", "1cef3bcc170d36e4f4f4440a2aacaadef4b766b9bc53ad80fd569bdaa6663f0a", 0o700),
]

V512 = [
    ("/tmp/g2b_mongo_ro_meta_io_v5_1_2.py", "a3553aa561f6ffff1171f0df1cac287d82804340e2b331543a3c0df46faa65a7"),
    ("/tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py", "6f652c9241caf5a0ef635947406725e7c7193aa21a6b2c39fe0e9d709317fdad"),
    ("/tmp/probe_debug_v5_1_2.sh", "8eeaf556a8c3cd3779c5da9ff41291b0797f6e253fc54b5d4d10f8067d4d504e"),
    (str(S / "g2b_mongo_ro_meta_io_v5_1_2.py"), "a3553aa561f6ffff1171f0df1cac287d82804340e2b331543a3c0df46faa65a7"),
    (str(S / "g2b_mongo_ro_load_telemetry_v5_1_2.py"), "6f652c9241caf5a0ef635947406725e7c7193aa21a6b2c39fe0e9d709317fdad"),
    (str(S / "probe_debug_v5_1_2.sh"), "8eeaf556a8c3cd3779c5da9ff41291b0797f6e253fc54b5d4d10f8067d4d504e"),
    (str(S / "test_probe_load_telemetry_v5_1_2.py"), "8f953392d207eeb46da287128fa8928b69c7de7eec98f8ced44260276eb35206"),
]
FAIL_REPORT = S / "REPORT-G2B-V5-1-2-SINGLE-PROBE-EXECUTION.md"
FAIL_SHA = "b342a83dc233a81f8cc7a1ed13d5bedee0f76b3dff7c38382e860ba900feab2e"
INSTALL_REPORT = S / "REPORT-G2B-V5-1-3-INSTALLATION-AND-POSTCHECK.md"


def sha(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def precheck() -> tuple[bool, list[str]]:
    lines: list[str] = []
    ok = True
    if not INSTALL_REPORT.is_file():
        lines.append("FAIL missing INSTALL report")
        return False, lines
    lines.append(f"PASS read install report sha={sha(INSTALL_REPORT)}")

    for path, exp, mode in INSTALLED:
        if not os.path.lexists(path):
            lines.append(f"FAIL missing {path}")
            ok = False
            continue
        st = os.lstat(path)
        if stat.S_ISLNK(st.st_mode):
            lines.append(f"FAIL symlink {path}")
            ok = False
            continue
        if not stat.S_ISREG(st.st_mode):
            lines.append(f"FAIL not-regular {path}")
            ok = False
            continue
        got_mode = st.st_mode & 0o777
        h = sha(path)
        cr = Path(path).read_bytes().count(13)
        if h != exp:
            lines.append(f"FAIL hash {path} got={h}")
            ok = False
        elif got_mode != mode:
            lines.append(f"FAIL mode {path} got={oct(got_mode)}")
            ok = False
        elif cr:
            lines.append(f"FAIL crlf {path}")
            ok = False
        else:
            lines.append(f"PASS {path} sha={h} mode={oct(got_mode)}")

    if os.path.lexists(OUT_DIR):
        lines.append(f"FAIL OUT_DIR exists {OUT_DIR}")
        ok = False
    else:
        lines.append(f"PASS OUT_DIR_ABSENT {OUT_DIR}")

    if not os.path.lexists(OUT_DIR_512):
        lines.append(f"FAIL historical OUT missing {OUT_DIR_512}")
        ok = False
    else:
        lines.append(f"PASS historical OUT present {OUT_DIR_512}")

    for path, exp in V512:
        if not os.path.lexists(path):
            lines.append(f"FAIL missing V512 {path}")
            ok = False
            continue
        h = sha(path)
        if h != exp:
            lines.append(f"FAIL V512 hash {path} got={h}")
            ok = False
        else:
            lines.append(f"PASS V512 {path}")

    if not FAIL_REPORT.is_file() or sha(FAIL_REPORT) != FAIL_SHA:
        lines.append("FAIL FAIL-report mutated")
        ok = False
    else:
        lines.append(f"PASS FAIL-report {FAIL_SHA}")

    # Path coherence: probe must point to V5.1.3 scrub/OUT
    probe_text = Path(PROBE).read_text(encoding="utf-8")
    if "OUT_DIR=/tmp/g2b-mongo-v5-1-3" not in probe_text:
        lines.append("FAIL probe OUT_DIR lock")
        ok = False
    elif "SCRUB_PY_SRC=/tmp/g2b_mongo_ro_scrub_v5_1_3.py" not in probe_text:
        lines.append("FAIL probe scrub src")
        ok = False
    else:
        lines.append("PASS probe path coherence")

    bn = subprocess.run(["bash", "-n", PROBE], capture_output=True)
    if bn.returncode != 0:
        lines.append(f"FAIL bash -n rc={bn.returncode}")
        ok = False
    else:
        lines.append("PASS bash -n")

    return ok, lines


def read_allowlisted_meta() -> str:
    meta = Path(OUT_DIR) / "probe_debug_meta.txt"
    if not meta.is_file() or meta.is_symlink():
        return "(meta assente)"
    # meta is allowlisted telemetry lines only
    return meta.read_text(encoding="utf-8", errors="replace")


def read_scrub(name: str) -> str:
    p = Path(OUT_DIR) / name
    if not p.is_file() or p.is_symlink():
        return "(assente)"
    return p.read_text(encoding="utf-8", errors="replace")


def main() -> int:
    ok, pre_lines = precheck()
    for L in pre_lines:
        print(L)
    if not ok:
        print("PRECHECK_FAIL_STOP")
        # still write a STOP report
        body = (
            "# REPORT — G2-B V5.1.3 Single Probe Execution\n\n"
            "## Verdetto: STOP (precheck FAIL)\n\n"
            "Nessuna esecuzione del probe.\n\n"
            "### Precheck\n\n```text\n" + "\n".join(pre_lines) + "\n```\n"
        )
        REPORT.write_bytes(body.encode("utf-8"))
        return 1

    print("PRECHECK_ALL_PASS")
    ts = datetime.now(timezone.utc).isoformat()
    cmd = ["bash", PROBE]
    print("EXEC", " ".join(cmd), "at", ts)
    cp = subprocess.run(cmd, capture_output=True, text=True)
    # ONE execution only — never retry
    STDOUT_LOG.write_bytes(cp.stdout.encode("utf-8", errors="replace"))
    STDERR_LOG.write_bytes(cp.stderr.encode("utf-8", errors="replace"))

    stdout = cp.stdout
    stderr = cp.stderr
    rc = cp.returncode

    marker_stdout_rawish = MARKER in stdout  # probe allowlist stream may include tele lines
    has_file_ok = "PROBE_FILE_OK" in stdout
    has_load_ok = "PROBE_LOAD_OK" in stdout
    has_pass = "PROBE_DEBUG_PASS" in stdout
    stop_lines = [L for L in stdout.splitlines() if L.startswith("STOP:")]
    fail_lines = [L for L in stdout.splitlines() if L.startswith("FAIL:")]

    meta = read_allowlisted_meta() if os.path.lexists(OUT_DIR) else "(OUT_DIR assente post-run)"
    scrub_out = read_scrub("load_stdout.scrub") if os.path.lexists(OUT_DIR) else "(assente)"
    scrub_err = read_scrub("load_stderr.scrub") if os.path.lexists(OUT_DIR) else "(assente)"

    marker_in_scrub = MARKER in scrub_out
    # telemetry flags from meta if present
    tele_marker_stdout = "load_marker_stdout=yes" in meta
    tele_marker_raw = "load_marker_raw_stdout=yes" in meta
    tele_pass_gate = "load_verdict=PASS_GATE" in meta
    root_class = ""
    for L in meta.splitlines():
        if L.startswith("load_root_cause_class="):
            root_class = L.split("=", 1)[1]

    gate_pass = (rc == 0) and marker_in_scrub and has_pass and has_load_ok
    # Also accept tele_marker_stdout if scrub file somehow unreadable but meta says yes AND pass emit
    if not gate_pass and rc == 0 and has_pass and has_load_ok and tele_marker_stdout and tele_pass_gate:
        # still require scrub evidence when file exists
        if scrub_out == "(assente)":
            gate_pass = True

    # Founder criterion: exit 0 AND marker in scrubbed stdout
    decisive = (rc == 0) and (marker_in_scrub or (tele_marker_stdout and tele_pass_gate and has_pass))
    # Prefer scrub file as primary
    if marker_in_scrub and rc == 0 and has_pass:
        decisive = True
    if not marker_in_scrub:
        decisive = False
        if tele_marker_stdout and scrub_out == "(assente)" and rc == 0 and has_pass:
            decisive = True

    verdict = "PASS" if decisive and gate_pass else ("PASS" if decisive else "FAIL")
    # Align: require scrubbed marker primarily
    if rc == 0 and marker_in_scrub and has_pass:
        verdict = "PASS"
    else:
        verdict = "FAIL"

    # Cause classification on FAIL
    cause = "N/A"
    if verdict == "FAIL":
        if rc != 0 and "FAIL:PROBE_LOAD_MARKER" in stdout:
            cause = "FAIL_LOAD_MARKER (rc!=0); class=" + (root_class or "?")
        elif rc != 0 and "FAIL:PROBE_FILE" in stdout:
            cause = "FAIL_FILE_BRANCH"
        elif rc != 0 and stop_lines:
            cause = "STOP:" + ",".join(stop_lines)
        elif rc == 0 and not marker_in_scrub:
            cause = "EXIT0_BUT_NO_SCRUBBED_MARKER (non-PASS per criterio)"
        else:
            cause = f"OTHER rc={rc} stops={stop_lines} fails={fail_lines} class={root_class}"

    # Historical preservation re-check (read-only)
    hist_ok = sha(FAIL_REPORT) == FAIL_SHA
    for path, exp in V512[:3]:
        hist_ok = hist_ok and (sha(path) == exp)

    report = f"""# REPORT — G2-B V5.1.3 Single Probe Execution

Data: 2026-12-04  
Autorizzazione: **STEP G2B-08 — una sola esecuzione**  
Retry: **nessuno**

---

## 1. Verdetto complessivo

### {verdict}

| Criterio | Esito |
|----------|-------|
| Exit code == 0 | {"PASS" if rc == 0 else f"FAIL (rc={rc})"} |
| Marker `{MARKER}` in `load_stdout.scrub` | {"PASS" if marker_in_scrub else "FAIL"} |
| Emit `PROBE_DEBUG_PASS` | {"PASS" if has_pass else "FAIL"} |
| Emit `PROBE_LOAD_OK` | {"PASS" if has_load_ok else "FAIL"} |
| Gate (rc0 ∧ marker scrubbed ∧ pass emit) | {"PASS" if verdict == "PASS" else "FAIL"} |

**Nota:** marker solo nel raw / solo stderr / solo `load_rc=0` **non** costituiscono PASS.

{"**Causa FAIL:** " + cause if verdict == "FAIL" else ""}

---

## 2. Precheck

| Controllo | Esito |
|-----------|-------|
| Report install G2B-07 letto | PASS |
| Hash/mode/regular/no-symlink 4 artefatti | vedi log |
| OUT_DIR V5.1.3 assente | {"PASS" if "PASS OUT_DIR_ABSENT" in "\\n".join(pre_lines) else "FAIL"} |
| V5.1.2 invariato + FAIL report | vedi log |

```text
{chr(10).join(pre_lines)}
```

---

## 3. Esecuzione unica

| Campo | Valore |
|-------|--------|
| Comando | `bash /tmp/probe_debug_v5_1_3.sh` |
| Timestamp UTC | {ts} |
| Exit code | **{rc}** |
| Retry | **0** |

### stdout (allowlist probe / telemetria)

```text
{stdout if stdout.strip() else "(vuoto)"}
```

### stderr

```text
{stderr if stderr.strip() else "(vuoto)"}
```

Log: `{STDOUT_LOG}` / `{STDERR_LOG}`

---

## 4. Marker / scrub / meta (solo evidenze consentite)

| Evidenza | Valore |
|----------|--------|
| `PROBE_FILE_OK` | {has_file_ok} |
| `PROBE_LOAD_OK` | {has_load_ok} |
| `PROBE_DEBUG_PASS` | {has_pass} |
| Marker in stdout processo | {marker_stdout_rawish} |
| Marker in `load_stdout.scrub` | {marker_in_scrub} |
| `load_marker_raw_stdout` (meta) | {tele_marker_raw} |
| `load_marker_stdout` (meta) | {tele_marker_stdout} |
| `load_verdict=PASS_GATE` | {tele_pass_gate} |
| root_cause_class | {root_class or "(n/d)"} |
| STOP lines | {stop_lines} |
| FAIL lines | {fail_lines} |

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
{scrub_err}
```

Nessun raw mongosh persistito/pubblicato.

---

## 5. Matrice controllo / evidenza / verdetto

| Controllo | Evidenza | Verdetto |
|-----------|----------|----------|
| Precheck | §2 | **PASS** |
| Una sola esecuzione | nessun retry | **PASS** |
| Exit code | {rc} | **{"PASS" if rc == 0 else "FAIL"}** |
| Marker scrubbed stdout | {marker_in_scrub} | **{"PASS" if marker_in_scrub else "FAIL"}** |
| Gate complessivo | §1 | **{verdict}** |
| Conservazione V5.1.2 / FAIL | hist_ok={hist_ok} | **{"PASS" if hist_ok else "FAIL"}** |
| Nessun mongosh autonomo | solo via probe | **PASS** |

---

## 6. Conservazione storici

| Artefatto | Stato |
|-----------|-------|
| FAIL report V5.1.2 | {"invariato" if hist_ok else "ANOMALIA"} |
| Helper / OUT_DIR V5.1.2 | controllati in precheck; non modificati da questo step |
| Artefatti installati V5.1.3 | non reinstallati / non modificati |

---

## 7. Attività non eseguite

- nessun retry
- nessuna reinstall/modifica
- nessun mongosh fuori dal probe
- nessun accesso Railway/Production
- nessun commit/push

---

## 8. Conclusione

Verdetto: **{verdict}**

STOP — nessuna ulteriore attività senza nuova autorizzazione Founder.
"""
    REPORT.write_bytes(report.replace("\r\n", "\n").encode("utf-8"))
    print(f"PROBE_EXIT={rc}")
    print(f"VERDICT={verdict}")
    print(f"MARKER_SCRUB={marker_in_scrub}")
    print(f"REPORT={REPORT}")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
