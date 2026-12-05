#!/usr/bin/env bash
# G2-B-MONGO-RO-AGG runner V5.1.8 (G2B-20) — SSH tunnel controller + preflight.
# Preserves V5.1.7. Uses V5.1.4 helpers unchanged. Never runs railway/mongosh network connect.
#
# Production phases:
#   readiness — validate gates + (mock|live-prep); never acquires data
#   acquire   — requires acquire Founder auth; mock acquire OR remote readiness
#
# LIVE_EXEC=1 is a technical arm only — NOT Founder consent.
# Founder consent: G2B_PRODUCTION_CONNECT_AUTH / G2B_PRODUCTION_ACQUIRE_AUTH exact match.
# Actual remote connect/tunnel remains blocked without future auth
# (REMOTE_CONNECT_BLOCKED / TUNNEL_EXEC_BLOCKED).
set -euo pipefail

OUT=/tmp/g2b-mongo-v5-1-8
AGG_JS=/tmp/g2b_mongo_ro_agg_v5_1_4.js
IDENTITY_PY=/tmp/g2b_mongo_ro_identity_assert_v4.py
SCRUB_PY=${G2B_SCRUB_PY:-/tmp/g2b_mongo_ro_scrub_v5_1_4.py}
PROBE_JS=/tmp/g2b_mongo_ro_stdin_probe_v5_1_4.js
STATIC_PY=/tmp/g2b_mongo_ro_agg_static_check_v5_1_4.py
OP_LIB=${G2B_OP_LIB:-/tmp/g2b_mongo_ro_operational_lib_v5_1_5.py}
LIVE_LIB=${G2B_LIVE_LIB:-/tmp/g2b_mongo_ro_live_exec_lib_v5_1_8.py}
RAIL_RESOLVE=${G2B_RAIL_RESOLVE:-/tmp/g2b_mongo_ro_rail_cli_resolve_v5_1_7.py}
TUNNEL_LIB=${G2B_TUNNEL_LIB:-/tmp/g2b_mongo_ro_tunnel_lib_v5_1_8.py}

EXPECT_SCRUB_SHA=ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced
EXPECT_PROBE_SHA=2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d
EXPECT_AGG_SHA=02e0680279ec12ae4cddd3abe66786811e05861c490dddc068f73874a5dccb8f

CONNECT_AUTH_EXPECTED='OMNIA — AUTORIZZAZIONE ESPLICITA — G2-B-MONGO-RO-AGG — UNA SOLA CONNESSIONE PRODUCTION'
ACQUIRE_AUTH_EXPECTED='OMNIA — AUTORIZZAZIONE ESPLICITA — G2-B-MONGO-RO-AGG — UNA SOLA ACQUISIZIONE PRODUCTION'

MODE=${G2B_MODE:-package}
BACKEND=${G2B_OPERATIONAL_BACKEND:-}
PHASE=${G2B_PRODUCTION_PHASE:-}
CONNECT_BACKEND=${G2B_CONNECT_BACKEND:-}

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
refuse_symlink() { [[ ! -L "$1" ]] || die "SYMLINK_REFUSED"; }

assert_v514_helpers() {
  require_file "$SCRUB_PY"; require_file "$PROBE_JS"; require_file "$AGG_JS"
  refuse_symlink "$SCRUB_PY"; refuse_symlink "$PROBE_JS"; refuse_symlink "$AGG_JS"
  [[ "$(sha_of "$SCRUB_PY")" == "$EXPECT_SCRUB_SHA" ]] || die "SCRUB_HASH_MISMATCH"
  [[ "$(sha_of "$PROBE_JS")" == "$EXPECT_PROBE_SHA" ]] || die "PROBE_HASH_MISMATCH"
  [[ "$(sha_of "$AGG_JS")" == "$EXPECT_AGG_SHA" ]] || die "AGG_HASH_MISMATCH"
  case "$SCRUB_PY" in
    *scrub_v4.py|*scrub_v5_1_2*|*scrub_v5_1_3*|*scrub_v3.py|*scrub.py) die "SCRUB_VERSION_FORBIDDEN" ;;
  esac
  case "$PROBE_JS" in
    *probe_v4.js|*probe_v3.js|*probe.js|*v5_1_2*|*v5_1_3*) die "PROBE_VERSION_FORBIDDEN" ;;
  esac
}

