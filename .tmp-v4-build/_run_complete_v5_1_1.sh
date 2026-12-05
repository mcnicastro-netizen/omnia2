#!/usr/bin/env bash
set -Eeuo pipefail
BASE=/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build
cd "$BASE"
LOG="$BASE/_v5_1_1_completion_log.txt"
exec > >(tee "$LOG") 2>&1

echo "=== ENV ==="
uname -a
python3 --version
which python3
pwd

echo "=== PATCH PRECHECK ==="
ls -la _patch_test_v5_1_1.py
file _patch_test_v5_1_1.py
if [ -L _patch_test_v5_1_1.py ]; then echo FAIL_SYMLINK; exit 1; fi
echo NOT_SYMLINK
sha256sum _patch_test_v5_1_1.py
# strip CR from patch runner itself if any
sed -i 's/\r$//' _patch_test_v5_1_1.py
python3 -m py_compile _patch_test_v5_1_1.py
echo SYNTAX_OK

echo "=== SUITE HASH BEFORE PATCH ==="
sha256sum test_probe_load_telemetry_v5_1_1.py
python3 - <<'PY'
from pathlib import Path
p = Path("test_probe_load_telemetry_v5_1_1.py")
t = p.read_text(encoding="utf-8")
needles = [
    'self.assertNotIn("g2b_mongo_ro_meta_io_v5_1.py", text)',
    'self.assertNotIn("g2b_mongo_ro_load_telemetry_v5_1.py", text)',
    'self.assertNotIn("probe_debug_v5_1.sh", text)',
]
print("pre_patch_needles", all(n in t for n in needles))
print("i04_present", "def test_I04_previous_generation_hashes_unchanged" in t)
print("i05_present", "def test_I05_" in t)
PY

echo "=== APPLY PATCH ==="
python3 _patch_test_v5_1_1.py

echo "=== SUITE HASH AFTER PATCH ==="
sha256sum test_probe_load_telemetry_v5_1_1.py
python3 - <<'PY'
from pathlib import Path
d = Path("test_probe_load_telemetry_v5_1_1.py").read_bytes()
print("cr", d.count(13), "endswith_nl", d.endswith(b"\n"), "bytes", len(d))
assert d.count(13) == 0
assert d.endswith(b"\n")
t = d.decode("utf-8")
assert 're.search(r"g2b_mongo_ro_meta_io_v5_1\\.py(?!\\w)"' in t
assert 'self.assertNotIn("g2b_mongo_ro_meta_io_v5_1.py", text)' not in t
print("PATCH_CONTENT_OK")
PY

echo "=== OUT_DIR BEFORE TESTS ==="
if [ -e /tmp/g2b-mongo-v5-1-1 ] || [ -L /tmp/g2b-mongo-v5-1-1 ]; then
  echo "UNEXPECTED_OUT_DIR_EXISTS"
  ls -la /tmp/g2b-mongo-v5-1-1
  exit 1
fi
echo OUT_DIR_ABSENT_OK

echo "=== RUN ISOLATED SUITE ==="
set +e
python3 test_probe_load_telemetry_v5_1_1.py
SUITE_RC=$?
set -e
echo "SUITE_EXIT_CODE=$SUITE_RC"

echo "=== OUT_DIR AFTER TESTS ==="
if [ -e /tmp/g2b-mongo-v5-1-1 ] || [ -L /tmp/g2b-mongo-v5-1-1 ]; then
  echo "UNEXPECTED_OUT_DIR_CREATED"
  ls -la /tmp/g2b-mongo-v5-1-1
  exit 1
fi
echo OUT_DIR_STILL_ABSENT_OK

exit "$SUITE_RC"
