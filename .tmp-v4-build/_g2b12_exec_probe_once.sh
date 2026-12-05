#!/usr/bin/env bash
# G2B-12: capture wrapper — executes ONLY bash /tmp/probe_debug_v5_1_4.sh
# Saves probe allowlist stdout/stderr (not mongosh raw mktemp). No retry.
set -u
OUT=/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build
date -u +%Y-%m-%dT%H:%M:%SZ >"$OUT/_probe_v5_1_4_ts_start.txt"
printf 'CMD=bash /tmp/probe_debug_v5_1_4.sh\n'
set +e
bash /tmp/probe_debug_v5_1_4.sh >"$OUT/_probe_v5_1_4_allowlist_stdout.txt" 2>"$OUT/_probe_v5_1_4_allowlist_stderr.txt"
ec=$?
set -e
date -u +%Y-%m-%dT%H:%M:%SZ >"$OUT/_probe_v5_1_4_ts_end.txt"
printf '%s\n' "$ec" >"$OUT/_probe_v5_1_4_exitcode.txt"
printf 'PROBE_EXIT=%s\n' "$ec"
exit 0
