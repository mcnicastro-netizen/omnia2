#!/usr/bin/env python3
from pathlib import Path

base = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
files = [
    "g2b_mongo_ro_run_v5_1_4.sh",
    "g2b_mongo_ro_agg_v5_1_4.js",
    "g2b_mongo_ro_agg_static_check_v5_1_4.py",
    "g2b_mongo_ro_package_validate_g2b13.py",
    "_install_g2b13_package.py",
    "REPORT-G2B-13-READ-ONLY-AGGREGATION-PACKAGE-READINESS.md",
]
for n in files:
    p = base / n
    b = p.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    p.write_bytes(b)
    print(f"LF_OK {n}")
