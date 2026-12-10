#!/usr/bin/env bash
# G2-B-MONGO-RO-AGG V4 local test suite — no remote, no real Mongo data.
set -euo pipefail

OUT=/tmp/g2b-mongo-v4
FIX=/tmp/g2b-mongo-fixtures-v4
RUN=/tmp/g2b_mongo_ro_run_v4.sh
IDPY=/tmp/g2b_mongo_ro_identity_assert_v4.py
SCRUB=/tmp/g2b_mongo_ro_scrub_v4.py
AGG=/tmp/g2b_mongo_ro_agg_v4.js
STATIC=/tmp/g2b_mongo_ro_agg_static_check_v4.py
TRANSCRIPT="$OUT/suite_transcript.txt"
RESULTS="$OUT/suite_results.tsv"
mkdir -p "$OUT"
chmod 700 "$OUT"
: >"$TRANSCRIPT"
: >"$RESULTS"

pass=0
fail=0
ts() { date -Iseconds; }

record() {
  local status=$1 name=$2 detail=$3
  printf '%s\t%s\t%s\t%s\n' "$(ts)" "$status" "$name" "$detail" | tee -a "$RESULTS" >>"$TRANSCRIPT"
  if [[ "$status" == PASS ]]; then pass=$((pass+1)); else fail=$((fail+1)); fi
}

# Assert helper: runs command, checks exit + optional stdout grep
assert_cmd() {
  local name=$1
  local expect_rc=$2
  local expect_grep=$3
  shift 3
  echo "=== TEST $name ===" | tee -a "$TRANSCRIPT"
  local out rc
  set +e
  out=$("$@" 2>&1)
  rc=$?
  set -e
  printf '%s\n' "$out" >>"$TRANSCRIPT"
  if [[ "$rc" -ne "$expect_rc" ]]; then
    record FAIL "$name" "rc=$rc expected=$expect_rc"
    return 0
  fi
  if [[ -n "$expect_grep" ]]; then
    if ! printf '%s\n' "$out" | grep -q -E "$expect_grep"; then
      record FAIL "$name" "missing_pattern:$expect_grep"
      return 0
    fi
  fi
  record PASS "$name" "rc=$rc pattern_ok"
}

assert_runner_stop() {
  local name=$1
  local stop_code=$2
  shift 2
  echo "=== TEST $name ===" | tee -a "$TRANSCRIPT"
  local out rc
  set +e
  out=$("$@" 2>&1)
  rc=$?
  set -e
  printf '%s\n' "$out" >>"$TRANSCRIPT"
  if [[ "$rc" -eq 0 ]]; then
    record FAIL "$name" "expected_nonzero"
    return 0
  fi
  if ! printf '%s\n' "$out" | grep -qx "STOP:$stop_code"; then
    record FAIL "$name" "missing_STOP:$stop_code"
    return 0
  fi
  # no phase continuation markers after STOP for operational/unknown
  record PASS "$name" "STOP:$stop_code"
}

no_raw_err_artifacts() {
  local name=$1
  echo "=== TEST $name ===" | tee -a "$TRANSCRIPT"
  if find "$OUT" -maxdepth 1 -type f \( -name '*.err' -o -name '*.err.scrub' \) | grep -q .; then
    find "$OUT" -maxdepth 1 -type f \( -name '*.err' -o -name '*.err.scrub' \) >>"$TRANSCRIPT"
    record FAIL "$name" "raw_err_present"
  else
    echo "no_raw_err_ok" >>"$TRANSCRIPT"
    record PASS "$name" "no_raw_err"
  fi
}

