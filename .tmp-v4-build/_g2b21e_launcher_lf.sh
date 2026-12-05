#!/usr/bin/env bash
# G2B-21E launcher (LF-only) — vehicle that may later consume Founder G2B-21 auth.
# G2B-21E scope: create + static acceptance only. Do NOT run this file during G2B-21E.
# Does not modify _g2b21_remote_tunnel_diag.py. Single invocation. No retry.
set -euo pipefail

STAGING="/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build"
SCRIPT="${STAGING}/_g2b21_remote_tunnel_diag.py"
EXPECT_DIAG_SHA="447e50ac6e28b27a726ac408dfc7491952d444b2a83223ecd0ca4f14115b9fb8"
OUT="/tmp/g2b21-tunnel-live"
LOCAL_PORT="27118"

# Refuse accidental G2B-21E / dry static context from consuming live auth.
if [[ "${G2B21E_STATIC_ACCEPTANCE:-}" == "1" ]]; then
  echo "STOP:G2B21E_STATIC_ACCEPTANCE_NO_EXEC"
  exit 90
fi

obs="$(sha256sum "${SCRIPT}" | awk '{print $1}')"
if [[ "${obs}" != "${EXPECT_DIAG_SHA}" ]]; then
  echo "STOP:SCRIPT_SHA_MISMATCH observed=${obs} expected=${EXPECT_DIAG_SHA}"
  exit 2
fi

# Target lock (documentation + fail-closed reminders; real pins live in approved script).
# omnia-api / production / MongoDB / 27118 — must match approved diag constants.
if [[ "${LOCAL_PORT}" != "27118" ]]; then
  echo "STOP:PORT_LOCK"
  exit 18
fi

if command -v ss >/dev/null 2>&1; then
  if ss -ltn 2>/dev/null | grep -Eq ":${LOCAL_PORT}[[:space:]]"; then
    echo "STOP:LOCAL_PORT_BUSY"
    exit 18
  fi
fi

mkdir -p "${OUT}"
chmod 700 "${OUT}"

export G2B21_OUT="${OUT}"
export G2B21_ALLOW_LIVE_TUNNEL="1"
export G2B21_LIVE_AUTH='OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-21 — DIAGNOSI REMOTA E UN SOLO TENTATIVO DI CREAZIONE SSH TUNNEL RAILWAY PRODUCTION — NESSUNA QUERY, NESSUNA ACQUISIZIONE MONGODB'

# Live path only: clear offline/mock arms that would divert or confuse evidence.
unset G2B21_OFFLINE || true
unset G2B21_MOCK_TUNNEL || true
unset G2B21_MOCK_PREFLIGHT || true
unset G2B21_MOCK_KEYS_PERSONAL_RC || true
unset G2B21_MOCK_KEYS_WORKSPACE_RC || true
unset G2B21_MOCK_KEYS_PERSONAL_OUT || true
unset G2B21_MOCK_KEYS_WORKSPACE_OUT || true

echo "G2B21_LAUNCHER_START $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "LAUNCHER=G2B-21E"
echo "SCRIPT_SHA=${obs}"
echo "OUT=${OUT}"
echo "TARGET_LOCK=omnia-api/production/MongoDB/${LOCAL_PORT}"
echo "ATTEMPTS_MAX=1"
echo "RETRY=0"

# Exactly one invocation of the approved diagnostic script. No loop. No retry.
set +e
python3 "${SCRIPT}"
rc=$?
set -e

echo "G2B21_LAUNCHER_END $(date -u +%Y-%m-%dT%H:%M:%SZ) rc=${rc}"

if [[ -f "${OUT}/g2b21_result.json" ]]; then
  cp -f "${OUT}/g2b21_result.json" "${STAGING}/g2b21_result.json"
  chmod 600 "${STAGING}/g2b21_result.json"
fi

python3 - <<'PY'
import json
from pathlib import Path
p = Path("/tmp/g2b21-tunnel-live/g2b21_result.json")
if not p.exists():
    p = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/g2b21_result.json")
if not p.exists():
    print("NO_RESULT_JSON")
else:
    d = json.loads(p.read_text(encoding="utf-8"))
    conn = d.get("connection") or {}
    print("OVERALL", d.get("overall"))
    print("VERDICTS", json.dumps(d.get("verdicts"), ensure_ascii=False))
    print("KEY_STATUS", ((d.get("keys_state") or {}).get("decision") or {}).get("status"))
    print("ATTEMPTED", conn.get("attempted"), "ATTEMPTS", conn.get("attempts"), "RETRY", conn.get("retry"))
    print("LISTENER", conn.get("listener_ready"), "TCP", conn.get("tcp_ready"))
    print("CLEANUP", conn.get("cleanup"))
    print("MONGO_CLIENT_INVOKED", conn.get("mongosh_invoked"), d.get("mongosh"), "QUERY", conn.get("query_executed"), d.get("query"), "ACQUIRE", d.get("acquire"))
    print("LEFT_OPEN", conn.get("tunnel_left_open"))
    cmds = d.get("commands") or []
    print("COMMAND_NAMES", [c.get("name") for c in cmds])
    for c in cmds:
        if c.get("name") == "railway_connect_tunnel_only_ONCE":
            print("TUNNEL_ARGV", c.get("argv"))
            print("TUNNEL_RC", c.get("rc"))
            print("TUNNEL_CLASS", c.get("classification"))
PY

exit "${rc}"
