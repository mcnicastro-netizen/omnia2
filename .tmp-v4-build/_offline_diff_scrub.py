#!/usr/bin/env python3
import difflib
from pathlib import Path

a = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/g2b_mongo_ro_scrub_v4.py").read_bytes()
b = Path("/tmp/g2b_mongo_ro_scrub_v4.py").read_bytes()
print("staging_len", len(a), "cr", a.count(13), "lf", a.count(10))
print("tmp_len", len(b), "cr", b.count(13), "lf", b.count(10))
sa = a.decode("utf-8", "replace").splitlines()
sb = b.decode("utf-8", "replace").splitlines()
for line in difflib.unified_diff(sa, sb, fromfile="staging", tofile="tmp", lineterm=""):
    print(line)
