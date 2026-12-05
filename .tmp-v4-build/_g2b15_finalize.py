#!/usr/bin/env python3
"""LF-normalize G2B-15 staging artifacts and confirm hashes match /tmp."""
from __future__ import annotations

import hashlib
from pathlib import Path

STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
NAMES = [
    "g2b_mongo_ro_run_v5_1_5.sh",
    "g2b_mongo_ro_operational_lib_v5_1_5.py",
    "g2b_mongo_ro_validate_g2b15.py",
    "_install_g2b15_package.py",
]


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


for n in NAMES:
    p = STAGING / n
    b = p.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    p.write_bytes(b)
    t = Path("/tmp") / n if n.startswith("g2b_") else None
    if t and t.exists():
        tb = t.read_bytes()
        print(f"{n} staging={sha(b)} tmp={sha(tb)} match={sha(b)==sha(tb)}")
    else:
        print(f"{n} staging={sha(b)}")
