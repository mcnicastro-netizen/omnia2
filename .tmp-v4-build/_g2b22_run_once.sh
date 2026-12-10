#!/usr/bin/env bash
# G2B-22 single acquire launcher — post G2B-22A gates.
# Requires: G2B22_EXECUTE=1 (Founder GO). Static: G2B22A_STATIC_ACCEPTANCE=1 → refuse.
# G2B-39: P8 one-way pin — EXPECTED_ACQUIRE_SHA must match _g2b22_acquire_once.py.
# Auth string intentionally unchanged (P11).
set -euo pipefail
STAGING="/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build"
SCRIPT="${STAGING}/_g2b22_acquire_once.py"
OUT="/tmp/g2b22-acquire"

# P8: acquire self-integrity (updated whenever acquire changes; stable run_once pin excludes this line)
EXPECTED_ACQUIRE_SHA="ab7431442856e6f15c9d8ea3407d7af69fa410d0ba2751d2532c224d0dffb14f"

if [[ "${G2B22A_STATIC_ACCEPTANCE:-}" == "1" ]]; then
  echo "STOP:G2B22A_STATIC_ACCEPTANCE_NO_EXEC"
  exit 90
fi
if [[ "${G2B22_EXECUTE:-}" != "1" ]]; then
  echo "STOP:G2B22_EXECUTE_REQUIRED"
  exit 91
fi

actual_acquire_sha="$(sha256sum "$SCRIPT" | awk '{print $1}')"
if [[ "$actual_acquire_sha" != "$EXPECTED_ACQUIRE_SHA" ]]; then
  echo "STOP:ACQUIRE_SHA_MISMATCH"
  echo "expected=$EXPECTED_ACQUIRE_SHA"
  echo "observed=$actual_acquire_sha"
  exit 92
fi

mkdir -p "$OUT"
chmod 700 "$OUT"

export G2B22_OUT="$OUT"
export G2B22_EXECUTE="1"
export G2B22_ALLOW_ACQUIRE="1"
export G2B22_LIVE_AUTH='OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-22 — ACQUISIZIONE CONTROLLATA DI SOLE AGGREGAZIONI READ-ONLY SU MONGODB RAILWAY PRODUCTION — DATABASE omnia — SOLO CONTEGGI, INDICI E METADATI — NESSUNA LETTURA DOCUMENTI, NESSUNA SCRITTURA, NESSUN DUMP/RESTORE, NESSUNA MODIFICA O DEPLOY'

echo "G2B22_START $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "G2B39_ACQUIRE_SHA=$actual_acquire_sha"
set +e
python3 "$SCRIPT"
rc=$?
set -e
echo "G2B22_END $(date -u +%Y-%m-%dT%H:%M:%SZ) rc=$rc"
if [[ -f "$OUT/g2b22_result.json" ]]; then
  cp -f "$OUT/g2b22_result.json" "${STAGING}/g2b22_result.json"
  chmod 600 "${STAGING}/g2b22_result.json"
fi
exit "$rc"