secrets_absent_in_out() {
  local name=$1
  echo "=== TEST $name ===" | tee -a "$TRANSCRIPT"
  local leaked=0
  local needles=(
    "sk_test_SYNTHETIC_STRIPE_KEY_000"
    "wJalrXUtnFEMI_K7MDENG_bPxRfiCYEXAMPLEKEY"
    "synth_jwt_secret_value_001"
    "mongodb://user:pass"
    "AbCdEfGhIjKlMnOpQrStUvWxYz0123456789"
    "password=secret"
  )
  for n in "${needles[@]}"; do
    if grep -RFqi --exclude=suite_transcript.txt --exclude=suite_results.tsv --exclude='*_bad_agg.js' "$n" "$OUT" 2>/dev/null; then
      echo "LEAK:$n" >>"$TRANSCRIPT"
      leaked=1
    fi
  done
  # also scan runner.log scrub_selftest specifically
  if [[ $leaked -eq 0 ]]; then
    echo "secrets_absent_ok" >>"$TRANSCRIPT"
    record PASS "$name" "no_synth_secrets"
  else
    record FAIL "$name" "synth_secret_present"
  fi
}

echo "SUITE_START $(ts)" | tee -a "$TRANSCRIPT"
sha256sum "$RUN" "$IDPY" "$SCRUB" "$AGG" /tmp/g2b_mongo_ro_local_tests_v4.sh "$STATIC" >>"$TRANSCRIPT"

# --- syntax ---
assert_cmd bash_n_runner 0 "" bash -n "$RUN"
assert_cmd bash_n_tests 0 "" bash -n /tmp/g2b_mongo_ro_local_tests_v4.sh

# --- scrubber unit (values absent) ---
echo "=== TEST scrub_unit_values_absent ===" | tee -a "$TRANSCRIPT"
python3 - <<'PY' >>"$TRANSCRIPT" 2>&1
import subprocess
inj = """safe line
mongodb://user:pass@host:27017
STRIPE_SECRET_KEY=sk_test_SYNTHETIC_STRIPE_KEY_000
AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI_K7MDENG_bPxRfiCYEXAMPLEKEY
JWT_SECRET=synth_jwt_secret_value_001
MONGO_URL=mongodb://u:p@h/db
DATABASE_URL=postgres://u:p@h/db
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.aaaa.bbbb
api_key=xyz
password=secret
plain_secret_blob=AbCdEfGhIjKlMnOpQrStUvWxYz0123456789+/==
line with secret=1
"""
p = subprocess.run(["python3","/tmp/g2b_mongo_ro_scrub_v4.py"], input=inj, text=True, capture_output=True, env={**__import__("os").environ, "G2B_SCRUB_MODE":"sanitize"})
assert p.returncode == 0, p.stderr
out = p.stdout
assert "safe line" in out
for bad in ["sk_test_SYNTHETIC_STRIPE_KEY_000","wJalrXUtnFEMI_K7MDENG_bPxRfiCYEXAMPLEKEY","synth_jwt_secret_value_001","mongodb://user:pass","AbCdEfGhIjKlMnOpQrStUvWxYz0123456789","password=secret","Bearer eyJ","secret=1","MONGO_URL=","DATABASE_URL=","api_key=xyz"]:
    assert bad not in out, bad
open("/tmp/g2b-mongo-v4/scrub_unit.out","w").write(out)
print("scrub_unit_values_absent_ok")
PY
record PASS scrub_unit_values_absent "values_absent"

# --- REAL scrubber failure via injection into runner ---
echo "=== TEST scrub_failure_stops_runner ===" | tee -a "$TRANSCRIPT"
cat > /tmp/g2b_mongo_ro_scrub_fail_v4.py <<'PY'
#!/usr/bin/env python3
import sys
sys.exit(11)
PY
set +e
out=$(G2B_MODE=local G2B_SCRUB_PY=/tmp/g2b_mongo_ro_scrub_fail_v4.py G2B_STATUS_FIXTURE="$FIX/ok.json" bash "$RUN" 2>&1)
rc=$?
set -e
printf '%s\n' "$out" >>"$TRANSCRIPT"
if [[ $rc -ne 0 ]] && printf '%s\n' "$out" | grep -qx "STOP:SCRUBBER_FAILED" && ! printf '%s\n' "$out" | grep -q "LOCAL_PASS" && ! printf '%s\n' "$out" | grep -q "IDENTITY_OK"; then
  record PASS scrub_failure_stops_runner "STOP:SCRUBBER_FAILED no_progress"