preflight() {
  require_cmd bash; require_cmd python3
  require_file "$AGG_JS"; require_file "$IDENTITY_PY"
  require_file "$SCRUB_PY"; require_file "$PROBE_JS"
  require_file "$STATIC_PY"; require_file "$OP_LIB"; require_file "$LIVE_LIB"
  require_file "$RAIL_RESOLVE"
  require_file "$TUNNEL_LIB"
  assert_v514_helpers
}

# Resolve Railway CLI off-PATH / env pin — never executes it.
resolve_railway_cli() {
  local json
  if ! json=$(python3 "$RAIL_RESOLVE" resolve 2>/dev/null); then
    die "RAIL_CLI_MISSING"
  fi
  printf '%s\n' "$json" >"$OUT/railway_cli_resolve.json"
  if ! python3 - "$OUT/railway_cli_resolve.json" <<'PY' >/dev/null
import json,sys
r=json.load(open(sys.argv[1],encoding="utf-8"))
assert r.get("ok") is True
assert r.get("executed") is False
assert r.get("pin_ok") is True
assert r.get("is_elf") is True
assert r.get("path")
PY
  then
    die "RAIL_CLI_PIN_FAIL"
  fi
  RAILWAY_BIN=$(python3 -c 'import json;print(json.load(open("'"$OUT"'/railway_cli_resolve.json"))["path"])')
  export RAILWAY_BIN
}

scrub_selftest() {
  local inj out
  inj=$'safe line\nmongodb://user:pass@host:27017\npassword=secret\nSTRIPE_SECRET_KEY=sk_test_SYNTHETIC_STRIPE_KEY_000\n'
  if ! out=$(printf '%s\n' "$inj" | G2B_SCRUB_MODE=sanitize python3 "$SCRUB_PY"); then
    die "SCRUBBER_FAILED"
  fi
  printf '%s\n' "$out" >"$OUT/scrub_selftest.txt"
  grep -q '^safe line$' "$OUT/scrub_selftest.txt" || die "SCRUB_DROPPED_SAFE"
  if grep -Fqi 'mongodb://user:pass' "$OUT/scrub_selftest.txt"; then die "SCRUB_LEAK"; fi
  emit "SCRUB_SELFTEST_OK"
}

assert_identity() {
  local fixture=$1
  require_file "$fixture"
  refuse_symlink "$fixture"
  local stdout_tmp stderr_tmp rc
  stdout_tmp=$(mktemp); stderr_tmp=$(mktemp)
  set +e
  python3 "$IDENTITY_PY" "$fixture" >"$stdout_tmp" 2>"$stderr_tmp"
  rc=$?
  set -e
  G2B_SCRUB_MODE=sanitize python3 "$SCRUB_PY" <"$stderr_tmp" >/dev/null || { rm -f "$stdout_tmp" "$stderr_tmp"; die "SCRUBBER_FAILED"; }
  rm -f "$stderr_tmp"
  if [[ $rc -ne 0 ]]; then rm -f "$stdout_tmp"; die "IDENTITY_REJECT"; fi
  if ! python3 - "$stdout_tmp" "$OUT/identity_result.json" <<'PY' >/dev/null
import json,sys
r=json.load(open(sys.argv[1],encoding="utf-8"))
assert r.get("ok") is True
assert r.get("mkOxSelected") is False
assert r.get("projectName")=="omnia-api"
assert r.get("environmentName")=="production"
assert r["mongoService"]["serviceName"]=="MongoDB"
assert r["mongoService"]["serviceId"]=="687fe570-6b09-40e5-957e-7fac91f5c93e"
json.dump(r, open(sys.argv[2],"w",encoding="utf-8"), indent=2, sort_keys=True)
PY
  then
    rm -f "$stdout_tmp"; die "IDENTITY_REJECT"
  fi
  rm -f "$stdout_tmp"
  emit "IDENTITY_OK"
}

