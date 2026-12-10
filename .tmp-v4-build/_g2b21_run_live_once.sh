#!/usr/bin/env bash
# G2B-21 single controlled live execution — no mongosh, no acquire, one tunnel attempt max.
set -euo pipefail
STAGING="/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build"
SCRIPT="${STAGING}/_g2b21_remote_tunnel_diag.py"
EXPECT="447e50ac6e28b27a726ac408dfc7491952d444b2a83223ecd0ca4f14115b9fb8"
OUT="/tmp/g2b21-tunnel-live"
mkdir -p "$OUT"
chmod 700 "$OUT"

obs="$(sha256sum "$SCRIPT" | awk '{print $1}')"
if [[ "$obs" != "$EXPECT" ]]; then
  echo "STOP:SCRIPT_SHA_MISMATCH observed=$obs expected=$EXPECT"
  exit 2
fi

# Port free check
if ss -ltn 2>/dev/null | grep -q ':27118 '; then
  echo "STOP:LOCAL_PORT_BUSY"
  exit 18
fi

export G2B21_OUT="$OUT"
export G2B21_ALLOW_LIVE_TUNNEL="1"
export G2B21_LIVE_AUTH='OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-21 — DIAGNOSI REMOTA E UN SOLO TENTATIVO DI CREAZIONE SSH TUNNEL RAILWAY PRODUCTION — NESSUNA QUERY, NESSUNA ACQUISIZIONE MONGODB'
# Explicitly NOT offline
unset G2B21_OFFLINE || true
unset G2B21_MOCK_TUNNEL || true
unset G2B21_MOCK_PREFLIGHT || true

echo "G2B21_LIVE_START $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "SCRIPT_SHA=$obs"
echo "OUT=$OUT"
set +e
python3 "$SCRIPT"
rc=$?
set -e
echo "G2B21_LIVE_END $(date -u +%Y-%m-%dT%H:%M:%SZ) rc=$rc"

# Copy result into staging if present
if [[ -f "$OUT/g2b21_result.json" ]]; then
  cp -f "$OUT/g2b21_result.json" "${STAGING}/g2b21_result.json"
  chmod 600 "${STAGING}/g2b21_result.json"
fi
# Also capture sanitized stdout/stderr already printed; dump result summary keys only
python3 - <<'PY'
import json
from pathlib import Path
p = Path("/tmp/g2b21-tunnel-live/g2b21_result.json")
if not p.exists():
    p = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/g2b21_result.json")
if p.exists():
    d = json.loads(p.read_text(encoding="utf-8"))
    conn = d.get("connection") or {}
    print("OVERALL", d.get("overall"))
    print("VERDICTS", json.dumps(d.get("verdicts"), ensure_ascii=False))
    print("KEY_STATUS", (d.get("keys_state") or {}).get("decision", {}).get("status"))
    print("ATTEMPTED", conn.get("attempted"), "ATTEMPTS", conn.get("attempts"), "RETRY", conn.get("retry"))
    print("LISTENER", conn.get("listener_ready"), "TCP", conn.get("tcp_ready"))
    print("CLEANUP", conn.get("cleanup"))
    print("MONGOSH", conn.get("mongosh_invoked"), d.get("mongosh"), "QUERY", conn.get("query_executed"), d.get("query"), "ACQUIRE", d.get("acquire"))
    print("LEFT_OPEN", conn.get("tunnel_left_open"))
    cmds = d.get("commands") or []
    print("COMMAND_NAMES", [c.get("name") for c in cmds])
    for c in cmds:
        if c.get("name") == "railway_connect_tunnel_only_ONCE":
            print("TUNNEL_ARGV", c.get("argv"))
            print("TUNNEL_RC", c.get("rc"))
            print("TUNNEL_CLASS", c.get("classification"))
else:
    print("NO_RESULT_JSON")
PY
exit "$rc"
