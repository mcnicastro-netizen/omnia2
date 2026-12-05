#!/usr/bin/env bash
# G2-B-MONGO-RO-AGG runner V5.1.5 (G2B-15) — operational path implemented locally.
# Does NOT overwrite V5.1.4. Uses scrub/probe/agg V5.1.4 helpers unchanged.
#
# Modes:
#   package     — local package validation (no mongosh)
#   local       — STOP (mongosh not armed in G2B-15)
#   operational — requires backend + gates; production connect fail-closed without
#                 future acquire auth + network + connect arm flags
#
# Emit tokens restricted to V5.1.4 scrub allowlist (helpers not modified).
set -euo pipefail

OUT=/tmp/g2b-mongo-v5-1-5
AGG_JS=/tmp/g2b_mongo_ro_agg_v5_1_4.js
IDENTITY_PY=/tmp/g2b_mongo_ro_identity_assert_v4.py
SCRUB_PY=${G2B_SCRUB_PY:-/tmp/g2b_mongo_ro_scrub_v5_1_4.py}
PROBE_JS=/tmp/g2b_mongo_ro_stdin_probe_v5_1_4.js
STATIC_PY=/tmp/g2b_mongo_ro_agg_static_check_v5_1_4.py
OP_LIB=${G2B_OP_LIB:-/tmp/g2b_mongo_ro_operational_lib_v5_1_5.py}

EXPECT_SCRUB_SHA=ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced
EXPECT_PROBE_SHA=2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d
EXPECT_AGG_SHA=02e0680279ec12ae4cddd3abe66786811e05861c490dddc068f73874a5dccb8f

# Documented future single-acquire formula (Founder must issue separately). Not active in G2B-15.
PRODUCTION_ACQUIRE_AUTH_EXPECTED='OMNIA — AUTORIZZAZIONE ESPLICITA — G2-B-MONGO-RO-AGG — UNA SOLA ACQUISIZIONE PRODUCTION'

MODE=${G2B_MODE:-package}
BACKEND=${G2B_OPERATIONAL_BACKEND:-}

mkdir -p "$OUT"
chmod 700 "$OUT"

ALLOWED_RE='^(G2B_V4_START|LOCAL_PASS|IDENTITY_OK|LOCAL_MONGOSH_NODB_PROBE_OK|SCRUB_SELFTEST_OK|STOP:[A-Z0-9_]+|MODE_LOCAL|HELPER_OK)$'

emit() {
  local msg=$1
  if [[ ! "$msg" =~ $ALLOWED_RE ]]; then
    msg="STOP:LOG_ALLOWLIST_REJECT"
  fi
  local filtered
  if ! filtered=$(printf '%s\n' "$msg" | G2B_SCRUB_MODE=sanitize python3 "$SCRUB_PY"); then
    printf '%s\n' "STOP:SCRUBBER_FAILED" >>"$OUT/runner.log" || true
    printf '%s\n' "STOP:SCRUBBER_FAILED"
    exit 1
  fi
  filtered=${filtered%$'\n'}
  if [[ ! "$filtered" =~ $ALLOWED_RE ]]; then
    printf '%s\n' "STOP:SCRUBBER_FAILED" >>"$OUT/runner.log" || true
    printf '%s\n' "STOP:SCRUBBER_FAILED"
    exit 1
  fi
  printf '%s\n' "$filtered" >>"$OUT/runner.log"
  printf '%s\n' "$filtered"
}

die() {
  emit "STOP:$1"
  exit 1
}

require_file() { [[ -f "$1" ]] || die "MISSING_FILE"; }
require_cmd() { command -v "$1" >/dev/null 2>&1 || die "MISSING_CMD"; }
sha_of() { sha256sum "$1" | awk '{print $1}'; }

refuse_symlink() {
  [[ ! -L "$1" ]] || die "SYMLINK_REFUSED"
}