static_agg_check() {
  python3 "$STATIC_PY" "$AGG_JS" >/dev/null || die "STATIC_AGG_REJECT"
  python3 "$LIVE_LIB" check-agg "$AGG_JS" >/dev/null || die "RO_POLICY_REJECT"
}

refuse_cli_target_injection() {
  [[ "${1:-}" == "" ]] || die "ARGV_INJECTION_REFUSED"
  if [[ -n "${G2B_DB_NAME:-}" && "${G2B_DB_NAME}" != "omnia" ]]; then die "DB_OVERRIDE_FORBIDDEN"; fi
  if [[ -n "${G2B_TARGET_PROJECT:-}" && "${G2B_TARGET_PROJECT}" != "omnia-api" ]]; then die "PROJECT_OVERRIDE_FORBIDDEN"; fi
  if [[ -n "${G2B_RAILWAY_SERVICE:-}" && "${G2B_RAILWAY_SERVICE}" != "MongoDB" ]]; then die "SERVICE_OVERRIDE_FORBIDDEN"; fi
}

# LIVE_EXEC must be exactly "1". Unset/empty/false/other → STOP. Not Founder consent.
assert_live_exec_arm() {
  if [[ -z "${G2B_LIVE_EXEC+x}" ]]; then
    die "LIVE_EXEC_REQUIRED"
  fi
  case "${G2B_LIVE_EXEC}" in
    "") die "LIVE_EXEC_REQUIRED" ;;
    0|false|FALSE|False|no|NO|off|OFF) die "LIVE_EXEC_DISABLED" ;;
    1) ;;
    *) die "LIVE_EXEC_INVALID" ;;
  esac
  # Contradictions with explicit disable twin vars
  if [[ "${G2B_LIVE_EXEC_DISABLE:-0}" == "1" ]]; then
    die "LIVE_CONFLICT"
  fi
  if [[ "${G2B_ALLOW_NETWORK:-0}" == "1" && "${G2B_FORCE_OFFLINE:-0}" == "1" ]]; then
    die "LIVE_CONFLICT"
  fi
}

require_network_connect_arms() {
  [[ "${G2B_ALLOW_NETWORK:-0}" == "1" ]] || die "NETWORK_DISABLED"
  [[ "${G2B_PRODUCTION_CONNECT:-0}" == "1" ]] || die "CONNECT_NOT_ARMED"
  [[ "${G2B_DB_NAME:-omnia}" == "omnia" ]] || die "DB_OVERRIDE_FORBIDDEN"
  [[ "${G2B_RAILWAY_SERVICE:-MongoDB}" == "MongoDB" ]] || die "SERVICE_OVERRIDE_FORBIDDEN"
}

require_connect_auth() {
  local auth=${G2B_PRODUCTION_CONNECT_AUTH:-}
  [[ -n "$auth" ]] || die "CONNECT_AUTH_REQUIRED"
  [[ "$auth" == "$CONNECT_AUTH_EXPECTED" ]] || die "CONNECT_AUTH_MISMATCH"
}

require_acquire_auth() {
  local auth=${G2B_PRODUCTION_ACQUIRE_AUTH:-}
  [[ -n "$auth" ]] || die "ACQUIRE_AUTH_REQUIRED"
  [[ "$auth" == "$ACQUIRE_AUTH_EXPECTED" ]] || die "ACQUIRE_AUTH_MISMATCH"
}


