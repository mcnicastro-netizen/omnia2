#!/usr/bin/env python3
"""G2B-08 read-only precheck. Does not execute the probe."""
from __future__ import annotations

import hashlib
import os
import stat
import subprocess
import sys
from pathlib import Path

S = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
PROBE = "/tmp/probe_debug_v5_1_3.sh"
OUT_DIR = "/tmp/g2b-mongo-v5-1-3"
OUT_DIR_512 = "/tmp/g2b-mongo-v5-1-2"
FAIL_REPORT = S / "REPORT-G2B-V5-1-2-SINGLE-PROBE-EXECUTION.md"
FAIL_SHA = "b342a83dc233a81f8cc7a1ed13d5bedee0f76b3dff7c38382e860ba900feab2e"
INSTALL_REPORT = S / "REPORT-G2B-V5-1-3-INSTALLATION-AND-POSTCHECK.md"

INSTALLED = [
    ("/tmp/g2b_mongo_ro_scrub_v5_1_3.py", "6c17ff21d54ff65cbfc98287ba4c7f73189f4dfa4cf1892e8d0a5ccea3ce5249", 0o600),
    ("/tmp/g2b_mongo_ro_meta_io_v5_1_3.py", "09b3f7ca4135feb3e032c9a49cb45e36bdaf1af7f3b6ad425c63c9a2e7c44182", 0o600),
    ("/tmp/g2b_mongo_ro_load_telemetry_v5_1_3.py", "8c1c94a90e1b17a1884e3819125fa90ed7792599aff986811d83032344bad6f6", 0o600),
    (PROBE, "1cef3bcc170d36e4f4f4440a2aacaadef4b766b9bc53ad80fd569bdaa6663f0a", 0o700),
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


def sha(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main() -> int:
    ok = True
    if not INSTALL_REPORT.is_file():
        print("FAIL missing install report")
        return 1
    print("PASS install_report", sha(INSTALL_REPORT))

    for path, exp, mode in INSTALLED:
        if not os.path.lexists(path):
            print("FAIL missing", path)
            ok = False
            continue
        st = os.lstat(path)
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
            print("FAIL type", path)
            ok = False
            continue
        got_mode = st.st_mode & 0o777
        h = sha(path)
        cr = Path(path).read_bytes().count(13)
        if h != exp or got_mode != mode or cr:
            print("FAIL", path, "sha", h, "mode", oct(got_mode), "cr", cr)
            ok = False
        else:
            print("PASS", path, "sha", h, "mode", oct(got_mode))

    if os.path.lexists(OUT_DIR):
        print("FAIL OUT_DIR_EXISTS", OUT_DIR)
        ok = False
    else:
        print("PASS OUT_DIR_ABSENT", OUT_DIR)

    if not os.path.lexists(OUT_DIR_512):
        print("FAIL historical OUT missing")
        ok = False
    else:
        print("PASS historical OUT present")

    for path, exp in V512:
        if not os.path.lexists(path) or sha(path) != exp:
            print("FAIL V512", path)
            ok = False
        else:
            print("PASS V512", path)

    if not FAIL_REPORT.is_file() or sha(FAIL_REPORT) != FAIL_SHA:
        print("FAIL FAIL-report")
        ok = False
    else:
        print("PASS FAIL-report", FAIL_SHA)

    text = Path(PROBE).read_text(encoding="utf-8")
    if "OUT_DIR=/tmp/g2b-mongo-v5-1-3" not in text or "SCRUB_PY_SRC=/tmp/g2b_mongo_ro_scrub_v5_1_3.py" not in text:
        print("FAIL probe path coherence")
        ok = False
    else:
        print("PASS probe path coherence")

    bn = subprocess.run(["bash", "-n", PROBE], capture_output=True)
    print("BASH_N", bn.returncode)
    if bn.returncode != 0:
        ok = False

    print("PRECHECK_ALL_PASS" if ok else "PRECHECK_FAIL_STOP")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
