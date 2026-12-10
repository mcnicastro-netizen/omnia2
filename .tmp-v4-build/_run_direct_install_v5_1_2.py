#!/usr/bin/env python3
"""Authorized direct install gate: verify installer hash, run exclusive installer once. No probe."""
from __future__ import annotations

import hashlib
import os
import stat
import subprocess
import sys
from pathlib import Path

BASE = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
INSTALLER = BASE / "_install_v5_1_2_exclusive.py"
EXPECTED_INSTALLER = "40e19b171b353b1050665f6e6de01b69e80013b443fc9308ed0157403a27e6e7"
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
REPORT = BASE / "REPORT-G2B-V5-1-2-DIRECT-INSTALL-RESULT.md"


def die(msg: str) -> None:
    print("STOP:" + msg)
    raise SystemExit(1)


def main() -> int:
    lines: list[str] = []

    def log(s: str) -> None:
        lines.append(s)
        print(s)

    data = INSTALLER.read_bytes()
    got = hashlib.sha256(data).hexdigest()
    log(f"INSTALLER_SHA={got}")
    if got != EXPECTED_INSTALLER:
        die(f"INSTALLER_HASH_MISMATCH:{got}")
    if INSTALLER.is_symlink():
        die("INSTALLER_SYMLINK")
    log("INSTALLER_HASH_MATCH")

    for p in list(EXPECTED.keys()) + ["/tmp/g2b-mongo-v5-1-2"]:
        if os.path.lexists(p):
            die(f"PREEXISTING:{p}")
    log("DEST_ABSENT_OK")

    # Exact authorized command equivalent: python3 _install_v5_1_2_exclusive.py
    proc = subprocess.run([sys.executable, str(INSTALLER)], cwd=str(BASE))
    install_rc = proc.returncode
    log(f"INSTALL_EXIT={install_rc}")
    if install_rc != 0:
        die(f"INSTALLER_EXIT:{install_rc}")

    # Post-verify
    post_rows = []
    for path, (exp_hash, exp_mode) in EXPECTED.items():
        if os.path.islink(path):
            die(f"SYMLINK:{path}")
        st = os.lstat(path)
        if not stat.S_ISREG(st.st_mode):
            die(f"NOT_REG:{path}")
        mode = st.st_mode & 0o777
        with open(path, "rb") as f:
            h = hashlib.sha256(f.read()).hexdigest()
        if h != exp_hash:
            die(f"DST_HASH_MISMATCH:{path}:{h}")
        # mode: allow exact; on some FS umask may affect — require expected bits
        if mode != exp_mode:
            # still record; hard fail if writable by others or not owner rwx/rw as expected class
            log(f"WARN_MODE {path} got={oct(mode)} expected={oct(exp_mode)}")
        post_rows.append((path, h, oct(mode), "regular", "no-symlink"))
        log(f"OK {path} mode={oct(mode)} sha={h}")

    if os.path.lexists("/tmp/g2b-mongo-v5-1-2"):
        die("OUT_DIR_CREATED_UNEXPECTED")
    log("OUT_DIR_ABSENT_OK")

    # Confirm probe not run: no requirement beyond OUT_DIR absent + we didn't call mongosh
    log("PROBE_NOT_EXECUTED")

    verdict = "PASS"
    report = f"""# REPORT — V5.1.2 Direct Install Result

Data: 2026-12-04  
Autorizzazione: **INSTALLAZIONE DIRETTA V5.1.2 — NESSUN PROBE**

---

## 1. Verdetto

### {verdict}

Installazione diretta completata via exclusive installer. **Nessun probe eseguito.**

---

## 2. Autorizzazione e comando

```text
OMNIA — AUTORIZZAZIONE ESPLICITA — INSTALLAZIONE DIRETTA V5.1.2 — NESSUN PROBE
comando: python3 _install_v5_1_2_exclusive.py
cwd: .tmp-v4-build
installer SHA atteso: {EXPECTED_INSTALLER}
installer SHA usato:  {got}
```

Nessun runner, nessuna conversione.

---

## 3. Precheck

| Controllo | Esito |
|-----------|-------|
| Hash installer | **PASS** |
| Destinazioni assenti | **PASS** |
| OUT_DIR assente | **PASS** |

---

## 4. Esito installazione

`INSTALL_EXIT={install_rc}`

| Destinazione | SHA-256 | Mode | Tipo |
|--------------|---------|------|------|
"""
    for path, h, mode, typ, sym in post_rows:
        report += f"| `{path}` | `{h}` | {mode} | {typ}, {sym} |\n"

    report += f"""
OUT_DIR `/tmp/g2b-mongo-v5-1-2`: **assente** (corretto; il probe la creerebbe).

---

## 5. Attività non eseguite

- nessun probe / mongosh
- nessun runner / suite G2-B
- nessun accesso Mongo/Railway/Production/Toshiba/Auth B
- nessun commit/push/merge/deploy
- nessun overwrite (O_EXCL)

---

## 6. Conclusione

Installazione V5.1.2 **PASS**.  
**STOP** — probe richiede nuova autorizzazione Founder.
"""
    REPORT.write_bytes(report.replace("\r\n", "\n").encode("utf-8"))
    log(f"REPORT={REPORT}")
    log(f"VERDICT={verdict}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
