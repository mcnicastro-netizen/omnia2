#!/usr/bin/env bash
# Guardrail: rifiuta load test verso host commerciali.
set -euo pipefail
TARGET="${OMNIA_LOADTEST_TARGET:-}"
[[ -n "$TARGET" ]] || { echo "BLOCKED: set OMNIA_LOADTEST_TARGET to synthetic/staging URL"; exit 42; }
case "$TARGET" in
  *omniarealestateecosystem.it*|*api.omnia*)
    echo "BLOCKED: target looks commercial: $TARGET"
    exit 42
    ;;
esac
# Allowlist explicit staging host marker from D7 pin
if [[ "$TARGET" != *"85845f42"* && "$TARGET" != *"localhost"* && "$TARGET" != *"127.0.0.1"* ]]; then
  echo "BLOCKED: target not in synthetic allowlist (localhost or staging pin host)"
  echo "Override only with OMNIA_LOADTEST_FORCE_ALLOW=1 after Founder auth"
  if [[ "${OMNIA_LOADTEST_FORCE_ALLOW:-}" != "1" ]]; then
    exit 42
  fi
fi
echo "OK resilience target accepted: $TARGET"
echo "(No load generator invoked by this guard — wire k6/locust separately.)"
