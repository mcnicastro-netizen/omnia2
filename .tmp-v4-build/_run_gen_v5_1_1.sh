#!/usr/bin/env bash
set -Eeuo pipefail
BASE=/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build
GEN="$BASE/_gen_v5_1_1.py"
python3 - <<'PY'
from pathlib import Path
p = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_gen_v5_1_1.py")
d = p.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
p.write_bytes(d)
print("gen_cr", d.count(13))
PY
python3 "$GEN"
for f in g2b_mongo_ro_meta_io_v5_1_1.py g2b_mongo_ro_load_telemetry_v5_1_1.py probe_debug_v5_1_1.sh; do
  p="$BASE/$f"
  echo "== $f"
  file "$p"
  python3 - <<PY
from pathlib import Path
import hashlib
d = Path("$p").read_bytes()
print("bytes", len(d), "cr", d.count(13), "sha", hashlib.sha256(d).hexdigest())
assert d.count(13) == 0
assert d.endswith(b"\n")
PY
done
bash -n "$BASE/probe_debug_v5_1_1.sh"
echo BASH_N_PASS
