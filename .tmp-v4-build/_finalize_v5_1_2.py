#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import os
from pathlib import Path

BASE = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")

V512 = [
    "g2b_mongo_ro_meta_io_v5_1_2.py",
    "g2b_mongo_ro_load_telemetry_v5_1_2.py",
    "probe_debug_v5_1_2.sh",
    "test_probe_load_telemetry_v5_1_2.py",
]
PREV = {
    "g2b_mongo_ro_meta_io_v5_1_1.py": "7986013282706c661ed10bcf9ca1c9afcec44c7544c97a01b20605f1ab49c049",
    "g2b_mongo_ro_load_telemetry_v5_1_1.py": "8f49c38deb43915853ec8cf21c1a6f55d4b147c86178eef78bc3e8a973986c9a",
    "probe_debug_v5_1_1.sh": "5cd559cd54ec9d30f0eabb94a1bb7d4acebc23f50f0a4517850db8a06526757d",
    "test_probe_load_telemetry_v5_1_1.py": "23f6d9dfa3582deb9bf80c6b85b53bd936929bc8df950e6b19c4eb5777aa8ca3",
    "probe_debug_v5_1.sh": "afac079cc17b645d81232b4efd1b58f593306ebdd846c4daa4e38a8b96d5b06a",
}

hashes = {}
lines = []
for name in V512:
    data = (BASE / name).read_bytes()
    assert data.count(13) == 0
    assert data.endswith(b"\n")
    h = hashlib.sha256(data).hexdigest()
    hashes[name] = (len(data), h)
    lines.append(f"{name} bytes={len(data)} cr=0 sha={h}")

for name, exp in PREV.items():
    h = hashlib.sha256((BASE / name).read_bytes()).hexdigest()
    assert h == exp, name
    lines.append(f"PREV_OK {name}")

assert not os.path.lexists("/tmp/g2b-mongo-v5-1-2")
lines.append("OUT_DIR_ABSENT")
(BASE / "_v5_1_2_verify_hashes.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
for k, (n, h) in hashes.items():
    print(f"HASH {k}={h} bytes={n}")
print("VERIFY_OK")