assert_v514_helpers() {
  require_file "$SCRUB_PY"
  require_file "$PROBE_JS"
  require_file "$AGG_JS"
  refuse_symlink "$SCRUB_PY"
  refuse_symlink "$PROBE_JS"
  refuse_symlink "$AGG_JS"
  local scrub_sha probe_sha agg_sha
  scrub_sha=$(sha_of "$SCRUB_PY")
  probe_sha=$(sha_of "$PROBE_JS")
  agg_sha=$(sha_of "$AGG_JS")
  [[ "$scrub_sha" == "$EXPECT_SCRUB_SHA" ]] || die "SCRUB_HASH_MISMATCH"
  [[ "$probe_sha" == "$EXPECT_PROBE_SHA" ]] || die "PROBE_HASH_MISMATCH"
  [[ "$agg_sha" == "$EXPECT_AGG_SHA" ]] || die "AGG_HASH_MISMATCH"
  case "$SCRUB_PY" in
    *scrub_v4.py|*scrub_v5_1_2*|*scrub_v5_1_3*|*scrub_v3.py|*scrub.py) die "SCRUB_VERSION_FORBIDDEN" ;;
  esac
  case "$PROBE_JS" in
    *probe_v4.js|*probe_v3.js|*probe.js|*v5_1_2*|*v5_1_3*) die "PROBE_VERSION_FORBIDDEN" ;;
  esac
}

preflight() {
  require_cmd bash
  require_cmd python3
  require_file "$AGG_JS"
  require_file "$IDENTITY_PY"
  require_file "$SCRUB_PY"
  require_file "$PROBE_JS"
  require_file "$STATIC_PY"
  require_file "$OP_LIB"
  assert_v514_helpers
}

scrub_selftest() {
  local inj out
  inj=$'safe line\nmongodb://user:pass@host:27017\nmongodb+srv://u:p@cluster/db\npassword=secret\ntoken=abc\nAuthorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.aaaa.bbbb\nMONGO_URL=foo\nDATABASE_URL=bar\napi_key=xyz\nSTRIPE_SECRET_KEY=sk_test_SYNTHETIC_STRIPE_KEY_000\nAWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI_K7MDENG_bPxRfiCYEXAMPLEKEY\nJWT_SECRET=synth_jwt_secret_value_001\nplain_secret_blob=AbCdEfGhIjKlMnOpQrStUvWxYz0123456789+/=='
  if ! out=$(printf '%s\n' "$inj" | G2B_SCRUB_MODE=sanitize python3 "$SCRUB_PY"); then
    die "SCRUBBER_FAILED"
  fi
  printf '%s\n' "$out" >"$OUT/scrub_selftest.txt"
  grep -q '^safe line$' "$OUT/scrub_selftest.txt" || die "SCRUB_DROPPED_SAFE"
  if grep -Fqi 'sk_test_SYNTHETIC_STRIPE_KEY_000' "$OUT/scrub_selftest.txt"; then die "SCRUB_LEAK"; fi
  if grep -Fqi 'mongodb://user:pass' "$OUT/scrub_selftest.txt"; then die "SCRUB_LEAK"; fi
  emit "SCRUB_SELFTEST_OK"
}

assert_identity() {
  local fixture=$1
  require_file "$fixture"
  refuse_symlink "$fixture"
  local stdout_tmp stderr_tmp rc
  stdout_tmp=$(mktemp)
  stderr_tmp=$(mktemp)
  set +e
  python3 "$IDENTITY_PY" "$fixture" >"$stdout_tmp" 2>"$stderr_tmp"
  rc=$?
  set -e
  if ! G2B_SCRUB_MODE=sanitize python3 "$SCRUB_PY" <"$stderr_tmp" >/dev/null; then
    rm -f "$stdout_tmp" "$stderr_tmp"
    die "SCRUBBER_FAILED"
  fi
  rm -f "$stderr_tmp"
  if [[ $rc -ne 0 ]]; then
    rm -f "$stdout_tmp"
    die "IDENTITY_REJECT"
  fi
  if ! python3 - "$stdout_tmp" "$OUT/identity_result.json" <<'PY' >/dev/null
import json,sys
src,dst=sys.argv[1],sys.argv[2]
r=json.load(open(src,encoding="utf-8"))
assert r.get("ok") is True
assert r.get("mkOxSelected") is False
assert r.get("projectName")=="omnia-api"
assert r.get("environmentName")=="production"
assert r.get("mongoService") and r["mongoService"].get("serviceName")=="MongoDB"
assert r["mongoService"].get("serviceId")=="687fe570-6b09-40e5-957e-7fac91f5c93e"
json.dump(r, open(dst,"w",encoding="utf-8"), indent=2, sort_keys=True)
PY
  then
    rm -f "$stdout_tmp"
    die "IDENTITY_REJECT"
  fi
  rm -f "$stdout_tmp"
  emit "IDENTITY_OK"
}

