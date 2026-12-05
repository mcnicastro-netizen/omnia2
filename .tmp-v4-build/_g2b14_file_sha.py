#!/usr/bin/env python3
from pathlib import Path
import hashlib

p = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/REPORT-G2B-14-PRODUCTION-READ-ONLY-AGGREGATED-ACQUISITION.md")
b = p.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
p.write_bytes(b)
print(hashlib.sha256(b).hexdigest())
