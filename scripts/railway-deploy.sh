#!/usr/bin/env bash
# Deploy OMNIA API to Railway.
# Vault name (canonical): RAILWAY_TOKEN = Account token from railway.app/account/tokens
# CLI quirk: Account tokens must be exported as RAILWAY_API_TOKEN, and RAILWAY_TOKEN
# must be unset — otherwise the CLI treats RAILWAY_TOKEN as a *project* token → Unauthorized.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

# D-175 C1 — Dogfood: block BEFORE any CLI / token use (not merely unset tokens).
if [[ "${OMNIA_ENV:-}" == "dogfood" ]]; then
  echo "BLOCKED: railway-deploy forbidden when OMNIA_ENV=dogfood (D-175 C1)."
  echo "Deploy is production-only; dogfood must never invoke Railway CLI."
  exit 99
fi

# Post-incidente 2026-11-30 — questo script è LEGACY e pericoloso:
# il vault RAILWAY_PROJECT_ID commerciale ha causato un railway up accidentale.
# Preferire: bash scripts/railway-safe-deploy-staging.sh
# Deploy commerciale: solo con OMNIA_ALLOW_COMMERCIAL_DEPLOY=1 esplicito (Founder).
STAGING_PROJECT_ID_PIN="23ad930c-5061-4d8a-924c-30796f6d80d2"
# Mai procedere a link/up senza flag esplicito (incidente 2026-11-30).
if [[ "${OMNIA_ALLOW_COMMERCIAL_DEPLOY:-}" == "1" ]]; then
  echo "WARN: OMNIA_ALLOW_COMMERCIAL_DEPLOY=1 — percorso commerciale deliberato (Founder)."
elif [[ "${OMNIA_ALLOW_STAGING_DEPLOY:-}" == "1" ]]; then
  if [[ "${RAILWAY_PROJECT_ID:-}" != "$STAGING_PROJECT_ID_PIN" ]]; then
    echo "BLOCKED: OMNIA_ALLOW_STAGING_DEPLOY=1 ma RAILWAY_PROJECT_ID≠staging pin."
    echo "Usare: bash scripts/railway-safe-deploy-staging.sh"
    exit 42
  fi
  echo "WARN: legacy railway-deploy verso staging — preferire railway-safe-deploy-staging.sh"
else
  echo "BLOCKED: railway-deploy.sh richiede OMNIA_ALLOW_STAGING_DEPLOY=1 (solo pin staging)"
  echo "  oppure OMNIA_ALLOW_COMMERCIAL_DEPLOY=1 (Founder, post-G1)."
  echo "Per staging: bash scripts/railway-safe-deploy-staging.sh"
  exit 42
fi

echo "=== railway-deploy ==="
bash "$ROOT/scripts/railway-prep-check.sh"

if [[ -z "${RAILWAY_TOKEN:-}" && -z "${RAILWAY_API_TOKEN:-}" ]]; then
  echo "BLOCKED: RAILWAY_TOKEN missing."
  echo "Founder: Railway → Account → Tokens → vault omnia2 as RAILWAY_TOKEN → reboot agent → «vai Railway»."
  exit 2
fi

# Prefer vault RAILWAY_TOKEN; fall back to already-set RAILWAY_API_TOKEN.
ACCOUNT_TOKEN="${RAILWAY_TOKEN:-${RAILWAY_API_TOKEN}}"
unset RAILWAY_TOKEN
export RAILWAY_API_TOKEN="$ACCOUNT_TOKEN"
export PATH="${HOME}/.railway/bin:${PATH}"

cd "$ROOT"

if ! command -v railway >/dev/null 2>&1; then
  echo "Installing Railway CLI…"
  npm install -g @railway/cli >/dev/null 2>&1 \
    || curl -fsSL https://railway.app/install.sh | sh
  export PATH="$HOME/.railway/bin:$PATH"
fi

if ! railway whoami >/dev/null 2>&1; then
  echo "BLOCKED: Railway auth failed (account token invalid or revoked)."
  echo "Founder: create a fresh Account token → vault RAILWAY_TOKEN → new agent → «vai Railway»."
  exit 3
fi
echo "OK  railway whoami"

if [[ -n "${RAILWAY_PROJECT_ID:-}" ]]; then
  railway link --project "$RAILWAY_PROJECT_ID" --environment production || true
else
  # Create project if directory not linked yet
  if [[ ! -f "$ROOT/.railway/config.json" ]] && [[ ! -d "$ROOT/.railway" || -z "$(ls -A "$ROOT/.railway" 2>/dev/null || true)" ]]; then
    echo "Creating Railway project omnia-api…"
    railway init --name omnia-api --json
  fi
fi

# Ensure API service exists
if ! railway service list --json 2>/dev/null | grep -q '"name"'; then
  echo "Adding service omnia-api…"
  railway add --service omnia-api --json || true
fi
railway service link omnia-api 2>/dev/null || railway service link 2>/dev/null || true

# Mongo plugin (idempotent-ish: ignore if already present)
if ! railway service list --json 2>/dev/null | grep -qiE 'mongo|Mongo'; then
  echo "Adding MongoDB plugin…"
  railway add --database mongo --json
fi

# Railway Builder enum no longer includes DOCKERFILE; pin path explicitly.
if command -v python3 >/dev/null 2>&1; then
  python3 - <<'PY' || true
import json, os, subprocess, urllib.request
tok = os.environ.get("RAILWAY_API_TOKEN") or ""
if not tok:
    raise SystemExit(0)
# Resolve linked project/service/environment from CLI status JSON when possible
try:
    st = json.loads(subprocess.check_output(["railway", "status", "--json"], text=True))
except Exception:
    raise SystemExit(0)
project = (st.get("project") or {}).get("id") or st.get("projectId")
env = (st.get("environment") or {}).get("id") or st.get("environmentId")
svc = (st.get("service") or {}).get("id") or st.get("serviceId")
if not (project and env and svc):
    raise SystemExit(0)
payload = {
    "query": """mutation($environmentId:String,$serviceId:String!,$input:ServiceInstanceUpdateInput!){
      serviceInstanceUpdate(environmentId:$environmentId, serviceId:$serviceId, input:$input)
    }""",
    "variables": {
        "environmentId": env,
        "serviceId": svc,
        "input": {
            "dockerfilePath": "Dockerfile.railway",
            "healthcheckPath": "/api/health",
            "healthcheckTimeout": 120,
            "restartPolicyType": "ON_FAILURE",
            "restartPolicyMaxRetries": 5,
        },
    },
}
req = urllib.request.Request(
    "https://api.railway.app/graphql/v2",
    data=json.dumps(payload).encode(),
    headers={"Content-Type": "application/json", "Authorization": f"Bearer {tok}"},
    method="POST",
)
with urllib.request.urlopen(req, timeout=60) as r:
    r.read()
print("OK  pinned Dockerfile.railway + /api/health")
PY
fi

echo "Deploying (Dockerfile.railway)…"
railway up --ci --yes --service omnia-api || railway up --detach --yes --service omnia-api

echo "DONE — next:"
echo "  1) Link MONGO_URL on API service (reference to Mongo plugin)"
echo "  2) Set service variables + Generate domain → smoke /api/health"
echo "  3) Set OMNIA_API_PUBLIC_URL in vault Environment"
echo "  4) Cloudflare CNAME api → Railway"
echo "  5) «vai Vercel»"
