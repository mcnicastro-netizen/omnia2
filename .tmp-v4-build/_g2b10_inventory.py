#!/usr/bin/env python3
import hashlib
import os
from pathlib import Path

S = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
src = S / "g2b_mongo_ro_scrub_v5_1_4.py"
dst = S / "g2b_mongo_ro_scrub_v5_1_4.PRE-G2B10.py"
data = src.read_bytes()
dst.write_bytes(data)
print("SNAP", hashlib.sha256(data).hexdigest(), len(data))
for n in [
    "g2b_mongo_ro_scrub_v5_1_4.py",
    "g2b_mongo_ro_meta_io_v5_1_4.py",
    "g2b_mongo_ro_load_telemetry_v5_1_4.py",
    "probe_debug_v5_1_4.sh",
    "g2b_mongo_ro_scrub_v5_1_3.py",
    "probe_debug_v5_1_3.sh",
    "g2b_mongo_ro_meta_io_v5_1_2.py",
    "probe_debug_v5_1_2.sh",
    "REPORT-G2B-V5-1-2-SINGLE-PROBE-EXECUTION.md",
    "REPORT-G2B-V5-1-3-SINGLE-PROBE-EXECUTION.md",
    "REPORT-G2B-V5-1-4-ROOT-CAUSE-AND-OFFLINE-REMEDIATION.md",
]:
    p = S / n
    print(hashlib.sha256(p.read_bytes()).hexdigest(), n)
print("OUT512", os.path.lexists("/tmp/g2b-mongo-v5-1-2"))
print("OUT513", os.path.lexists("/tmp/g2b-mongo-v5-1-3"))
print("OUT514", os.path.lexists("/tmp/g2b-mongo-v5-1-4"))
