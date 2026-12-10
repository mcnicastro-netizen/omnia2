#!/usr/bin/env python3
"""G2B-07 checkpoint — read-only inventory."""
from __future__ import annotations

import hashlib
import os
import stat
from pathlib import Path

S = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
EXPECTED = {
    "g2b_mongo_ro_meta_io_v5_1_2.py": "a3553aa561f6ffff1171f0df1cac287d82804340e2b331543a3c0df46faa65a7",
    "g2b_mongo_ro_load_telemetry_v5_1_2.py": "6f652c9241caf5a0ef635947406725e7c7193aa21a6b2c39fe0e9d709317fdad",
    "probe_debug_v5_1_2.sh": "8eeaf556a8c3cd3779c5da9ff41291b0797f6e253fc54b5d4d10f8067d4d504e",
    "test_probe_load_telemetry_v5_1_2.py": "8f953392d207eeb46da287128fa8928b69c7de7eec98f8ced44260276eb35206",
    "REPORT-G2B-V5-1-2-SINGLE-PROBE-EXECUTION.md": "b342a83dc233a81f8cc7a1ed13d5bedee0f76b3dff7c38382e860ba900feab2e",
    "g2b_mongo_ro_scrub_v5_1_3.py": "6c17ff21d54ff65cbfc98287ba4c7f73189f4dfa4cf1892e8d0a5ccea3ce5249",
    "g2b_mongo_ro_meta_io_v5_1_3.py": "09b3f7ca4135feb3e032c9a49cb45e36bdaf1af7f3b6ad425c63c9a2e7c44182",
    "g2b_mongo_ro_load_telemetry_v5_1_3.py": "8c1c94a90e1b17a1884e3819125fa90ed7792599aff986811d83032344bad6f6",
    "probe_debug_v5_1_3.sh": "1cef3bcc170d36e4f4f4440a2aacaadef4b766b9bc53ad80fd569bdaa6663f0a",
}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def describe(path: str) -> None:
    if not os.path.lexists(path):
        print(f"ABSENT {path}")
        return
    st = os.lstat(path)
    print(
        f"EXISTS {path} mode={oct(st.st_mode & 0o777)} "
        f"link={stat.S_ISLNK(st.st_mode)} dir={stat.S_ISDIR(st.st_mode)} "
        f"reg={stat.S_ISREG(st.st_mode)} size={st.st_size}"
    )


def main() -> int:
    print("=== HASH ===")
    ok = True
    for name, exp in EXPECTED.items():
        p = S / name
        got = sha(p)
        match = got == exp
        ok = ok and match
        print(f"{'OK' if match else 'MISMATCH'} {got} {name}")
    print("=== PATHS ===")
    for p in (
        "/tmp/g2b-mongo-v5-1-2",
        "/tmp/g2b-mongo-v5-1-3",
        "/tmp/g2b_mongo_ro_scrub_v5_1_3.py",
        "/tmp/g2b_mongo_ro_meta_io_v5_1_3.py",
        "/tmp/g2b_mongo_ro_load_telemetry_v5_1_3.py",
        "/tmp/probe_debug_v5_1_3.sh",
        "/tmp/g2b_mongo_ro_meta_io_v5_1_2.py",
        "/tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py",
        "/tmp/probe_debug_v5_1_2.sh",
    ):
        describe(p)
    print("CHECKPOINT", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
