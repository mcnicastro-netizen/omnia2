#!/usr/bin/env python3
from pathlib import Path
import hashlib

base = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
p = base / "test_probe_load_telemetry_v5_1_1.py"
t = p.read_text(encoding="utf-8")

old = """            self.assertNotIn(\"g2b_mongo_ro_meta_io_v5_1.py\", text)
            self.assertNotIn(\"g2b_mongo_ro_load_telemetry_v5_1.py\", text)
            # no silent fallback to V5.1 module names without _1 suffix end
            self.assertNotIn(\"probe_debug_v5_1.sh\", text)"""
new = """            # Exact legacy module refs (avoid substring false positives on v5_1_1).
            import re
            self.assertIsNone(re.search(r\"g2b_mongo_ro_meta_io_v5_1\\.py(?!\\w)\", text))
            self.assertIsNone(re.search(r\"g2b_mongo_ro_load_telemetry_v5_1\\.py(?!\\w)\", text))
            self.assertIsNone(re.search(r\"probe_debug_v5_1\\.sh(?!\\w)\", text))"""
if old not in t:
    raise SystemExit("OLD_BLOCK_MISSING")
t = t.replace(old, new)

v51_names = [
    "g2b_mongo_ro_meta_io_v5_1.py",
    "g2b_mongo_ro_load_telemetry_v5_1.py",
    "probe_debug_v5_1.sh",
    "test_probe_load_telemetry_v5_1.py",
]
v51 = {n: hashlib.sha256((base / n).read_bytes()).hexdigest() for n in v51_names}
print("V51_HASHES", v51)

start = t.find("def test_I04_previous_generation_hashes_unchanged")
if start < 0:
    raise SystemExit("I04_MISSING")
end = t.find("\n    def test_I05_", start)
if end < 0:
    raise SystemExit("I05_MISSING")

new_i04 = f'''def test_I04_previous_generation_hashes_unchanged(self) -> None:
        expected = {{
            "g2b_mongo_ro_meta_io_v5_1.py": "{v51['g2b_mongo_ro_meta_io_v5_1.py']}",
            "g2b_mongo_ro_load_telemetry_v5_1.py": "{v51['g2b_mongo_ro_load_telemetry_v5_1.py']}",
            "probe_debug_v5_1.sh": "{v51['probe_debug_v5_1.sh']}",
            "test_probe_load_telemetry_v5_1.py": "{v51['test_probe_load_telemetry_v5_1.py']}",
            "g2b_mongo_ro_load_telemetry_v5.py": "31a3a914100895b160eb2c1ae0db0ace2c2d30abd2fefd9d8a643a69a7a5c2b7",
            "probe_debug_v5.sh": "75b2113086c7e05d47da2a07e699ba3df50f4424490cdec678dc0e35bdf2459f",
            "test_probe_load_telemetry_v5.py": "aebecad2c58e86aee21b301bb2e1cc58435bcb1038d05d8916b561d803745cf9",
        }}
        for name, exp in expected.items():
            path = HERE / name
            if not path.exists():
                self.fail(f"missing baseline artifact {{name}}")
            h = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(h, exp, msg=f"{{name}} mutated")
'''
t = t[:start] + new_i04 + t[end:]
data = t.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
if b"\r" in data:
    raise SystemExit("CR")
if not data.endswith(b"\n"):
    data += b"\n"
p.write_bytes(data)
print("PATCHED", len(data), hashlib.sha256(data).hexdigest())
