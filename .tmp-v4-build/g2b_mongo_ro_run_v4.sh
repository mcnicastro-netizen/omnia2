#!/usr/bin/env bash
# G2-B-MONGO-RO-AGG runner V4 — LOCAL ONLY. Operational path always STOP.
# Preserves V2/V3. Zero remote commands. No raw stderr/stdout artifacts.
set -euo pipefail

OUT=/tmp/g2b-mongo-v4
AGG_JS=/tmp/g2b_mongo_ro_agg_v4.js
IDENTITY_PY=/tmp/g2b_mongo_ro_identity_assert_v4.py
# Allow dependency injection for scrubber failure tests
SCRUB_PY=${G2B_SCRUB_PY:-/tmp/g2b_mongo_ro_scrub_v4.py}
PROBE_JS=/tmp/g2b_mongo_ro_stdin_probe_v4.js

MODE=${G2B_MODE:-local}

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
    # scrub failure — do not print original; allowlisted STOP only on stderr via emit path avoided
    printf '%s\n' "STOP:SCRUBBER_FAILED" >>"$OUT/runner.log" || true
    printf '%s\n' "STOP:SCRUBBER_FAILED"
    exit 1
  fi
  filtered=${filtered%$'\n'}
  # if scrubber redacted our allowlist code into something else, stop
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

# Capture subprocess: never persist raw stdout/stderr. Only check markers in memory.
# Writes only allowlisted status files (codes), never process blobs.
run_checked() {
  # args: marker_var_name expected_marker cmdline...
  local expected=$1
  shift
  local stdout_tmp stderr_tmp rc
  stdout_tmp=$(mktemp)
  stderr_tmp=$(mktemp)
  set +e
  "$@" >"$stdout_tmp" 2>"$stderr_tmp"
  rc=$?
  set -e
  # Scrub both streams in memory path: sanitize then discard content; only keep codes
  local scrubbed_out scrubbed_err
  if ! scrubbed_out=$(G2B_SCRUB_MODE=sanitize python3 "$SCRUB_PY" <"$stdout_tmp"); then
    rm -f "$stdout_tmp" "$stderr_tmp"
    die "SCRUBBER_FAILED"
  fi
  if ! scrubbed_err=$(G2B_SCRUB_MODE=sanitize python3 "$SCRUB_PY" <"$stderr_tmp"); then
    rm -f "$stdout_tmp" "$stderr_tmp"
    die "SCRUBBER_FAILED"
  fi
  # Wipe raw temps immediately — never rename to *.err
  rm -f "$stdout_tmp" "$stderr_tmp"
  # Persist only whether marker found + exit code — not scrubbed free text
  if [[ $rc -ne 0 ]]; then
    printf 'rc=%s marker=missing\n' "$rc" >"$OUT/last_probe_meta.txt"
    return "$rc"
  fi
  if ! printf '%s\n' "$scrubbed_out" | grep -q -F "$expected"; then
    # also accept if expected was redacted incorrectly — still fail closed without leaking
    printf 'rc=%s marker=missing\n' "$rc" >"$OUT/last_probe_meta.txt"
    return 1
  fi
  # ensure scrubbed streams do not contain synthetic secret markers if any injected
  printf 'rc=0 marker=ok\n' >"$OUT/last_probe_meta.txt"
  return 0
}

preflight() {
  require_cmd bash
  require_cmd python3
  require_cmd mongosh
  require_file "$AGG_JS"
  require_file "$IDENTITY_PY"
  require_file "$SCRUB_PY"
  require_file "$PROBE_JS"
}

