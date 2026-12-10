#!/usr/bin/env bash
# V5.1.4 local mongosh --nodb probe — path-locked to /tmp/g2b-mongo-v5-1-4.
# No V4 OUT_DIR fallback. No env OUT_DIR override.
# Does NOT prove remote-connect stdin compatibility. No URI/tunnel/DB connection.
set -Eeuo pipefail

# Refuse env overrides that could redirect output
if [[ -n "${G2B_OUT_DIR:-}" || -n "${G2B_META:-}" || -n "${G2B_META_PATH:-}" || -n "${OMNIA_G2B_OUT:-}" || -n "${OMNIA_G2B_OUT_DIR:-}" ]]; then
  printf 'STOP:%s\n' "ENV_OVERRIDE_REJECT"
  exit 1
fi

META_IO=/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/g2b_mongo_ro_meta_io_v5_1_4.py
TELEMETRY_PY=/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/g2b_mongo_ro_load_telemetry_v5_1_4.py
PROBE_JS_SRC=/tmp/g2b_mongo_ro_stdin_probe_v5_1_4.js
SCRUB_PY_SRC=/tmp/g2b_mongo_ro_scrub_v5_1_4.py
OUT_DIR=/tmp/g2b-mongo-v5-1-4
OUT_META=/tmp/g2b-mongo-v5-1-4/probe_debug_meta.txt
PROBE_JS=/tmp/g2b-mongo-v5-1-4/stdin_probe_staged.js
SCRUB_PY=/tmp/g2b-mongo-v5-1-4/scrub_staged.py
META_IO_STAGED=/tmp/g2b-mongo-v5-1-4/meta_io_staged.py

stdout_tmp=""
stderr_tmp=""
scrub_out_tmp=""
scrub_err_tmp=""

cleanup() {
  # ONLY mktemp files from this process — never V4/V5 OUT_DIR or preserved
  rm -f "${stdout_tmp:-}" "${stderr_tmp:-}" "${scrub_out_tmp:-}" "${scrub_err_tmp:-}" 2>/dev/null || true
}
trap cleanup EXIT INT TERM HUP

die() {
  printf 'STOP:%s\n' "$1"
  exit 1
}

emit() {
  case "$1" in
    PROBE_DEBUG_START|PROBE_FILE_OK|PROBE_LOAD_OK|PROBE_DEBUG_PASS|FAIL:*|STOP:*)
      printf '%s\n' "$1"
      ;;
    *)
      die "LOG_ALLOWLIST_REJECT"
      ;;
  esac
}

require_file() { [[ -f "$1" ]] || die "MISSING_FILE"; }
require_cmd() { command -v "$1" >/dev/null 2>&1 || die "MISSING_CMD"; }

# Emission hardening (G2B-10): force non-color, dumb terminal for EVERY mongosh child.
# `env` applies only to the mongosh process (not to the shell pipeline producer).
run_mongosh() {
  env NO_COLOR=1 TERM=dumb FORCE_COLOR=0 MONGODB_FORCE_COLOR=0 mongosh "$@"
}


meta_io() {
  local out
  set +e
  out=$(python3 "$META_IO" "$@" 2>&1)
  local rc=$?
  set -e
  if [[ $rc -ne 0 ]]; then
    if printf '%s\n' "$out" | grep -q '^STOP:'; then
      printf '%s\n' "$out" | grep '^STOP:' | head -n1
      exit 1
    fi
    die "META_IO_FAIL"
  fi
  if ! printf '%s\n' "$out" | grep -qx 'OK'; then
    die "META_IO_BAD_OUTPUT"
  fi
}

meta_append() {
  meta_io append "$OUT_META" "$1"
}

sanitize_file() {
  local raw=$1 out=$2 rc
  set +e
  G2B_SCRUB_MODE=sanitize python3 "$SCRUB_PY" <"$raw" >"$out"
  rc=$?
  set -e
  if [[ $rc -ne 0 ]]; then
    die "SCRUB_FAILURE"
  fi
}

marker_present() {
  grep -q 'G2B_STDIN_PROBE_OK' "$1"
}

