#!/usr/bin/env python3
from pathlib import Path
import hashlib
import os

BASE = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
EXPECTED = {
    "g2b_mongo_ro_meta_io_v5_1_1.py": "7986013282706c661ed10bcf9ca1c9afcec44c7544c97a01b20605f1ab49c049",
    "g2b_mongo_ro_load_telemetry_v5_1_1.py": "8f49c38deb43915853ec8cf21c1a6f55d4b147c86178eef78bc3e8a973986c9a",
    "probe_debug_v5_1_1.sh": "5cd559cd54ec9d30f0eabb94a1bb7d4acebc23f50f0a4517850db8a06526757d",
    "test_probe_load_telemetry_v5_1_1.py": "23f6d9dfa3582deb9bf80c6b85b53bd936929bc8df950e6b19c4eb5777aa8ca3",
}
PREV = {
    "g2b_mongo_ro_meta_io_v5_1.py": "a2288d9e248dae4f74e0c15fff929b6c8a132e45884fcd4ad7c84bb374bfb8c9",
    "g2b_mongo_ro_load_telemetry_v5_1.py": "db6b833334dff3bcca9cedcdf934deb1dc112682d21906e2d17fc6f4885ee4bc",
    "probe_debug_v5_1.sh": "afac079cc17b645d81232b4efd1b58f593306ebdd846c4daa4e38a8b96d5b06a",
    "test_probe_load_telemetry_v5_1.py": "f2bb5dbb9c53ef9c0ceda36c31e1ec90a7a42f8d5883b9d3b1f73c0066f7a901",
    "g2b_mongo_ro_load_telemetry_v5.py": "31a3a914100895b160eb2c1ae0db0ace2c2d30abd2fefd9d8a643a69a7a5c2b7",
    "probe_debug_v5.sh": "75b2113086c7e05d47da2a07e699ba3df50f4424490cdec678dc0e35bdf2459f",
    "test_probe_load_telemetry_v5.py": "aebecad2c58e86aee21b301bb2e1cc58435bcb1038d05d8916b561d803745cf9",
}

print("=== V5.1.1 ===")
for name, exp in EXPECTED.items():
    p = BASE / name
    data = p.read_bytes()
    h = hashlib.sha256(data).hexdigest()
    print(
        f"{name} exists={p.exists()} symlink={p.is_symlink()} bytes={len(data)} "
        f"cr={data.count(13)} match={h == exp} sha={h}"
    )

print("=== PREV ===")
for name, exp in PREV.items():
    p = BASE / name
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    print(f"{name} match={h == exp} sha={h}")

print("OUT_DIR_LEXISTS", os.path.lexists("/tmp/g2b-mongo-v5-1-1"))

# Static probes on meta_io source
meta = (BASE / "g2b_mongo_ro_meta_io_v5_1_1.py").read_text(encoding="utf-8")
print("HAS_PREOPEN_LSTAT", "Pre-open lstat" in meta)
print("HAS_O_NOFOLLOW_APPEND", "O_WRONLY | os.O_APPEND | os.O_NOFOLLOW" in meta)
print("HAS_O_NONBLOCK", "O_NONBLOCK" in meta)
print("HAS_FSTAT_IDENTITY", "META_IDENTITY_CHANGED" in meta)

tel = (BASE / "g2b_mongo_ro_load_telemetry_v5_1_1.py").read_text(encoding="utf-8")
print("TEL_ALLOWED", 'ALLOWED_OUT_DIR = "/tmp/g2b-mongo-v5-1-1"' in tel)
print("TEL_SUBPROCESS", "import subprocess" in tel or "from subprocess" in tel)
print("TEL_PASS_GATE", "PASS_GATE" in tel)

sh = (BASE / "probe_debug_v5_1_1.sh").read_text(encoding="utf-8")
print("SH_OUT", "OUT_DIR=/tmp/g2b-mongo-v5-1-1" in sh)
print("SH_META_IO_V511", "g2b_mongo_ro_meta_io_v5_1_1.py" in sh)
print("SH_TEL_V511", "g2b_mongo_ro_load_telemetry_v5_1_1.py" in sh)

suite = (BASE / "test_probe_load_telemetry_v5_1_1.py").read_text(encoding="utf-8")
print("TEST_M10", "test_M10_special_file_rejected" in suite)
print("TEST_TOCTOU_RACE", "TOCTOU" in suite or "replace" in suite.lower() and "fifo" in suite.lower())