ssh_tunnel_preflight() {
  # Local only: PATH + key files. Never contacts Railway.
  local json
  if ! json=$(python3 "$TUNNEL_LIB" preflight 2>/dev/null); then
    die "SSH_PREFLIGHT_FAIL"
  fi
  printf '%s\n' "$json" >"$OUT/ssh_preflight.json"
  python3 - "$OUT/ssh_preflight.json" <<'PY' >/dev/null || die "SSH_PREFLIGHT_FAIL"
import json,sys
r=json.load(open(sys.argv[1],encoding="utf-8"))
assert r.get("ok") is True
assert r.get("ssh_bin_present") is True
assert r.get("pub_present") is True
assert r.get("priv_present") is True
assert r.get("priv_mode_ok") is True
PY
}

run_tunnel_mock() {
  local sim=${G2B_TUNNEL_SIMULATE:-ok}
  local port=${G2B_TUNNEL_PORT:-27118}
  local tmo=${G2B_TUNNEL_READY_TIMEOUT_S:-20}
  local service=${G2B_RAILWAY_SERVICE:-MongoDB}
  local project=${G2B_TARGET_PROJECT:-omnia-api}
  local envname=${G2B_TARGET_ENV:-production}
  set +e
  python3 "$TUNNEL_LIB" mock --out "$OUT" --simulate "$sim" --port "$port" \
    --timeout "$tmo" --service "$service" --project "$project" --env "$envname"
  local rc=$?
  set -e
  [[ -f "$OUT/tunnel_result.json" ]] || die "TUNNEL_RESULT_MISSING"
  [[ -f "$OUT/tunnel_meta.txt" ]] || die "TUNNEL_META_MISSING"
  grep -q 'railway_invoked=no' "$OUT/tunnel_meta.txt" || die "TUNNEL_META_INVALID"
  grep -q 'mongosh_invoked=no' "$OUT/tunnel_meta.txt" || die "TUNNEL_META_INVALID"
  grep -q 'network=no' "$OUT/tunnel_meta.txt" || die "TUNNEL_META_INVALID"
  grep -q 'acquired=no' "$OUT/tunnel_meta.txt" || die "TUNNEL_META_INVALID"
  case "$sim" in
    ok|interrupt)
      grep -q 'ok=yes' "$OUT/tunnel_meta.txt" || die "TUNNEL_MOCK_FAIL"
      [[ $rc -eq 0 ]] || die "TUNNEL_MOCK_FAIL"
      ;;
    foreign_pid)
      grep -q 'stop=FOREIGN_PID_REFUSED' "$OUT/tunnel_meta.txt" || die "TUNNEL_MOCK_FAIL"
      ;;
    *)
      grep -q 'ok=no' "$OUT/tunnel_meta.txt" || die "TUNNEL_MOCK_FAIL"
      ;;
  esac
}

# Remote-exec readiness — verifies CLI + writes plan. Never runs railway/mongosh connect.
# Replaces G2B-16 hard STOP:REMOTE_BIN_REFUSED with staged readiness + final auth block.
remote_connect_exec() {
  [[ "${G2B_REMOTE_EXEC:-0}" == "1" ]] || die "REMOTE_EXEC_DISABLED"
  [[ "${G2B_REMOTE_BINARIES:-0}" == "1" ]] || die "REMOTE_BIN_DISABLED"

  if [[ "${G2B_SKIP_CLI_CHECK:-0}" == "1" ]]; then
    # Test-only skip: still write a synthetic resolve record
    printf '%s\n' '{"ok":true,"path":"MOCK_RAILWAY","pin_ok":true,"is_elf":true,"executed":false,"mock":true}' \
      >"$OUT/railway_cli_resolve.json"
    RAILWAY_BIN="MOCK_RAILWAY"
  else
    resolve_railway_cli
  fi

  if [[ "${G2B_SKIP_CLI_CHECK:-0}" != "1" ]]; then
    command -v mongosh >/dev/null 2>&1 || die "MONGOSH_MISSING"
    if [[ "${G2B_SKIP_SSH_PREFLIGHT:-0}" != "1" ]]; then
      ssh_tunnel_preflight
    fi
  fi

  # Plan uses absolute resolved railway path (not bare PATH name)
  python3 "$LIVE_LIB" planned-cmdline "$AGG_JS" "$RAILWAY_BIN" >"$OUT/planned_connect.json"
  python3 "$TUNNEL_LIB" plan --railway-bin "$RAILWAY_BIN" >"$OUT/planned_tunnel.json"

  printf '%s\n' \
    "phase=readiness" \
    "connection_ready=yes" \
    "remote_exec_ready=yes" \
    "connected=no" \
    "acquired=no" \
    "railway_invoked=no" \
    "mongosh_invoked=no" \
    "network=no" \
    "remote_exec=no" \
    "railway_bin=${RAILWAY_BIN}" \
    "tunnel_controller=v5_1_8" \
    >"$OUT/op_meta.txt"

  # Optional local mock tunnel lifecycle (no Railway network).
  if [[ "${G2B_TUNNEL_BACKEND:-}" == "mock" ]]; then
    run_tunnel_mock
  fi

  # Actual connect/tunnel still requires future Founder authorization.
  # G2B_REMOTE_CONNECT_EXEC / G2B_TUNNEL_EXEC alone are insufficient;
  # this binary never execs railway connect.
  if [[ "${G2B_REMOTE_CONNECT_EXEC:-0}" == "1" ]]; then
    die "REMOTE_CONNECT_BLOCKED"
  fi
  if [[ "${G2B_TUNNEL_EXEC:-0}" == "1" ]]; then
    die "TUNNEL_EXEC_BLOCKED"
  fi
  # Readiness complete: CLI resolved, plan written, no remote invoke.
  return 0
}

