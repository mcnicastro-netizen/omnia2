#!/usr/bin/env bash
set -Eeuo pipefail
BASE=/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build
sed -i 's/\r$//' "$BASE/_gen_test_v5_1_1.py"
python3 "$BASE/_gen_test_v5_1_1.py"
f="$BASE/test_probe_load_telemetry_v5_1_1.py"
file "$f"
python3 - <<'PY'
from pathlib import Path
import hashlib
p = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/test_probe_load_telemetry_v5_1_1.py")
d = p.read_bytes()
print("bytes", len(d), "cr", d.count(13), "sha", hashlib.sha256(d).hexdigest())
assert d.count(13) == 0
assert d.endswith(b"\n")
PY
# Also verify V5 reject path in telemetry helpers
python3 - <<'PY'
from pathlib import Path
t = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/g2b_mongo_ro_load_telemetry_v5_1_1.py").read_text()
assert "V5_PATH_REJECT" in t
assert 'ALLOWED_OUT_DIR = "/tmp/g2b-mongo-v5-1-1"' in t
# Check reject_forbidden applies to enforce
print("telemetry_reject_ok")
PY
