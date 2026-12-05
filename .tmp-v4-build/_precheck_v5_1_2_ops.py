#!/usr/bin/env python3
from pathlib import Path
import hashlib
import os

BASE = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
EXP = {
    "g2b_mongo_ro_meta_io_v5_1_2.py": "a3553aa561f6ffff1171f0df1cac287d82804340e2b331543a3c0df46faa65a7",
    "g2b_mongo_ro_load_telemetry_v5_1_2.py": "6f652c9241caf5a0ef635947406725e7c7193aa21a6b2c39fe0e9d709317fdad",
    "probe_debug_v5_1_2.sh": "8eeaf556a8c3cd3779c5da9ff41291b0797f6e253fc54b5d4d10f8067d4d504e",
    "test_probe_load_telemetry_v5_1_2.py": "8f953392d207eeb46da287128fa8928b69c7de7eec98f8ced44260276eb35206",
}
print("=== SOURCE HASH ===")
ok = True
for n, e in EXP.items():
    p = BASE / n
    d = p.read_bytes()
    h = hashlib.sha256(d).hexdigest()
    m = h == e
    ok = ok and m
    print(f"{n} symlink={p.is_symlink()} cr={d.count(13)} match={m} sha={h}")
print("SOURCES_OK" if ok else "SOURCES_FAIL")

print("=== DEST COLLISION ===")
for p in (
    "/tmp/probe_debug_v5_1_2.sh",
    "/tmp/g2b_mongo_ro_meta_io_v5_1_2.py",
    "/tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py",
    "/tmp/g2b-mongo-v5-1-2",
):
    print(p, "lexists", os.path.lexists(p))

print("=== DEPS ===")
for p in ("/tmp/g2b_mongo_ro_stdin_probe_v4.js", "/tmp/g2b_mongo_ro_scrub_v4.py"):
    path = Path(p)
    if not path.exists():
        print(p, "MISSING")
        continue
    d = path.read_bytes()
    print(p, "symlink", path.is_symlink(), "bytes", len(d), "sha", hashlib.sha256(d).hexdigest())
    print("HEAD", repr(d[:120]))