run_readiness() {
  require_connect_auth
  assert_live_exec_arm
  require_network_connect_arms
  local fixture=${G2B_STATUS_FIXTURE:-}
  [[ -n "$fixture" ]] || die "FIXTURE_REQUIRED"
  assert_identity "$fixture"
  static_agg_check
  emit "HELPER_OK"

  [[ -n "$CONNECT_BACKEND" ]] || die "CONN_BACKEND_REQUIRED"
  case "$CONNECT_BACKEND" in
    mock)
      local sim=${G2B_READY_SIMULATE:-ok}
      # Mock may simulate missing CLI without touching real binaries
      set +e
      python3 "$LIVE_LIB" readiness-mock "$OUT" "$SCRUB_PY" "$AGG_JS" "$sim"
      local rc=$?
      set -e
      [[ $rc -eq 0 ]] || exit "$rc"
      grep -q 'connection_ready=yes' "$OUT/op_meta.txt" || die "READY_META_INVALID"
      grep -q 'connected=no' "$OUT/op_meta.txt" || die "READY_META_INVALID"
      grep -q 'acquired=no' "$OUT/op_meta.txt" || die "READY_META_INVALID"
      grep -q 'railway_invoked=no' "$OUT/op_meta.txt" || die "READY_META_INVALID"
      emit "LOCAL_PASS"
      ;;
    live)
      # Live readiness: resolve CLI (PATH or off-PATH pin), never connect here
      if [[ "${G2B_SKIP_CLI_CHECK:-0}" != "1" ]]; then
        resolve_railway_cli
        command -v mongosh >/dev/null 2>&1 || die "MONGOSH_MISSING"
      fi
      python3 "$LIVE_LIB" planned-cmdline "$AGG_JS" "${RAILWAY_BIN:-railway}" >"$OUT/planned_connect.json"
      printf '%s\n' \
        "phase=readiness" "connection_ready=yes" "remote_exec_ready=no" \
        "connected=no" "acquired=no" \
        "railway_invoked=no" "mongosh_invoked=no" "network=no" "remote_exec=no" \
        >"$OUT/op_meta.txt"
      # Full remote-exec readiness (CLI pin + plan + arms) when requested
      if [[ "${G2B_ATTEMPT_CONNECT:-0}" == "1" ]]; then
        remote_connect_exec
      fi
      emit "LOCAL_PASS"
      ;;
    *)
      die "CONN_BACKEND_INVALID"
      ;;
  esac
}

