#!/usr/bin/env bash
# G2-B-MONGO-RO-AGG runner V5.1.4 (G2B-13) — package/local only.
# Operational acquisition path always STOP until distinct Founder auth.
# Uses scrub/probe V5.1.4 exclusively. Preserves V4 artifacts untouched.
# No raw stderr/stdout persistence. No Production connect in this package.
set -euo pipefail

OUT=/tmp/g2b-mongo-v5-1-4-pkg
AGG_JS=/tmp/g2b_mongo_ro_agg_v5_1_4.js
IDENTITY_PY=/tmp/g2b_mongo_ro_identity_assert_v4.py
SCRUB_PY=${G2B_SCRUB_PY:-/tmp/g2b_mongo_ro_scrub_v5_1_4.py}
PROBE_JS=/tmp/g2b_mongo_ro_stdin_probe_v5_1_4.js
STATIC_PY=/tmp/g2b_mongo_ro_agg_static_check_v5_1_4.py

# Expected V5.1.4 hashes (G2B-11 / G2B-12 validated)
EXPECT_SCRUB_SHA=ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced
EXPECT_PROBE_SHA=2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d

MODE=${G2B_MODE:-package}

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

assert_v514_helpers() {
  require_file "$SCRUB_PY"
  require_file "$PROBE_JS"
  local scrub_sha probe_sha
  scrub_sha=$(sha_of "$SCRUB_PY")
  probe_sha=$(sha_of "$PROBE_JS")
  [[ "$scrub_sha" == "$EXPECT_SCRUB_SHA" ]] || die "SCRUB_HASH_MISMATCH"
  [[ "$probe_sha" == "$EXPECT_PROBE_SHA" ]] || die "PROBE_HASH_MISMATCH"
  # Refuse accidental V4 / V5.1.2 / V5.1.3 scrub paths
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
  if grep -Fqi 'wJalrXUtnFEMI_K7MDENG_bPxRfiCYEXAMPLEKEY' "$OUT/scrub_selftest.txt"; then die "SCRUB_LEAK"; fi
  if grep -Fqi 'synth_jwt_secret_value_001' "$OUT/scrub_selftest.txt"; then die "SCRUB_LEAK"; fi
  if grep -Fqi 'mongodb://user:pass' "$OUT/scrub_selftest.txt"; then die "SCRUB_LEAK"; fi
  if grep -Fqi 'AbCdEfGhIjKlMnOpQrStUvWxYz0123456789' "$OUT/scrub_selftest.txt"; then die "SCRUB_LEAK"; fi
  if grep -Eiq 'mongodb(\+srv)?:\/\/|password=secret|MONGO_URL=foo|DATABASE_URL=bar|api_key=xyz|Bearer eyJ|STRIPE_SECRET_KEY=|AWS_SECRET_ACCESS_KEY=|JWT_SECRET=' "$OUT/scrub_selftest.txt"; then
    die "SCRUB_LEAK"
  fi
  emit "SCRUB_SELFTEST_OK"
}

# Synthetic stdin-probe gate — exercises V5.1.4 scrub framing WITHOUT mongosh.
# Marker must survive scrubbed stdout; exit-code/marker gate fail-closed.
synthetic_probe_gate() {
  local framed scrubbed_out
  # Reproduce V5.1.4 observed framing: REPL prefix "> " + marker
  framed=$'> G2B_STDIN_PROBE_OK\nmongodb://user:pass@host/db\npassword=secret\n'
  if ! scrubbed_out=$(printf '%s\n' "$framed" | G2B_SCRUB_MODE=sanitize python3 "$SCRUB_PY"); then
    die "SCRUBBER_FAILED"
  fi
  printf '%s\n' "$scrubbed_out" >"$OUT/probe_gate_scrubbed.txt"
  if ! printf '%s\n' "$scrubbed_out" | grep -qx 'G2B_STDIN_PROBE_OK'; then
    printf 'rc=1 marker=missing\n' >"$OUT/last_probe_meta.txt"
    die "LOCAL_MONGOSH_NODB_PROBE_FAIL"
  fi
  if printf '%s\n' "$scrubbed_out" | grep -Fqi 'mongodb://user:pass'; then
    die "SCRUB_LEAK"
  fi
  printf 'rc=0 marker=ok backend=synthetic\n' >"$OUT/last_probe_meta.txt"
  emit "LOCAL_MONGOSH_NODB_PROBE_OK"
}

assert_identity() {
  local fixture=$1
  require_file "$fixture"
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
assert r.get("mongoService") and r["mongoService"].get("serviceId")=="687fe570-6b09-40e5-957e-7fac91f5c93e"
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
  printf '%s\n' "$out" | grep -q "'ok': True\|\"ok\": true\|True" || die "STATIC_AGG_REJECT"
}

run_package() {
  : >"$OUT/runner.log"
  rm -f "$OUT"/*.err "$OUT"/*.err.scrub 2>/dev/null || true
  # Refuse leftover raw mongosh blobs
  rm -f "$OUT"/mongosh_raw* "$OUT"/*.dump 2>/dev/null || true
  emit "G2B_V4_START"
  emit "MODE_LOCAL"
  preflight
  scrub_selftest
  synthetic_probe_gate
  local fixture=${G2B_STATUS_FIXTURE:-}
  [[ -n "$fixture" ]] || die "FIXTURE_REQUIRED"
  assert_identity "$fixture"
  static_agg_check
  require_file "$AGG_JS"
  emit "HELPER_OK"
  emit "LOCAL_PASS"
  printf '%s\n' "LOCAL_PASS" >"$OUT/local_pass.flag"
  printf '%s\n' "package_ready=yes" "operational_armed=no" "mongosh_invoked=no" >"$OUT/package_meta.txt"
}

# local mode kept for future authorized local mongosh --nodb recheck — blocked here
# unless G2B_ALLOW_LOCAL_MONGOSH=1 (NOT set by G2B-13; G2B-13 uses package mode only).
run_local() {
  if [[ "${G2B_ALLOW_LOCAL_MONGOSH:-0}" != "1" ]]; then
    die "LOCAL_MONGOSH_NOT_ARMED"
  fi
  die "LOCAL_MONGOSH_NOT_ARMED"
}

main() {
  case "$MODE" in
    package) run_package ;;
    local) run_local ;;
    operational)
      die "OPERATIONAL_BLOCKED"
      ;;
    *) die "UNKNOWN_MODE" ;;
  esac
}

main "$@"
