#!/usr/bin/env python3
"""Read-only pre-authorization integrity check for V5.1.2. No artifact mutation."""
from pathlib import Path
import hashlib
import os

BASE = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
EXPECTED = {
    "g2b_mongo_ro_meta_io_v5_1_2.py": "a3553aa561f6ffff1171f0df1cac287d82804340e2b331543a3c0df46faa65a7",
    "g2b_mongo_ro_load_telemetry_v5_1_2.py": "6f652c9241caf5a0ef635947406725e7c7193aa21a6b2c39fe0e9d709317fdad",
    "probe_debug_v5_1_2.sh": "8eeaf556a8c3cd3779c5da9ff41291b0797f6e253fc54b5d4d10f8067d4d504e",
    "test_probe_load_telemetry_v5_1_2.py": "8f953392d207eeb46da287128fa8928b69c7de7eec98f8ced44260276eb35206",
}
PREV = {
    "g2b_mongo_ro_meta_io_v5_1_1.py": "7986013282706c661ed10bcf9ca1c9afcec44c7544c97a01b20605f1ab49c049",
    "g2b_mongo_ro_load_telemetry_v5_1_1.py": "8f49c38deb43915853ec8cf21c1a6f55d4b147c86178eef78bc3e8a973986c9a",
    "probe_debug_v5_1_1.sh": "5cd559cd54ec9d30f0eabb94a1bb7d4acebc23f50f0a4517850db8a06526757d",
    "test_probe_load_telemetry_v5_1_1.py": "23f6d9dfa3582deb9bf80c6b85b53bd936929bc8df950e6b19c4eb5777aa8ca3",
    "g2b_mongo_ro_meta_io_v5_1.py": "a2288d9e248dae4f74e0c15fff929b6c8a132e45884fcd4ad7c84bb374bfb8c9",
    "g2b_mongo_ro_load_telemetry_v5_1.py": "db6b833334dff3bcca9cedcdf934deb1dc112682d21906e2d17fc6f4885ee4bc",
    "probe_debug_v5_1.sh": "afac079cc17b645d81232b4efd1b58f593306ebdd846c4daa4e38a8b96d5b06a",
    "g2b_mongo_ro_load_telemetry_v5.py": "31a3a914100895b160eb2c1ae0db0ace2c2d30abd2fefd9d8a643a69a7a5c2b7",
    "probe_debug_v5.sh": "75b2113086c7e05d47da2a07e699ba3df50f4424490cdec678dc0e35bdf2459f",
    "test_probe_load_telemetry_v5.py": "aebecad2c58e86aee21b301bb2e1cc58435bcb1038d05d8916b561d803745cf9",
}

print("=== V5.1.2 ===")
for name, exp in EXPECTED.items():
    p = BASE / name
    data = p.read_bytes()
    h = hashlib.sha256(data).hexdigest()
    print(
        f"{name} regular={p.is_file() and not p.is_symlink()} symlink={p.is_symlink()} "
        f"cr={data.count(13)} match={h == exp} sha={h}"
    )

print("=== PREV ===")
for name, exp in PREV.items():
    p = BASE / name
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    print(f"{name} match={h == exp}")

print("OUT_v512", os.path.lexists("/tmp/g2b-mongo-v5-1-2"))
print("OUT_v511", os.path.lexists("/tmp/g2b-mongo-v5-1-1"))
# preserved archive presence (informational)
for cand in ("/tmp/g2b-mongo-v4-preserved", str(BASE / "g2b-mongo-v4-preserved")):
    print("PRES", cand, os.path.lexists(cand))

# suite log R02 line
log = BASE / "_v5_1_2_suite_output.txt"
if log.exists():
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
        if "R02" in line or "SUITE_EXIT" in line or "Ran 29" in line:
            print("LOG", line)
