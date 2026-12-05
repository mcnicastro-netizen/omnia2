#!/usr/bin/env python3
from pathlib import Path
import hashlib

p = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/g2b_mongo_ro_meta_io_v5_1_1.py")
d = p.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
if not d.endswith(b"\n"):
    d += b"\n"
assert b"Pre-open lstat" in d
assert d.count(13) == 0
p.write_bytes(d)
print("META_LF", len(d), hashlib.sha256(d).hexdigest())
