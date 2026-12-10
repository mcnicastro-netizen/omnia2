#!/usr/bin/env bash
# V4 local mongosh --nodb probe diagnostic — hardened.
# Does NOT prove remote-connect stdin compatibility. No URI, host, tunnel, or DB connection.
# Never prints raw stdout/stderr. Operational runner/aggregator not invoked.
#
# Metadata + deps: via g2b_mongo_ro_meta_io_v4.py (O_NOFOLLOW / O_EXCL / fstat).
# No bash >> reopen of meta path; no unprotected use of original PROBE_JS/SCRUB_PY paths.
set -Eeuo pipefail

META_IO=/tmp/g2b_mongo_ro_meta_io_v4.py
PROBE_JS_SRC=/tmp/g2b_mongo_ro_stdin_probe_v4.js
SCRUB_PY_SRC=/tmp/g2b_mongo_ro_scrub_v4.py
OUT_DIR=/tmp/g2b-mongo-v4
OUT_META=/tmp/g2b-mongo-v4/probe_debug_meta.txt
# Staged copies — only these paths are used after stage-dep
PROBE_JS=/tmp/g2b-mongo-v4/stdin_probe_staged.js
SCRUB_PY=/tmp/g2b-mongo-v4/scrub_staged.py

stdout_tmp=""
stderr_tmp=""
scrub_out_tmp=""
scrub_err_tmp=""

cleanup() {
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

meta_io() {
  # Capture only allowlisted OK; any STOP:* from helper propagates
  local out
  set +e
  out=$(python3 "$META_IO" "$@" 2>&1)
  local rc=$?
  set -e
  if [[ $rc -ne 0 ]]; then
    # Prefer helper STOP code if present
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

require_cmd python3
require_cmd mongosh
require_file "$META_IO"
require_file "$PROBE_JS_SRC"
require_file "$SCRUB_PY_SRC"
# Refuse symlink helpers/deps at path level before staging (staging also O_NOFOLLOW)
if [[ -L "$META_IO" || -L "$PROBE_JS_SRC" || -L "$SCRUB_PY_SRC" ]]; then
  die "DEP_SYMLINK"
fi

# Exclusive directory + meta via Python (no bash path reopen for appends)
meta_io init-dir "$OUT_DIR"
meta_io init-meta "$OUT_META"

# Stage deps into OUT_DIR with exclusive create — subsequent use only staged paths
meta_io stage-dep "$PROBE_JS_SRC" "$PROBE_JS"
meta_io stage-dep "$SCRUB_PY_SRC" "$SCRUB_PY"
meta_io stage-dep "$META_IO" /tmp/g2b-mongo-v4/meta_io_staged.py
# After staging meta_io itself, switch to staged copy for appends
META_IO=/tmp/g2b-mongo-v4/meta_io_staged.py

emit "PROBE_DEBUG_START"

if mongosh --version >/dev/null 2>&1; then
  meta_append "mongosh_version=ok"
else
  meta_append "mongosh_version=fail"
  die "MONGOSH_VERSION_FAIL"
fi

stdout_tmp=$(mktemp)
stderr_tmp=$(mktemp)
scrub_out_tmp=$(mktemp)
scrub_err_tmp=$(mktemp)

# --- Invocation 1: --file (staged probe only) ---
set +e
mongosh --nodb --quiet --file "$PROBE_JS" >"$stdout_tmp" 2>"$stderr_tmp"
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

# --- Invocation 2: stdin load() of staged probe ---
set +e
printf 'load("%s")\n' "$PROBE_JS" | mongosh --nodb --quiet >"$stdout_tmp" 2>"$stderr_tmp"
rc_load=$?
set -e
sanitize_file "$stdout_tmp" "$scrub_out_tmp"
sanitize_file "$stderr_tmp" "$scrub_err_tmp"
meta_append "load_rc=$rc_load"
if [[ "$rc_load" -ne 0 ]]; then
  emit "FAIL:PROBE_LOAD_RC"
  die "PROBE_LOAD_FAIL"
fi
if ! marker_present "$scrub_out_tmp"; then
  emit "FAIL:PROBE_LOAD_MARKER"
  die "PROBE_LOAD_FAIL"
fi
meta_append "load_stderr_scrubbed_bytes=$(wc -c <"$scrub_err_tmp" | tr -d ' ')"
emit "PROBE_LOAD_OK"

emit "PROBE_DEBUG_PASS"
meta_append "verdict=PASS"
exit 0
