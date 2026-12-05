#!/usr/bin/env bash
# G2B-21 precheck — integrity only, no railway network yet.
set -eu
R=/tmp/g2b_mongo_ro_run_v5_1_8.sh
T=/tmp/g2b_mongo_ro_tunnel_lib_v5_1_8.py
L=/tmp/g2b_mongo_ro_live_exec_lib_v5_1_8.py
C=/home/omnia/.local/share/fnm/node-versions/v26.14.0/installation/lib/node_modules/@railway/cli/bin/railway
EXPECT_R=6047fe3244f2f036d634438833b0be33413fffebd1c571a57c6fbd0c2cdd7b54
EXPECT_T=9a0ce3c84f0370619925c460973a1b244df190799a9ad64a7e237eae54d0432b
EXPECT_C=78023dc6b11713bd356b09bef2f941a1b43603d55c24da72c73c756af847bf2b
echo "=== HASH ==="
sha256sum "$R" "$T" "$L" "$C"
HR=$(sha256sum "$R" | awk '{print $1}')
HT=$(sha256sum "$T" | awk '{print $1}')
HC=$(sha256sum "$C" | awk '{print $1}')
[[ "$HR" == "$EXPECT_R" ]] && echo RUNNER_OK || echo RUNNER_MISMATCH
[[ "$HT" == "$EXPECT_T" ]] && echo TUNNEL_LIB_OK || echo TUNNEL_LIB_MISMATCH
[[ "$HC" == "$EXPECT_C" ]] && echo CLI_OK || echo CLI_MISMATCH
echo "=== PREFLIGHT SSH (local lib) ==="
python3 "$T" preflight
echo "=== PLAN ==="
python3 "$T" plan --railway-bin "$C" --port 27118