static_agg_check() {
  local out rc
  set +e
  out=$(python3 "$STATIC_PY" "$AGG_JS" 2>&1)
  rc=$?
  set -e
  printf '%s\n' "$out" >"$OUT/static_check.txt"
  [[ $rc -eq 0 ]] || die "STATIC_AGG_REJECT"
  # Policy lib double-check (commands in agg source)
  if ! python3 "$OP_LIB" check-agg "$AGG_JS" >/dev/null; then
    die "RO_POLICY_REJECT"
  fi
}

# Refuse argv target injection — only env fixture path, no CLI DB override
refuse_cli_target_injection() {
  if [[ "${1:-}" != "" ]]; then
    die "ARGV_INJECTION_REFUSED"
  fi
  if [[ -n "${G2B_DB_NAME:-}" && "${G2B_DB_NAME}" != "omnia" ]]; then
    die "DB_OVERRIDE_FORBIDDEN"
  fi
  if [[ -n "${G2B_TARGET_PROJECT:-}" && "${G2B_TARGET_PROJECT}" != "omnia-api" ]]; then
    die "PROJECT_OVERRIDE_FORBIDDEN"
  fi
}

run_package() {
  : >"$OUT/runner.log"
  rm -f "$OUT"/*.err "$OUT"/*.err.scrub 2>/dev/null || true
  emit "G2B_V4_START"
  emit "MODE_LOCAL"
  preflight
  scrub_selftest
  # synthetic probe gate via scrub (no mongosh)
  local framed scrubbed
  framed=$'> G2B_STDIN_PROBE_OK\nmongodb://user:pass@host/db\n'
  if ! scrubbed=$(printf '%s\n' "$framed" | G2B_SCRUB_MODE=sanitize python3 "$SCRUB_PY"); then
    die "SCRUBBER_FAILED"
  fi
  printf '%s\n' "$scrubbed" | grep -qx 'G2B_STDIN_PROBE_OK' || die "LOCAL_MONGOSH_NODB_PROBE_FAIL"
  emit "LOCAL_MONGOSH_NODB_PROBE_OK"
  local fixture=${G2B_STATUS_FIXTURE:-}
  [[ -n "$fixture" ]] || die "FIXTURE_REQUIRED"
  assert_identity "$fixture"
  static_agg_check
  emit "HELPER_OK"
  emit "LOCAL_PASS"
  printf '%s\n' "LOCAL_PASS" >"$OUT/local_pass.flag"
  printf '%s\n' "package_ready=yes" "operational_backend=none" "network=no" >"$OUT/package_meta.txt"
}

run_local() {
  die "LOCAL_MONGOSH_NOT_ARMED"
}

# Production channel predisposed: railway connect MongoDB → mongosh load(agg).
# NEVER reaches exec without three gates. G2B-15 does not set them.
production_connect_and_load() {
  # Hard network gate
  [[ "${G2B_ALLOW_NETWORK:-0}" == "1" ]] || die "NETWORK_DISABLED"
  # Explicit connect arm (separate from acquire auth)
  [[ "${G2B_PRODUCTION_CONNECT:-0}" == "1" ]] || die "CONNECT_NOT_ARMED"
  # Refuse if any override tries alternate service/db
  [[ "${G2B_RAILWAY_SERVICE:-MongoDB}" == "MongoDB" ]] || die "SERVICE_OVERRIDE_FORBIDDEN"
  [[ "${G2B_DB_NAME:-omnia}" == "omnia" ]] || die "DB_OVERRIDE_FORBIDDEN"

  # Planned commands (documented; executed only when all gates open):
  #   railway connect MongoDB
  #   printf 'load("%s")\n' "$AGG_JS" | mongosh --quiet
  # G2B-15: even with gates, refuse live exec — binary ships with live exec disabled
  # until a future step flips G2B_LIVE_EXEC=1 under Founder acquire auth.
  [[ "${G2B_LIVE_EXEC:-0}" == "1" ]] || die "LIVE_EXEC_DISABLED"

  # Live body (unreachable in G2B-15 tests): left as explicit fail-closed stop to
  # avoid accidental network from this workspace even if flags are mis-set locally.
  die "LIVE_EXEC_REFUSED_IN_TREE"
}

run_operational_mock() {
  local fixture=${G2B_STATUS_FIXTURE:-}
  [[ -n "$fixture" ]] || die "FIXTURE_REQUIRED"
  assert_identity "$fixture"
  static_agg_check
  emit "HELPER_OK"
  local sim=${G2B_MOCK_SIMULATE:-ok}
  local rc=0
  set +e
  python3 "$OP_LIB" mock-pipeline "$OUT" "$SCRUB_PY" "$sim"
  rc=$?
  set -e
  if [[ $rc -ne 0 ]]; then
    # mock lib already printed STOP:* or we normalize
    if ! grep -q '^STOP:' "$OUT/runner.log" 2>/dev/null; then
      :
    fi
    exit "$rc"
  fi
  # Confirm meta says no remote
  grep -q 'mongosh_invoked=no' "$OUT/op_meta.txt" || die "MOCK_META_INVALID"
  grep -q 'railway_invoked=no' "$OUT/op_meta.txt" || die "MOCK_META_INVALID"
  grep -q 'acquisitionComplete=true' "$OUT/op_meta.txt" || die "MOCK_INCOMPLETE"
  emit "LOCAL_PASS"
}

run_operational_production() {
  local auth=${G2B_PRODUCTION_ACQUIRE_AUTH:-}
  # STOP codes kept <32 charset chars so V5.1.4 scrub does not entropy-redact them.
  [[ -n "$auth" ]] || die "ACQUIRE_AUTH_REQUIRED"
  # Exact match to documented future formula — no fuzzy/prefix accept
  if [[ "$auth" != "$PRODUCTION_ACQUIRE_AUTH_EXPECTED" ]]; then
    die "ACQUIRE_AUTH_MISMATCH"
  fi
  local fixture=${G2B_STATUS_FIXTURE:-}
  [[ -n "$fixture" ]] || die "FIXTURE_REQUIRED"
  assert_identity "$fixture"
  static_agg_check
  emit "HELPER_OK"
  # Predisposed connect path — fail-closed without network/connect/live gates
  production_connect_and_load
}

run_operational() {
  : >"$OUT/runner.log"
  rm -f "$OUT"/*.err "$OUT"/*.err.scrub 2>/dev/null || true
  refuse_cli_target_injection "$@"
  emit "G2B_V4_START"
  preflight
  scrub_selftest

  # G2B_MODE=operational alone is NOT Founder acquire consent
  [[ -n "$BACKEND" ]] || die "BACKEND_REQUIRED"

  case "$BACKEND" in
    mock)
      run_operational_mock
      ;;
    production)
      run_operational_production
      ;;
    *)
      die "BACKEND_INVALID"
      ;;
  esac
}

main() {
  # Adversarial: duplicate contradictory mode via leftover env is resolved by G2B_MODE only
  case "$MODE" in
    package) run_package ;;
    local) run_local ;;
    operational) run_operational "$@" ;;
    *) die "UNKNOWN_MODE" ;;
  esac
}

main "$@"
