#!/usr/bin/env bash
set -euo pipefail
for f in /tmp/g2b_mongo_ro_run_v4.sh /tmp/g2b_mongo_ro_local_tests_v4.sh /tmp/g2b_mongo_ro_scrub_v4.py /tmp/g2b_mongo_ro_identity_assert_v4.py /tmp/g2b_mongo_ro_agg_static_check_v4.py /tmp/g2b_v4_make_fixtures.py /tmp/g2b_mongo_ro_agg_v4.js /tmp/g2b_mongo_ro_stdin_probe_v4.js; do
  sed -i 's/\r$//' "$f"
done
chmod +x /tmp/g2b_mongo_ro_run_v4.sh /tmp/g2b_mongo_ro_local_tests_v4.sh
python3 /tmp/g2b_v4_make_fixtures.py
# restore baseline_before if wiped
if [[ ! -f /tmp/g2b-mongo-v4/baseline_before.txt ]]; then
  sha256sum /tmp/g2b_mongo_ro_run_v2.sh /tmp/g2b_mongo_ro_identity_assert.py /tmp/g2b_mongo_ro_scrub.py /tmp/g2b_mongo_ro_local_tests.sh /tmp/g2b_mongo_ro_agg.js /tmp/g2b_mongo_ro_run_v3.sh /tmp/g2b_mongo_ro_identity_assert_v3.py /tmp/g2b_mongo_ro_scrub_v3.py /tmp/g2b_mongo_ro_agg_v3.js /tmp/g2b_mongo_ro_local_tests_v3.sh /tmp/g2b_mongo_ro_agg_static_check_v3.py /tmp/g2b_mongo_ro_stdin_probe_v3.js /tmp/g2b_v3_make_fixtures.py /tmp/g2b-mongo-v3/suite_transcript.txt /tmp/g2b-mongo-v3/suite_results.tsv /tmp/g2b-mongo-v3/suite_summary.txt > /tmp/g2b-mongo-v4/baseline_before.txt
fi
set +e
bash /tmp/g2b_mongo_ro_local_tests_v4.sh
rc=$?
set -e
echo "EXIT:$rc"
echo "---SUMMARY---"
cat /tmp/g2b-mongo-v4/suite_summary.txt || true
echo "---FAILS---"
awk -F'\t' '$2=="FAIL"{print}' /tmp/g2b-mongo-v4/suite_results.tsv || true
echo "---TSV---"
cat /tmp/g2b-mongo-v4/suite_results.tsv || true
exit "$rc"
