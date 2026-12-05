#!/usr/bin/env bash
set -Eeuo pipefail
BASE=/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build
cd "$BASE"

python3 - <<'PY'
from pathlib import Path
import hashlib
p = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_install_v5_1_2_exclusive.py")
d = p.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
p.write_bytes(d)
print("installer_cr", d.count(13), "sha", hashlib.sha256(d).hexdigest())
PY

echo "=== PRE-INSTALL HASH RECHECK ==="
python3 _precheck_v5_1_2_ops.py

echo "=== INSTALL INVENTORY ==="
echo "WRITE /tmp/g2b_mongo_ro_meta_io_v5_1_2.py mode 0600 O_EXCL"
echo "WRITE /tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py mode 0600 O_EXCL"
echo "WRITE /tmp/probe_debug_v5_1_2.sh mode 0700 O_EXCL"
echo "NO OUT_DIR create; NO overwrite; NO path rewrite"

echo "=== INSTALL ONCE ==="
python3 _install_v5_1_2_exclusive.py

echo "=== POST-INSTALL ==="
for f in /tmp/g2b_mongo_ro_meta_io_v5_1_2.py /tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py /tmp/probe_debug_v5_1_2.sh; do
  ls -la "$f"
  file "$f"
  if [ -L "$f" ]; then echo SYMLINK_FAIL; exit 1; fi
  echo NOT_SYMLINK
  sha256sum "$f"
done
bash -n /tmp/probe_debug_v5_1_2.sh
echo INSTALLED_BASH_N_OK
if [ -e /tmp/g2b-mongo-v5-1-2 ] || [ -L /tmp/g2b-mongo-v5-1-2 ]; then
  echo OUT_DIR_UNEXPECTED; exit 1
fi
echo OUT_DIR_STILL_ABSENT

echo "=== PREV IMMUTABLE ==="
sha256sum \
  g2b_mongo_ro_meta_io_v5_1_1.py \
  probe_debug_v5_1_1.sh \
  probe_debug_v5_1.sh \
  g2b_mongo_ro_meta_io_v5_1.py