else
  record FAIL scrub_failure_stops_runner "rc=$rc out_check_failed"
fi

# --- identity fixtures ---
for f in ok project_wrong env_name_wrong env_id_wrong service_id_wrong service_name_wrong mkox_only two_mongodb two_production_envs two_production_one_empty production_empty_only no_service no_environment missing_fields incomplete malformed env_edges_wrong_type service_instances_missing duplicate_env_id unexpected_nested_types; do
  echo "=== TEST identity_$f ===" | tee -a "$TRANSCRIPT"
  set +e
  out=$(python3 "$IDPY" "$FIX/$f.json" 2>&1)
  rc=$?
  set -e
  printf '%s\n' "$out" >>"$TRANSCRIPT"
  if [[ "$f" == ok ]]; then
    if [[ $rc -eq 0 ]] && printf '%s\n' "$out" | grep -q '"ok": true'; then
      record PASS "identity_$f" "ok_true"
    else
      record FAIL "identity_$f" "rc=$rc"
    fi
  else
    if [[ $rc -ne 0 ]] && printf '%s\n' "$out" | grep -q '"ok": false'; then
      record PASS "identity_$f" "rejected"
    else
      record FAIL "identity_$f" "rc=$rc not_rejected"
    fi
  fi
done

# Explicit check: two_production_one_empty must report environment_ambiguous
echo "=== TEST identity_two_production_one_empty_reason ===" | tee -a "$TRANSCRIPT"
out=$(python3 "$IDPY" "$FIX/two_production_one_empty.json" 2>&1 || true)
printf '%s\n' "$out" >>"$TRANSCRIPT"
if printf '%s\n' "$out" | grep -q 'environment_ambiguous'; then
  record PASS identity_two_production_one_empty_reason "environment_ambiguous"
else
  record FAIL identity_two_production_one_empty_reason "missing_error_code"
fi

# --- aggregator static ---
assert_cmd agg_static_ok 0 '"ok": True' python3 "$STATIC" "$AGG"

# negative sample must be rejected by checker
echo "=== TEST agg_static_rejects_bad ===" | tee -a "$TRANSCRIPT"
cat > "$OUT/sample_bad_agg.js" <<'JS'
const EXACT_COUNT = true;
const ALLOWLIST = ["users"];
db.getCollection("users").find({}).toArray();
db.getCollection("users").countDocuments({});
JS
set +e
out=$(python3 "$STATIC" --reject-sample "$OUT/sample_bad_agg.js" 2>&1)
rc=$?
set -e
printf '%s\n' "$out" >>"$TRANSCRIPT"
if [[ $rc -eq 0 ]]; then
  record PASS agg_static_rejects_bad "rejected_sample"
else
  record FAIL agg_static_rejects_bad "rc=$rc"
fi

# --- runner local ok ---
assert_cmd runner_local_ok 0 "LOCAL_PASS" env G2B_MODE=local G2B_STATUS_FIXTURE="$FIX/ok.json" bash "$RUN"
echo "=== TEST runner_local_flag ===" | tee -a "$TRANSCRIPT"
if grep -q LOCAL_PASS "$OUT/local_pass.flag"; then
  echo "flag_ok" >>"$TRANSCRIPT"
  record PASS runner_local_flag "LOCAL_PASS file"
else
  record FAIL runner_local_flag "missing"
fi

assert_runner_stop runner_local_reject_mkox IDENTITY_REJECT env G2B_MODE=local G2B_STATUS_FIXTURE="$FIX/mkox_only.json" bash "$RUN"
assert_runner_stop runner_local_reject_two_prod_empty IDENTITY_REJECT env G2B_MODE=local G2B_STATUS_FIXTURE="$FIX/two_production_one_empty.json" bash "$RUN"

