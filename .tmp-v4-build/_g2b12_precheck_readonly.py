#!/usr/bin/env python3
"""G2B-12 read-only precheck. Does not execute the probe."""
from __future__ import annotations

import hashlib
import os
import stat
import subprocess
from pathlib import Path

S = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
INSTALL_REPORT = S / "REPORT-G2B-V5-1-4-INSTALLATION-AND-POSTCHECK.md"
PREFLIGHT = S / "REPORT-G2B-V5-1-4-SECURITY-PREFLIGHT.md"

INSTALLED = [
    ("/tmp/g2b_mongo_ro_scrub_v5_1_4.py", "ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced", 0o600),
    ("/tmp/g2b_mongo_ro_meta_io_v5_1_4.py", "dbb56219e21b41065539f90f2a7147c820a462122c9a4d08f12a04fed4d8b64f", 0o600),
    ("/tmp/g2b_mongo_ro_load_telemetry_v5_1_4.py", "4ecc9d7d6dd3f0586dc48b61fa3e6f16b9882939ba3d82457bb14cee2af9485f", 0o600),
    ("/tmp/g2b_mongo_ro_stdin_probe_v5_1_4.js", "2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d", 0o600),
    ("/tmp/probe_debug_v5_1_4.sh", "60b89bbc03373d10d949e24f69c4e250b19220817ea0cad178ebb922881c6bd3", 0o700),
]

HIST = [
    ("/tmp/g2b_mongo_ro_scrub_v5_1_3.py", "6c17ff21d54ff65cbfc98287ba4c7f73189f4dfa4cf1892e8d0a5ccea3ce5249"),
    ("/tmp/probe_debug_v5_1_3.sh", "1cef3bcc170d36e4f4f4440a2aacaadef4b766b9bc53ad80fd569bdaa6663f0a"),
    ("/tmp/g2b_mongo_ro_meta_io_v5_1_2.py", "a3553aa561f6ffff1171f0df1cac287d82804340e2b331543a3c0df46faa65a7"),
    ("/tmp/probe_debug_v5_1_2.sh", "8eeaf556a8c3cd3779c5da9ff41291b0797f6e253fc54b5d4d10f8067d4d504e"),
    (str(S / "REPORT-G2B-V5-1-2-SINGLE-PROBE-EXECUTION.md"), "b342a83dc233a81f8cc7a1ed13d5bedee0f76b3dff7c38382e860ba900feab2e"),
    (str(S / "REPORT-G2B-V5-1-3-SINGLE-PROBE-EXECUTION.md"), "77e9d896a36af8924a5368118ff020d1f82b949132fbb5ecefa470226579c972"),
]


def sha(p: str | Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main() -> int:
    ok = True
    if not INSTALL_REPORT.is_file() or not PREFLIGHT.is_file():
        print("FAIL missing reports")
        return 1
    print("PASS read install+preflight reports")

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
            print("PASS", path, "mode", oct(got_mode), "sha", h)

    bn = subprocess.run(["bash", "-n", "/tmp/probe_debug_v5_1_4.sh"], capture_output=True)
    print("BASH_N", bn.returncode)
    if bn.returncode != 0:
        ok = False

    if os.path.lexists("/tmp/g2b-mongo-v5-1-4"):
        print("FAIL OUT_DIR_EXISTS")
        ok = False
    else:
        print("PASS OUT_DIR_ABSENT")

    for path, exp in HIST:
        if not os.path.lexists(path) or sha(path) != exp:
            print("FAIL hist", path)
            ok = False
        else:
            print("PASS hist", path)

    for d in ("/tmp/g2b-mongo-v5-1-2", "/tmp/g2b-mongo-v5-1-3"):
        if not os.path.lexists(d):
            print("FAIL hist OUT", d)
            ok = False
        else:
            print("PASS hist OUT", d)

    print("PRECHECK_ALL_PASS" if ok else "PRECHECK_FAIL_STOP")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