scrub_selftest() {
  local inj out
  # Synthetic secrets only — never real credentials
  inj=$'safe line\nmongodb://user:pass@host:27017\nmongodb+srv://u:p@cluster/db\npassword=secret\ntoken=abc\nAuthorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.aaaa.bbbb\nMONGO_URL=foo\nDATABASE_URL=bar\napi_key=xyz\nSTRIPE_SECRET_KEY=sk_test_SYNTHETIC_STRIPE_KEY_000\nAWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI_K7MDENG_bPxRfiCYEXAMPLEKEY\nJWT_SECRET=synth_jwt_secret_value_001\nplain_secret_blob=AbCdEfGhIjKlMnOpQrStUvWxYz0123456789+/=='
  if ! out=$(printf '%s\n' "$inj" | G2B_SCRUB_MODE=sanitize python3 "$SCRUB_PY"); then
    die "SCRUBBER_FAILED"
  fi
  # Persist scrubbed selftest only (never raw inj)
  printf '%s\n' "$out" >"$OUT/scrub_selftest.txt"
  grep -q '^safe line$' "$OUT/scrub_selftest.txt" || die "SCRUB_DROPPED_SAFE"
  # Prove synthetic values absent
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

# LOCAL-ONLY mongosh --nodb probe. Does NOT prove railway connect stdin compatibility.
local_mongosh_nodb_probe() {
  if ! run_checked "G2B_STDIN_PROBE_OK" mongosh --nodb --quiet --file "$PROBE_JS"; then
    die "LOCAL_MONGOSH_NODB_PROBE_FAIL"
  fi
  # stdin load form — still local --nodb only
  local stdout_tmp stderr_tmp rc scrubbed_out
  stdout_tmp=$(mktemp)
  stderr_tmp=$(mktemp)
  set +e
  printf 'load("%s")\n' "$PROBE_JS" | mongosh --nodb --quiet >"$stdout_tmp" 2>"$stderr_tmp"
  rc=$?
  set -e
  if ! scrubbed_out=$(G2B_SCRUB_MODE=sanitize python3 "$SCRUB_PY" <"$stdout_tmp"); then
    rm -f "$stdout_tmp" "$stderr_tmp"
    die "SCRUBBER_FAILED"
  fi
  if ! G2B_SCRUB_MODE=sanitize python3 "$SCRUB_PY" <"$stderr_tmp" >/dev/null; then
    rm -f "$stdout_tmp" "$stderr_tmp"
    die "SCRUBBER_FAILED"
  fi
  rm -f "$stdout_tmp" "$stderr_tmp"
  if [[ $rc -ne 0 ]] || ! printf '%s\n' "$scrubbed_out" | grep -q 'G2B_STDIN_PROBE_OK'; then
    die "LOCAL_MONGOSH_NODB_PROBE_FAIL"
  fi
  emit "LOCAL_MONGOSH_NODB_PROBE_OK"
}

assert_identity() {
  local fixture=$1
  require_file "$fixture"
  local stdout_tmp stderr_tmp rc scrubbed_err
  stdout_tmp=$(mktemp)
  stderr_tmp=$(mktemp)
  set +e
  python3 "$IDENTITY_PY" "$fixture" >"$stdout_tmp" 2>"$stderr_tmp"
  rc=$?
  set -e
  # stderr: scrub then discard — never keep .err raw
  if ! scrubbed_err=$(G2B_SCRUB_MODE=sanitize python3 "$SCRUB_PY" <"$stderr_tmp"); then
    rm -f "$stdout_tmp" "$stderr_tmp"
    die "SCRUBBER_FAILED"
  fi
  rm -f "$stderr_tmp"
  # identity stdout is our structured JSON — validate then store
  if [[ $rc -ne 0 ]]; then
    rm -f "$stdout_tmp"
    die "IDENTITY_REJECT"
  fi
  if ! python3 - "$stdout_tmp" "$OUT/identity_result.json" <<'PY'
import json,sys
src,dst=sys.argv[1],sys.argv[2]
r=json.load(open(src,encoding="utf-8"))
assert r.get("ok") is True
assert r.get("mkOxSelected") is False
assert r.get("mongoService") and r["mongoService"].get("serviceId")=="687fe570-6b09-40e5-957e-7fac91f5c93e"
json.dump(r, open(dst,"w",encoding="utf-8"), indent=2, sort_keys=True)
print("ok")
PY
  then
    rm -f "$stdout_tmp"
    die "IDENTITY_REJECT"
  fi
  rm -f "$stdout_tmp"
  # scrubbed_err must not be persisted as free text
  unset scrubbed_err
  emit "IDENTITY_OK"
}

run_local() {
  : >"$OUT/runner.log"
  # ensure no leftover raw err artifacts from prior runs
  rm -f "$OUT"/*.err "$OUT"/*.err.scrub 2>/dev/null || true
  emit "G2B_V4_START"
  emit "MODE_LOCAL"
  preflight
  scrub_selftest
  local_mongosh_nodb_probe
  local fixture=${G2B_STATUS_FIXTURE:-}
  [[ -n "$fixture" ]] || die "FIXTURE_REQUIRED"
  assert_identity "$fixture"
  require_file "$AGG_JS"
  emit "HELPER_OK"
  emit "LOCAL_PASS"
  printf '%s\n' "LOCAL_PASS" >"$OUT/local_pass.flag"
}

main() {
  case "$MODE" in
    local) run_local ;;
    operational)
      die "OPERATIONAL_BLOCKED"
      ;;
    *) die "UNKNOWN_MODE" ;;
  esac
}

main "$@"