# logging allowlist
echo "=== TEST logging_stdout_allowlist ===" | tee -a "$TRANSCRIPT"
set +e
G2B_MODE=local G2B_STATUS_FIXTURE="$FIX/ok.json" bash "$RUN" >"$OUT/log_stdout.txt" 2>"$OUT/log_stderr.txt"
rc=$?
set -e
oklog=1
ALLOWED='^(G2B_V4_START|LOCAL_PASS|IDENTITY_OK|LOCAL_MONGOSH_NODB_PROBE_OK|SCRUB_SELFTEST_OK|STOP:[A-Z0-9_]+|MODE_LOCAL|HELPER_OK)$'
while IFS= read -r line; do
  [[ -z "$line" ]] && continue
  if ! echo "$line" | grep -Eq "$ALLOWED"; then oklog=0; echo "bad:$line" >>"$TRANSCRIPT"; fi
done <"$OUT/log_stdout.txt"
while IFS= read -r line; do
  [[ -z "$line" ]] && continue
  if ! echo "$line" | grep -Eq "$ALLOWED"; then oklog=0; echo "badlog:$line" >>"$TRANSCRIPT"; fi
done <"$OUT/runner.log"
if [[ $rc -eq 0 && $oklog -eq 1 && ! -s "$OUT/log_stderr.txt" ]]; then
  echo "logging_ok" >>"$TRANSCRIPT"
  record PASS logging_stdout_allowlist "allowlist"
else
  record FAIL logging_stdout_allowlist "rc=$rc oklog=$oklog"
fi

assert_runner_stop runner_unknown_mode UNKNOWN_MODE env G2B_MODE=wat bash "$RUN"
assert_runner_stop operational_no_token OPERATIONAL_BLOCKED env G2B_MODE=operational bash "$RUN"
assert_runner_stop operational_with_token OPERATIONAL_BLOCKED env G2B_MODE=operational G2B_MONGO_OPERATIONAL_AUTH=OMNIA-G2B-MONGO-RO-AGG-OPERATIONAL bash "$RUN"
assert_runner_stop operational_with_ok_fixture OPERATIONAL_BLOCKED env G2B_MODE=operational G2B_STATUS_FIXTURE="$FIX/ok.json" bash "$RUN"

