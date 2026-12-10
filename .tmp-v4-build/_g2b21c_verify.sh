#!/usr/bin/env bash
set -eu
echo "=== HASH INDEPENDENT ==="
sha256sum \
  /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_g2b21_remote_tunnel_diag.py \
  /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_g2b21_remote_tunnel_diag.PRE-G2B21B.py \
  /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/g2b_mongo_ro_validate_g2b21b.py \
  /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/g2b21b_suite_results.tsv \
  /tmp/g2b_mongo_ro_run_v5_1_8.sh \
  /tmp/g2b_mongo_ro_tunnel_lib_v5_1_8.py
echo "=== TSV COUNT ==="
awk -F'\t' 'NR>1{t++; if($2==1)p++; else f++} END{printf "total=%s pass=%s fail=%s\n", t,p,f}' \
  /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/g2b21b_suite_results.tsv
echo "=== RE-RUN OFFLINE SUITE ==="
python3 /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/g2b_mongo_ro_validate_g2b21b.py
echo EXIT=$?