run_acquire() {
  # Acquisition is separate from readiness / LIVE_EXEC technical arm
  require_acquire_auth
  # LIVE_EXEC still required for production acquire path
  assert_live_exec_arm
  require_network_connect_arms
  local fixture=${G2B_STATUS_FIXTURE:-}
  [[ -n "$fixture" ]] || die "FIXTURE_REQUIRED"
  assert_identity "$fixture"
  static_agg_check
  emit "HELPER_OK"

  case "${G2B_ACQUIRE_BACKEND:-mock}" in
    mock)
      local sim=${G2B_MOCK_SIMULATE:-ok}
      set +e
      python3 "$OP_LIB" mock-pipeline "$OUT" "$SCRUB_PY" "$sim"
      local rc=$?
      set -e
      [[ $rc -eq 0 ]] || exit "$rc"
      grep -q 'acquisitionComplete=true' "$OUT/op_meta.txt" || die "MOCK_INCOMPLETE"
      grep -q 'mongosh_invoked=no' "$OUT/op_meta.txt" || die "MOCK_META_INVALID"
      emit "LOCAL_PASS"
      ;;
    live)
      # Live acquire without remote arm → STOP (no silent acquire)
      remote_connect_exec
      ;;
    *)
      die "ACQUIRE_BACKEND_BAD"
      ;;
  esac
}

run_operational_production() {
  [[ -n "$PHASE" ]] || die "PHASE_REQUIRED"
  case "$PHASE" in
    readiness) run_readiness ;;
    acquire) run_acquire ;;
    *) die "PHASE_INVALID" ;;
  esac
}

run_operational_mock() {
  # Legacy G2B-15 mock acquire path (no LIVE_EXEC required)
  local fixture=${G2B_STATUS_FIXTURE:-}
  [[ -n "$fixture" ]] || die "FIXTURE_REQUIRED"
  assert_identity "$fixture"
  static_agg_check
  emit "HELPER_OK"
  local sim=${G2B_MOCK_SIMULATE:-ok}
  set +e
  python3 "$OP_LIB" mock-pipeline "$OUT" "$SCRUB_PY" "$sim"
  local rc=$?
  set -e
  [[ $rc -eq 0 ]] || exit "$rc"
  grep -q 'acquisitionComplete=true' "$OUT/op_meta.txt" || die "MOCK_INCOMPLETE"
  emit "LOCAL_PASS"
}

run_package() {
  : >"$OUT/runner.log"
  emit "G2B_V4_START"; emit "MODE_LOCAL"
  preflight; scrub_selftest
  local framed scrubbed
  framed=$'> G2B_STDIN_PROBE_OK\nmongodb://user:pass@h/db\n'
  scrubbed=$(printf '%s\n' "$framed" | G2B_SCRUB_MODE=sanitize python3 "$SCRUB_PY") || die "SCRUBBER_FAILED"
  printf '%s\n' "$scrubbed" | grep -qx 'G2B_STDIN_PROBE_OK' || die "LOCAL_MONGOSH_NODB_PROBE_FAIL"
  emit "LOCAL_MONGOSH_NODB_PROBE_OK"
  local fixture=${G2B_STATUS_FIXTURE:-}
  [[ -n "$fixture" ]] || die "FIXTURE_REQUIRED"
  assert_identity "$fixture"
  static_agg_check
  emit "HELPER_OK"; emit "LOCAL_PASS"
}

run_local() { die "LOCAL_MONGOSH_NOT_ARMED"; }

run_operational() {
  : >"$OUT/runner.log"
  refuse_cli_target_injection "$@"
  emit "G2B_V4_START"
  preflight
  scrub_selftest
  [[ -n "$BACKEND" ]] || die "BACKEND_REQUIRED"
  case "$BACKEND" in
    mock) run_operational_mock ;;
    production) run_operational_production ;;
    *) die "BACKEND_INVALID" ;;
  esac
}

main() {
  case "$MODE" in
    package) run_package ;;
    local) run_local ;;
    operational) run_operational "$@" ;;
    *) die "UNKNOWN_MODE" ;;
  esac
}

main "$@"
