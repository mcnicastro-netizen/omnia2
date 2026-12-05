#!/usr/bin/env bash
# OMNIA — Safe deploy SOLO verso staging pin-checked.
# Blocca progetto commerciale `omnia-api` e qualsiasi project ID fuori allowlist.
# Uso:
#   bash scripts/railway-safe-deploy-staging.sh --check-only
#   bash scripts/railway-safe-deploy-staging.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

# --- Allowlist / blocklist (Source of Truth D7) ---
STAGING_PROJECT_ID="23ad930c-5061-4d8a-924c-30796f6d80d2"
STAGING_PROJECT_NAME="omnia-api-staging"
STAGING_ENV_ID="0c3a72f1-d5a9-4ee4-a3b4-7b7f7b3bf15d"
STAGING_API_SERVICE_ID="cebad879-fe99-4411-8037-ac71aa708cab"
BLOCKED_PROJECT_NAMES=("omnia-api")  # commerciale esatto — NON staging

CHECK_ONLY=0
if [[ "${1:-}" == "--check-only" ]]; then
  CHECK_ONLY=1
fi

die() { echo "BLOCKED: $*" >&2; exit 42; }

if [[ "${OMNIA_ENV:-}" == "dogfood" ]]; then
  die "OMNIA_ENV=dogfood — Railway deploy vietato (D-175 C1)"
fi

if [[ -z "${RAILWAY_TOKEN:-}" && -z "${RAILWAY_API_TOKEN:-}" ]]; then
  die "RAILWAY_TOKEN / RAILWAY_API_TOKEN assente"
fi

ACCOUNT_TOKEN="${RAILWAY_TOKEN:-${RAILWAY_API_TOKEN}}"
unset RAILWAY_TOKEN || true
export RAILWAY_API_TOKEN="$ACCOUNT_TOKEN"
export PATH="${HOME}/.railway/bin:${PATH}"

if ! command -v railway >/dev/null 2>&1; then
  die "Railway CLI non installata — installare prima del check"
fi

if ! railway whoami >/dev/null 2>&1; then
  die "Railway auth fallita"
fi

# Prefer link esplicito allo staging pin (mai al vault commerciale).
echo "Linking staging pin ${STAGING_PROJECT_ID}…"
railway link \
  --project "$STAGING_PROJECT_ID" \
  --environment "$STAGING_ENV_ID" \
  --service "$STAGING_API_SERVICE_ID" \
  2>/dev/null \
  || railway link --project "$STAGING_PROJECT_ID" 2>/dev/null \
  || die "railway link allo staging pin fallito"

STATUS_JSON="$(railway status --json 2>/dev/null || true)"
[[ -n "$STATUS_JSON" ]] || die "railway status --json vuoto — identità ambigua"

PROJECT_ID="$(python3 -c 'import json,sys; s=json.loads(sys.argv[1]); print((s.get("project") or {}).get("id") or s.get("projectId") or "")' "$STATUS_JSON")"
PROJECT_NAME="$(python3 -c 'import json,sys; s=json.loads(sys.argv[1]); print((s.get("project") or {}).get("name") or s.get("projectName") or "")' "$STATUS_JSON")"
ENV_NAME="$(python3 -c 'import json,sys; s=json.loads(sys.argv[1]); e=s.get("environment") or {}; print(e.get("name") or "")' "$STATUS_JSON")"
ENV_ID="$(python3 -c 'import json,sys; s=json.loads(sys.argv[1]); e=s.get("environment") or {}; print(e.get("id") or s.get("environmentId") or "")' "$STATUS_JSON")"

echo "Resolved project_id=${PROJECT_ID} name=${PROJECT_NAME} env=${ENV_NAME} env_id=${ENV_ID}"

[[ -n "$PROJECT_ID" ]] || die "project id irrisolvibile"
[[ "$PROJECT_ID" == "$STAGING_PROJECT_ID" ]] || die "project id ${PROJECT_ID} ≠ staging allowlist ${STAGING_PROJECT_ID}"
[[ "$PROJECT_NAME" == "$STAGING_PROJECT_NAME" ]] || die "project name '${PROJECT_NAME}' ≠ '${STAGING_PROJECT_NAME}'"

for blocked in "${BLOCKED_PROJECT_NAMES[@]}"; do
  if [[ "$PROJECT_NAME" == "$blocked" ]]; then
    die "project name commerciale bloccato: ${blocked}"
  fi
done

# Vault override pericoloso: se RAILWAY_PROJECT_ID punta altrove, abort
if [[ -n "${RAILWAY_PROJECT_ID:-}" && "${RAILWAY_PROJECT_ID}" != "$STAGING_PROJECT_ID" ]]; then
  die "RAILWAY_PROJECT_ID vault=${RAILWAY_PROJECT_ID} diverge da staging allowlist — rimuovere dal vault agent"
fi

if [[ -n "$ENV_ID" && "$ENV_ID" != "$STAGING_ENV_ID" ]]; then
  echo "WARN: environment id ${ENV_ID} ≠ pin ${STAGING_ENV_ID} — verificare manualmente"
fi

echo "OK identity check — staging pin matched"

if [[ "$CHECK_ONLY" -eq 1 ]]; then
  echo "CHECK-ONLY: nessun deploy eseguito"
  exit 0
fi

if [[ "${OMNIA_ALLOW_STAGING_DEPLOY:-}" != "1" ]]; then
  die "Set OMNIA_ALLOW_STAGING_DEPLOY=1 dopo auth Founder staging — check passato ma deploy non autorizzato da env"
fi

cd "$ROOT"
echo "Deploying to staging (Dockerfile.railway)…"
railway up --ci --yes --service omnia-api \
  || railway up --detach --yes --service omnia-api

echo "DONE staging deploy — verificare digest/commit e DB_NAME=omnia_staging_e2e"