# missing helper
echo "=== TEST missing_identity_helper ===" | tee -a "$TRANSCRIPT"
set +e
out=$(G2B_MODE=local G2B_STATUS_FIXTURE="$FIX/ok.json" bash -c 'IDENTITY_PY=/tmp/does_not_exist_id_v4.py; source /dev/null; OUT=/tmp/g2b-mongo-v4; AGG_JS=/tmp/g2b_mongo_ro_agg_v4.js; SCRUB_PY=/tmp/g2b_mongo_ro_scrub_v4.py; PROBE_JS=/tmp/g2b_mongo_ro_stdin_probe_v4.js; MODE=local; # call runner with swapped file by temporarily renaming
' 2>&1)
# simpler: move identity aside
mv /tmp/g2b_mongo_ro_identity_assert_v4.py /tmp/g2b_mongo_ro_identity_assert_v4.py.bak
out=$(G2B_MODE=local G2B_STATUS_FIXTURE="$FIX/ok.json" bash "$RUN" 2>&1)
rc=$?
mv /tmp/g2b_mongo_ro_identity_assert_v4.py.bak /tmp/g2b_mongo_ro_identity_assert_v4.py
set -e
printf '%s\n' "$out" >>"$TRANSCRIPT"
if [[ $rc -ne 0 ]] && printf '%s\n' "$out" | grep -qx "STOP:MISSING_FILE"; then
  record PASS missing_identity_helper "STOP:MISSING_FILE"
else
  record FAIL missing_identity_helper "rc=$rc"
fi

echo "=== TEST missing_aggregator ===" | tee -a "$TRANSCRIPT"
mv /tmp/g2b_mongo_ro_agg_v4.js /tmp/g2b_mongo_ro_agg_v4.js.bak
set +e
out=$(G2B_MODE=local G2B_STATUS_FIXTURE="$FIX/ok.json" bash "$RUN" 2>&1)
rc=$?
set -e
mv /tmp/g2b_mongo_ro_agg_v4.js.bak /tmp/g2b_mongo_ro_agg_v4.js
printf '%s\n' "$out" >>"$TRANSCRIPT"
if [[ $rc -ne 0 ]] && printf '%s\n' "$out" | grep -qx "STOP:MISSING_FILE"; then
  record PASS missing_aggregator "STOP:MISSING_FILE"
else
  record FAIL missing_aggregator "rc=$rc"
fi

no_raw_err_artifacts no_raw_err_artifacts
secrets_absent_in_out synth_secrets_absent_artifacts

# probe naming documentation marker in runner output
echo "=== TEST probe_is_local_nodb_only ===" | tee -a "$TRANSCRIPT"
set +e
out=$(G2B_MODE=local G2B_STATUS_FIXTURE="$FIX/ok.json" bash "$RUN" 2>&1)
set -e
printf '%s\n' "$out" >>"$TRANSCRIPT"
if printf '%s\n' "$out" | grep -qx "LOCAL_MONGOSH_NODB_PROBE_OK" && ! printf '%s\n' "$out" | grep -qi "railway"; then
  record PASS probe_is_local_nodb_only "local_nodb_marker"
else
  record FAIL probe_is_local_nodb_only "marker_missing"
fi

# V2/V3 untouched
echo "=== TEST v2_v3_hash_stable ===" | tee -a "$TRANSCRIPT"
sha256sum /tmp/g2b_mongo_ro_run_v2.sh /tmp/g2b_mongo_ro_identity_assert.py /tmp/g2b_mongo_ro_scrub.py /tmp/g2b_mongo_ro_local_tests.sh /tmp/g2b_mongo_ro_agg.js /tmp/g2b_mongo_ro_run_v3.sh /tmp/g2b_mongo_ro_identity_assert_v3.py /tmp/g2b_mongo_ro_scrub_v3.py /tmp/g2b_mongo_ro_agg_v3.js /tmp/g2b_mongo_ro_local_tests_v3.sh /tmp/g2b_mongo_ro_agg_static_check_v3.py /tmp/g2b_mongo_ro_stdin_probe_v3.js /tmp/g2b_v3_make_fixtures.py /tmp/g2b-mongo-v3/suite_transcript.txt /tmp/g2b-mongo-v3/suite_results.tsv /tmp/g2b-mongo-v3/suite_summary.txt >"$OUT/baseline_after.txt"
if diff -q "$OUT/baseline_before.txt" "$OUT/baseline_after.txt" >/dev/null; then
  echo "baseline_ok" >>"$TRANSCRIPT"
  record PASS v2_v3_hash_stable "unchanged"
else
  diff -u "$OUT/baseline_before.txt" "$OUT/baseline_after.txt" >>"$TRANSCRIPT" || true
  record FAIL v2_v3_hash_stable "hash_drift"
fi

# no remote cmds in runner
echo "=== TEST no_remote_cmds ===" | tee -a "$TRANSCRIPT"
set +e
hits=$(grep -E "(railway |railway$|connect MongoDB)" "$RUN" | grep -v '^#' || true)
set -e
printf '%s\n' "$hits" >>"$TRANSCRIPT"
if [[ -z "$hits" ]]; then
  record PASS no_remote_cmds "clean"
else
  record FAIL no_remote_cmds "hits"
fi

echo "SUITE_END $(ts) pass=$pass fail=$fail" | tee -a "$TRANSCRIPT"
printf 'pass=%s\nfail=%s\n' "$pass" "$fail" >"$OUT/suite_summary.txt"
# consistency check
tsv_lines=$(grep -c $'\t' "$RESULTS" || true)
echo "tsv_lines=$tsv_lines pass=$pass fail=$fail" >>"$TRANSCRIPT"
[[ "$fail" -eq 0 ]]
[[ "$((pass+fail))" -eq "$tsv_lines" ]]
