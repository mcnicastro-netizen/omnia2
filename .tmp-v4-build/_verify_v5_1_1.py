#!/usr/bin/env python3
"""Independent verification for V5.1.1 — no probe, no mongosh, no OUT_DIR create."""
from __future__ import annotations

import hashlib
import os
import re
import subprocess
from pathlib import Path

BASE = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
OUT = BASE / "_v5_1_1_verify_output.txt"

V511 = [
    "g2b_mongo_ro_meta_io_v5_1_1.py",
    "g2b_mongo_ro_load_telemetry_v5_1_1.py",
    "probe_debug_v5_1_1.sh",
    "test_probe_load_telemetry_v5_1_1.py",
]

PREV = {
    "g2b_mongo_ro_meta_io_v5_1.py": "a2288d9e248dae4f74e0c15fff929b6c8a132e45884fcd4ad7c84bb374bfb8c9",
    "g2b_mongo_ro_load_telemetry_v5_1.py": "db6b833334dff3bcca9cedcdf934deb1dc112682d21906e2d17fc6f4885ee4bc",
    "probe_debug_v5_1.sh": "afac079cc17b645d81232b4efd1b58f593306ebdd846c4daa4e38a8b96d5b06a",
    "test_probe_load_telemetry_v5_1.py": "f2bb5dbb9c53ef9c0ceda36c31e1ec90a7a42f8d5883b9d3b1f73c0066f7a901",
    "g2b_mongo_ro_load_telemetry_v5.py": "31a3a914100895b160eb2c1ae0db0ace2c2d30abd2fefd9d8a643a69a7a5c2b7",
    "probe_debug_v5.sh": "75b2113086c7e05d47da2a07e699ba3df50f4424490cdec678dc0e35bdf2459f",
    "test_probe_load_telemetry_v5.py": "aebecad2c58e86aee21b301bb2e1cc58435bcb1038d05d8916b561d803745cf9",
}

lines: list[str] = []


def log(msg: str) -> None:
    lines.append(msg)
    print(msg)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


log("=== V5.1.1 ARTIFACTS ===")
hashes = {}
for name in V511:
    p = BASE / name
    data = p.read_bytes()
    h = hashlib.sha256(data).hexdigest()
    hashes[name] = h
    cr = data.count(13)
    nl = data.endswith(b"\n")
    nul = data.count(0)
    log(f"{name} bytes={len(data)} cr={cr} final_nl={nl} nul={nul} sha256={h}")
    assert cr == 0, name
    assert nl, name
    assert nul == 0, name
    # re-read identity
    assert sha(p) == h

log("=== BASH -n ===")
proc = subprocess.run(["bash", "-n", str(BASE / "probe_debug_v5_1_1.sh")], capture_output=True, text=True)
log(f"bash_n_rc={proc.returncode} stderr={proc.stderr!r}")
assert proc.returncode == 0

log("=== PIPEFAIL INTERPRETER (no probe) ===")
proc2 = subprocess.run(["bash", "-c", "set -Eeuo pipefail; echo PIPEFAIL_OK"], capture_output=True, text=True)
log(f"pipefail_rc={proc2.returncode} out={proc2.stdout.strip()}")
assert proc2.returncode == 0

log("=== DEPENDENCY GRAPH ===")
sh = (BASE / "probe_debug_v5_1_1.sh").read_text(encoding="utf-8")
tel = (BASE / "g2b_mongo_ro_load_telemetry_v5_1_1.py").read_text(encoding="utf-8")
meta = (BASE / "g2b_mongo_ro_meta_io_v5_1_1.py").read_text(encoding="utf-8")
assert "g2b_mongo_ro_meta_io_v5_1_1.py" in sh
assert "g2b_mongo_ro_load_telemetry_v5_1_1.py" in sh
assert "OUT_DIR=/tmp/g2b-mongo-v5-1-1" in sh
assert 'ALLOWED_OUT_DIR = "/tmp/g2b-mongo-v5-1-1"' in tel
assert 'ALLOWED_OUT_DIR = "/tmp/g2b-mongo-v5-1-1"' in meta
assert re.search(r"g2b_mongo_ro_meta_io_v5_1\.py(?!\w)", sh) is None
assert re.search(r"g2b_mongo_ro_load_telemetry_v5_1\.py(?!\w)", sh) is None
assert "OUT_DIR=/tmp/g2b-mongo-v4" not in sh
assert "OUT_DIR=/tmp/g2b-mongo-v5\n" not in sh
assert "V5_PATH_REJECT" in sh and "V5_PATH_REJECT" in meta and "V5_PATH_REJECT" in tel
log("graph: probe_debug_v5_1_1.sh -> meta_io_v5_1_1.py + load_telemetry_v5_1_1.py")
log("path-lock OUT_DIR=/tmp/g2b-mongo-v5-1-1 OK")
log("no silent fallback to V5.1 module filenames OK")

log("=== THREAT STATIC ===")
for label, text in (("meta", meta), ("tel", tel)):
    for bad in ("import subprocess", "from subprocess", "os.system", "import socket", "import requests", "mongosh --"):
        assert bad not in text, (label, bad)
log("no subprocess/socket/requests/mongosh in python helpers OK")
for bad in ("rm -rf /tmp/g2b-mongo-v4", 'rm -rf "$OUT_DIR"', "rm -rf /tmp/g2b-mongo-v5-1-1"):
    assert bad not in sh
log("cleanup scoped OK")
assert "Pre-open lstat" in meta
log("FIFO pre-open lstat present OK")

log("=== PREVIOUS GENERATION IMMUTABLE ===")
for name, exp in PREV.items():
    p = BASE / name
    h = sha(p)
    ok = h == exp
    log(f"{name} match={ok} sha256={h}")
    assert ok, name

log("=== OUT_DIR / PROBE ===")
log(f"lexists_v511={os.path.lexists('/tmp/g2b-mongo-v5-1-1')}")
assert not os.path.lexists("/tmp/g2b-mongo-v5-1-1")
log("probe not executed in this verifier (static only)")

log("=== HASHES_JSON ===")
for k, v in hashes.items():
    log(f"HASH {k}={v}")

OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
log(f"WROTE {OUT}")
print("VERIFY_PASS")
