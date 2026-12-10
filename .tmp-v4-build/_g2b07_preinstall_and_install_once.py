#!/usr/bin/env python3
"""Pre-install gate + single exclusive V5.1.3 install. No probe. No retry."""
from __future__ import annotations

import hashlib
import os
import stat
import subprocess
import sys
from pathlib import Path

S = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
INSTALLER = S / "_install_v5_1_3_exclusive.py"
V512_OUT = "/tmp/g2b-mongo-v5-1-2"
V513_OUT = "/tmp/g2b-mongo-v5-1-3"

TARGETS = [
    ("/tmp/g2b_mongo_ro_scrub_v5_1_3.py", "6c17ff21d54ff65cbfc98287ba4c7f73189f4dfa4cf1892e8d0a5ccea3ce5249", 0o600),
    ("/tmp/g2b_mongo_ro_meta_io_v5_1_3.py", "09b3f7ca4135feb3e032c9a49cb45e36bdaf1af7f3b6ad425c63c9a2e7c44182", 0o600),
    ("/tmp/g2b_mongo_ro_load_telemetry_v5_1_3.py", "8c1c94a90e1b17a1884e3819125fa90ed7792599aff986811d83032344bad6f6", 0o600),
    ("/tmp/probe_debug_v5_1_3.sh", "1cef3bcc170d36e4f4f4440a2aacaadef4b766b9bc53ad80fd569bdaa6663f0a", 0o700),
]

V512_HELPERS = [
    ("/tmp/g2b_mongo_ro_meta_io_v5_1_2.py", "a3553aa561f6ffff1171f0df1cac287d82804340e2b331543a3c0df46faa65a7"),
    ("/tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py", "6f652c9241caf5a0ef635947406725e7c7193aa21a6b2c39fe0e9d709317fdad"),
    ("/tmp/probe_debug_v5_1_2.sh", "8eeaf556a8c3cd3779c5da9ff41291b0797f6e253fc54b5d4d10f8067d4d504e"),
]


def sha(p: str | Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def fingerprint(root: str) -> str:
    parts: list[str] = []
    if not os.path.lexists(root):
        return "ABSENT"
    for dirpath, dirnames, filenames in os.walk(root):
        for name in sorted(dirnames) + sorted(filenames):
            p = os.path.join(dirpath, name)
            st = os.lstat(p)
            rel = os.path.relpath(p, root)
            if stat.S_ISREG(st.st_mode) and not stat.S_ISLNK(st.st_mode):
                parts.append(f"{rel}:{st.st_mode & 0o777}:{sha(p)}")
            else:
                parts.append(f"{rel}:{st.st_mode}:{st.st_size}")
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


def main() -> int:
    print("=== PREINSTALL ===")
    if not os.path.lexists(V512_OUT):
        print("STOP:HISTORICAL_OUT_MISSING")
        return 1
    if os.path.lexists(V513_OUT):
        print("STOP:V513_OUT_EXISTS")
        return 1
    for dst, _, _ in TARGETS:
        if os.path.lexists(dst):
            print("STOP:TARGET_EXISTS", dst)
            return 1
    for name, exp in [
        ("g2b_mongo_ro_scrub_v5_1_3.py", TARGETS[0][1]),
        ("g2b_mongo_ro_meta_io_v5_1_3.py", TARGETS[1][1]),
        ("g2b_mongo_ro_load_telemetry_v5_1_3.py", TARGETS[2][1]),
        ("probe_debug_v5_1_3.sh", TARGETS[3][1]),
        ("_install_v5_1_3_exclusive.py", None),
    ]:
        p = S / name
        data = p.read_bytes()
        if data.count(13):
            print("STOP:CRLF", name)
            return 1
        if exp is not None and sha(p) != exp:
            print("STOP:STAGING_HASH", name, sha(p))
            return 1
        print("STAGING_OK", name, sha(p))

    bn = subprocess.run(["bash", "-n", str(S / "probe_debug_v5_1_3.sh")], capture_output=True)
    print("BASH_N", bn.returncode)
    if bn.returncode != 0:
        return 1

    fp_before = fingerprint(V512_OUT)
    helpers_before = {p: sha(p) for p, _ in V512_HELPERS}
    fail_before = sha(S / "REPORT-G2B-V5-1-2-SINGLE-PROBE-EXECUTION.md")
    print("V512_OUT_FP_BEFORE", fp_before)
    print("FAIL_SHA_BEFORE", fail_before)

    print("=== INSTALL ONCE ===")
    print("CMD", sys.executable, INSTALLER)
    cp = subprocess.run([sys.executable, str(INSTALLER)], capture_output=True, text=True)
    print("STDOUT:")
    print(cp.stdout)
    print("STDERR:")
    print(cp.stderr)
    print("INSTALL_EXIT", cp.returncode)
    if cp.returncode != 0 or "INSTALL_OK" not in cp.stdout:
        print("STOP:INSTALL_FAILED")
        return 1

    print("=== POSTCHECK ===")
    if os.path.lexists(V513_OUT):
        print("STOP:OUT_DIR_CREATED_BY_INSTALLER")
        return 1
    for dst, exp, mode in TARGETS:
        if not os.path.lexists(dst):
            print("STOP:MISSING", dst)
            return 1
        st = os.lstat(dst)
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
            print("STOP:BAD_TYPE", dst)
            return 1
        got_mode = st.st_mode & 0o777
        if got_mode != mode:
            print("STOP:MODE", dst, oct(got_mode))
            return 1
        if Path(dst).read_bytes().count(13):
            print("STOP:CRLF_DST", dst)
            return 1
        h = sha(dst)
        if h != exp:
            print("STOP:HASH", dst, h)
            return 1
        print("POST_OK", dst, oct(got_mode), h)

    bn2 = subprocess.run(["bash", "-n", "/tmp/probe_debug_v5_1_3.sh"], capture_output=True)
    print("BASH_N_INSTALLED", bn2.returncode)
    if bn2.returncode != 0:
        return 1

    fp_after = fingerprint(V512_OUT)
    print("V512_OUT_FP_AFTER", fp_after)
    if fp_after != fp_before:
        print("STOP:V512_OUT_MUTATED")
        return 1
    for p, exp in V512_HELPERS:
        h = sha(p)
        if h != exp or h != helpers_before[p]:
            print("STOP:V512_HELPER_MUTATED", p, h)
            return 1
        print("V512_HELPER_OK", p, h)
    fail_after = sha(S / "REPORT-G2B-V5-1-2-SINGLE-PROBE-EXECUTION.md")
    if fail_after != fail_before or fail_after != "b342a83dc233a81f8cc7a1ed13d5bedee0f76b3dff7c38382e860ba900feab2e":
        print("STOP:FAIL_REPORT_MUTATED", fail_after)
        return 1
    print("FAIL_REPORT_OK", fail_after)
    print("POSTCHECK_PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