# Hard path-lock assertions (no V4)
[[ "$OUT_DIR" == "/tmp/g2b-mongo-v5-1-4" ]] || die "OUT_DIR_LOCK_FAIL"
[[ "$OUT_META" == "/tmp/g2b-mongo-v5-1-4/probe_debug_meta.txt" ]] || die "OUT_META_LOCK_FAIL"
case "$OUT_DIR" in
  /tmp/g2b-mongo-v4|/tmp/g2b-mongo-v4/*|/tmp/g2b-mongo-v4-preserved|/tmp/g2b-mongo-v4-preserved/*)
    die "V4_PATH_REJECT"
    ;;
  /tmp/g2b-mongo-v5|/tmp/g2b-mongo-v5/*)
    die "V5_PATH_REJECT"
    ;;
  /tmp/g2b-mongo-v5-1-1|/tmp/g2b-mongo-v5-1-1/*)
    die "V5_1_1_PATH_REJECT"
    ;;
  /tmp/g2b-mongo-v5-1-2|/tmp/g2b-mongo-v5-1-2/*)
    die "V5_1_2_PATH_REJECT"
    ;;
  /tmp/g2b-mongo-v5-1-3|/tmp/g2b-mongo-v5-1-3/*)
    die "V5_1_3_PATH_REJECT"
    ;;
esac

require_cmd python3
require_cmd mongosh
require_file "$META_IO"
require_file "$TELEMETRY_PY"
require_file "$PROBE_JS_SRC"
require_file "$SCRUB_PY_SRC"
if [[ -L "$META_IO" || -L "$TELEMETRY_PY" || -L "$PROBE_JS_SRC" || -L "$SCRUB_PY_SRC" ]]; then
  die "DEP_SYMLINK"
fi

meta_io init-dir "$OUT_DIR"
meta_io init-meta "$OUT_META"
meta_io stage-dep "$PROBE_JS_SRC" "$PROBE_JS"
meta_io stage-dep "$SCRUB_PY_SRC" "$SCRUB_PY"
meta_io stage-dep "$META_IO" "$META_IO_STAGED"
META_IO="$META_IO_STAGED"

emit "PROBE_DEBUG_START"

if run_mongosh --version >/dev/null 2>&1; then
  meta_append "mongosh_version=ok"
else
  meta_append "mongosh_version=fail"
  die "MONGOSH_VERSION_FAIL"
fi

stdout_tmp=$(mktemp)
stderr_tmp=$(mktemp)
scrub_out_tmp=$(mktemp)
scrub_err_tmp=$(mktemp)

# --- Invocation 1: --file ---
set +e
run_mongosh --nodb --quiet --file "$PROBE_JS" >"$stdout_tmp" 2>"$stderr_tmp"
rc_file=$?
set -e
sanitize_file "$stdout_tmp" "$scrub_out_tmp"
sanitize_file "$stderr_tmp" "$scrub_err_tmp"
meta_append "file_rc=$rc_file"
if [[ "$rc_file" -ne 0 ]]; then
  emit "FAIL:PROBE_FILE_RC"
  die "PROBE_FILE_FAIL"
fi
if ! marker_present "$scrub_out_tmp"; then
  emit "FAIL:PROBE_FILE_MARKER"
  die "PROBE_FILE_FAIL"
fi
meta_append "file_stderr_scrubbed_bytes=$(wc -c <"$scrub_err_tmp" | tr -d ' ')"
emit "PROBE_FILE_OK"

: >"$stdout_tmp"
: >"$stderr_tmp"
: >"$scrub_out_tmp"
: >"$scrub_err_tmp"

# --- Invocation 2: load() + V5.1 telemetry gate ---
set +e
printf 'load("%s")\n' "$PROBE_JS" | run_mongosh --nodb --quiet >"$stdout_tmp" 2>"$stderr_tmp"
rc_load=$?
set -e

set +e
tele_out=$(python3 "$TELEMETRY_PY" evaluate \
  --rc "$rc_load" \
  --raw-stdout "$stdout_tmp" \
  --raw-stderr "$stderr_tmp" \
  --scrub-py "$SCRUB_PY" \
  --out-dir "$OUT_DIR" \
  --meta "$OUT_META" 2>&1)
tele_rc=$?
set -e
printf '%s\n' "$tele_out"
if [[ "$tele_rc" -ne 0 ]]; then
  exit 1
fi

emit "PROBE_DEBUG_PASS"
meta_append "verdict=PASS"
exit 0
