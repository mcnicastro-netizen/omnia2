#!/usr/bin/env bash
# G2B-08: capture wrapper — executes ONLY: bash /tmp/probe_debug_v5_1_3.sh
# No retry. No install. No alternate probe path.
set -u
OUT=/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build
date -u +%Y-%m-%dT%H:%M:%SZ >"$OUT/_probe_v5_1_3_timestamp.txt"
printf 'CMD=bash /tmp/probe_debug_v5_1_3.sh\n'
set +e
bash /tmp/probe_debug_v5_1_3.sh >"$OUT/_probe_v5_1_3_stdout.txt" 2>"$OUT/_probe_v5_1_3_stderr.txt"
ec=$?
set -e
printf '%s\n' "$ec" >"$OUT/_probe_v5_1_3_exitcode.txt"
printf 'PROBE_EXIT=%s\n' "$ec"
exit 0
