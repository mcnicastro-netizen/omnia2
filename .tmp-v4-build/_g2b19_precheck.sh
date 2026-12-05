#!/usr/bin/env bash
set -euo pipefail
R=/tmp/g2b_mongo_ro_run_v5_1_7.sh
C=/home/omnia/.local/share/fnm/node-versions/v26.14.0/installation/lib/node_modules/@railway/cli/bin/railway
echo "=== HASHES ==="
sha256sum "$R" "$C"
for f in \
  /tmp/g2b_mongo_ro_run_v5_1_4.sh \
  /tmp/g2b_mongo_ro_run_v5_1_5.sh \
  /tmp/g2b_mongo_ro_run_v5_1_6.sh \
  /tmp/g2b_mongo_ro_run_v5_1_7.sh \
  /tmp/g2b_mongo_ro_rail_cli_resolve_v5_1_7.py \
  /tmp/g2b_mongo_ro_live_exec_lib_v5_1_7.py \
  /tmp/g2b_mongo_ro_identity_assert_v4.py
do
  if [[ -f "$f" ]]; then sha256sum "$f"; else echo "MISSING $f"; fi
done
echo "=== PERMS ==="
ls -la "$R" "$C"
echo "=== RAILWAY CONNECT HELP ==="
"$C" connect --help 2>&1 || true
echo "=== RAILWAY HELP (top) ==="
"$C" --help 2>&1 | head -80 || true
echo "=== WHICH MONGOSH ==="
command -v mongosh || echo "mongosh_absent"
