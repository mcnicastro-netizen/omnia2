#!/usr/bin/env python3
"""Install G2B-20 V5.1.8 package into /tmp and staging. Does not overwrite V5.1.7."""
from __future__ import annotations

import hashlib
import re
import shutil
from pathlib import Path

STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
TMP = Path("/tmp")

TUNNEL_SRC = STAGING / "g2b_mongo_ro_tunnel_lib_v5_1_8.py"
RUN_V517 = TMP / "g2b_mongo_ro_run_v5_1_7.sh"
LIVE_V517 = TMP / "g2b_mongo_ro_live_exec_lib_v5_1_7.py"

EXPECT_V517 = "3fa6390097cde986983d36b52722200ee40f87fec53fc52d1afb2b4e8ac78805"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write_lf(path: Path, text: str, mode: int = 0o700) -> str:
    data = text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
    path.write_bytes(data)
    path.chmod(mode)
    return hashlib.sha256(data).hexdigest()


def build_live_lib() -> str:
    text = LIVE_V517.read_text(encoding="utf-8")
    text = text.replace(
        '"""G2B-17 LIVE_EXEC / connection-readiness library — mock only, no network.\n\n'
        "Extends G2B-16. Does not invoke railway/mongosh binaries.\n"
        '"""',
        '"""G2B-20 LIVE_EXEC library V5.1.8 — extends G2B-17; mock only, no network.\n\n'
        "Adds tunnel-only planned cmdline. Does not invoke railway/mongosh.\n"
        '"""',
    )
    # Replace planned_connect_cmdline to include tunnel-only plan
    old = '''def planned_connect_cmdline(agg_js: str, railway_bin: str = "railway") -> dict:
    """Document exact future remote commands — never executed here."""
    return {
        "railway": [railway_bin, "connect", "MongoDB"],
        "mongosh_load": ["mongosh", "--quiet"],
        "stdin": f'load("{agg_js}")\\n',
        "db_locked": "omnia",
        "service_locked": "MongoDB",
        "railway_bin": railway_bin,
        "executed": False,
    }'''
    new = '''def planned_connect_cmdline(agg_js: str, railway_bin: str = "railway") -> dict:
    """Document exact future remote commands — never executed here."""
    return {
        "railway": [railway_bin, "connect", "MongoDB"],
        "railway_tunnel_only": [
            railway_bin,
            "connect",
            "MongoDB",
            "--project",
            "1b31e62e-7ba7-4082-b643-72d221ee7fbe",
            "--environment",
            "production",
            "--tunnel-only",
            "-P",
            "27118",
        ],
        "mongosh_load": ["mongosh", "--quiet"],
        "stdin": f'load("{agg_js}")\\n',
        "db_locked": "omnia",
        "service_locked": "MongoDB",
        "railway_bin": railway_bin,
        "executed": False,
        "note": "tunnel-only is the RO channel-verify path; acquire still uses stdin load(agg)",
    }'''
    if old not in text:
        raise SystemExit("planned_connect_cmdline block not found in V5.1.7 live lib")
    text = text.replace(old, new, 1)
    dest = TMP / "g2b_mongo_ro_live_exec_lib_v5_1_8.py"
    h = write_lf(dest, text, 0o600)
    shutil.copy2(dest, STAGING / dest.name)
    return h


def build_runner() -> str:
    text = RUN_V517.read_text(encoding="utf-8")
    if sha(RUN_V517) != EXPECT_V517:
        raise SystemExit("V5.1.7 runner hash mismatch — refuse to derive V5.1.8")

    text = text.replace(
        "# G2-B-MONGO-RO-AGG runner V5.1.7 (G2B-17) — Railway CLI resolve + remote-exec readiness.\n"
        "# Preserves V5.1.6. Uses V5.1.4 helpers unchanged. Never runs railway/mongosh network connect.\n",
        "# G2-B-MONGO-RO-AGG runner V5.1.8 (G2B-20) — SSH tunnel controller + preflight.\n"
        "# Preserves V5.1.7. Uses V5.1.4 helpers unchanged. Never runs railway/mongosh network connect.\n",
    )
    text = text.replace(
        "# Actual remote connect remains blocked without future auth (REMOTE_CONNECT_BLOCKED).\n",
        "# Actual remote connect/tunnel remains blocked without future auth\n"
        "# (REMOTE_CONNECT_BLOCKED / TUNNEL_EXEC_BLOCKED).\n",
    )
    text = text.replace(
        "OUT=/tmp/g2b-mongo-v5-1-7\n",
        "OUT=/tmp/g2b-mongo-v5-1-8\n",
    )
    text = text.replace(
        "LIVE_LIB=${G2B_LIVE_LIB:-/tmp/g2b_mongo_ro_live_exec_lib_v5_1_7.py}\n"
        "RAIL_RESOLVE=${G2B_RAIL_RESOLVE:-/tmp/g2b_mongo_ro_rail_cli_resolve_v5_1_7.py}\n",
        "LIVE_LIB=${G2B_LIVE_LIB:-/tmp/g2b_mongo_ro_live_exec_lib_v5_1_8.py}\n"
        "RAIL_RESOLVE=${G2B_RAIL_RESOLVE:-/tmp/g2b_mongo_ro_rail_cli_resolve_v5_1_7.py}\n"
        "TUNNEL_LIB=${G2B_TUNNEL_LIB:-/tmp/g2b_mongo_ro_tunnel_lib_v5_1_8.py}\n",
    )

    # Extend preflight to require tunnel lib
    text = text.replace(
        '  require_file "$RAIL_RESOLVE"\n'
        "  assert_v514_helpers\n"
        "}\n",
        '  require_file "$RAIL_RESOLVE"\n'
        '  require_file "$TUNNEL_LIB"\n'
        "  assert_v514_helpers\n"
        "}\n",
    )

    # Insert SSH preflight + tunnel mock helpers before remote_connect_exec
    insert = r'''
ssh_tunnel_preflight() {
  # Local only: PATH + key files. Never contacts Railway.
  local json
  if ! json=$(python3 "$TUNNEL_LIB" preflight 2>/dev/null); then
    die "SSH_PREFLIGHT_FAIL"
  fi
  printf '%s\n' "$json" >"$OUT/ssh_preflight.json"
  python3 - "$OUT/ssh_preflight.json" <<'PY' >/dev/null || die "SSH_PREFLIGHT_FAIL"
import json,sys
r=json.load(open(sys.argv[1],encoding="utf-8"))
assert r.get("ok") is True
assert r.get("ssh_bin_present") is True
assert r.get("pub_present") is True
assert r.get("priv_present") is True
assert r.get("priv_mode_ok") is True
PY
}

run_tunnel_mock() {
  local sim=${G2B_TUNNEL_SIMULATE:-ok}
  local port=${G2B_TUNNEL_PORT:-27118}
  local tmo=${G2B_TUNNEL_READY_TIMEOUT_S:-20}
  local service=${G2B_RAILWAY_SERVICE:-MongoDB}
  local project=${G2B_TARGET_PROJECT:-omnia-api}
  local envname=${G2B_TARGET_ENV:-production}
  set +e
  python3 "$TUNNEL_LIB" mock --out "$OUT" --simulate "$sim" --port "$port" \
    --timeout "$tmo" --service "$service" --project "$project" --env "$envname"
  local rc=$?
  set -e
  [[ -f "$OUT/tunnel_result.json" ]] || die "TUNNEL_RESULT_MISSING"
  [[ -f "$OUT/tunnel_meta.txt" ]] || die "TUNNEL_META_MISSING"
  grep -q 'railway_invoked=no' "$OUT/tunnel_meta.txt" || die "TUNNEL_META_INVALID"
  grep -q 'mongosh_invoked=no' "$OUT/tunnel_meta.txt" || die "TUNNEL_META_INVALID"
  grep -q 'network=no' "$OUT/tunnel_meta.txt" || die "TUNNEL_META_INVALID"
  grep -q 'acquired=no' "$OUT/tunnel_meta.txt" || die "TUNNEL_META_INVALID"
  case "$sim" in
    ok|interrupt)
      grep -q 'ok=yes' "$OUT/tunnel_meta.txt" || die "TUNNEL_MOCK_FAIL"
      [[ $rc -eq 0 ]] || die "TUNNEL_MOCK_FAIL"
      ;;
    foreign_pid)
      grep -q 'stop=FOREIGN_PID_REFUSED' "$OUT/tunnel_meta.txt" || die "TUNNEL_MOCK_FAIL"
      ;;
    *)
      grep -q 'ok=no' "$OUT/tunnel_meta.txt" || die "TUNNEL_MOCK_FAIL"
      ;;
  esac
}

'''
    needle = "# Remote-exec readiness — verifies CLI + writes plan. Never runs railway/mongosh connect.\n"
    if needle not in text:
        raise SystemExit("remote_connect_exec marker missing")
    text = text.replace(needle, insert + needle, 1)

    # Inside remote_connect_exec: add SSH preflight (skippable), tunnel plan, and TUNNEL_EXEC block
    text = text.replace(
        "  if [[ \"${G2B_SKIP_CLI_CHECK:-0}\" != \"1\" ]]; then\n"
        "    command -v mongosh >/dev/null 2>&1 || die \"MONGOSH_MISSING\"\n"
        "  fi\n"
        "\n"
        "  # Plan uses absolute resolved railway path (not bare PATH name)\n"
        '  python3 "$LIVE_LIB" planned-cmdline "$AGG_JS" "$RAILWAY_BIN" >"$OUT/planned_connect.json"\n',
        "  if [[ \"${G2B_SKIP_CLI_CHECK:-0}\" != \"1\" ]]; then\n"
        "    command -v mongosh >/dev/null 2>&1 || die \"MONGOSH_MISSING\"\n"
        "    if [[ \"${G2B_SKIP_SSH_PREFLIGHT:-0}\" != \"1\" ]]; then\n"
        "      ssh_tunnel_preflight\n"
        "    fi\n"
        "  fi\n"
        "\n"
        "  # Plan uses absolute resolved railway path (not bare PATH name)\n"
        '  python3 "$LIVE_LIB" planned-cmdline "$AGG_JS" "$RAILWAY_BIN" >"$OUT/planned_connect.json"\n'
        '  python3 "$TUNNEL_LIB" plan --railway-bin "$RAILWAY_BIN" >"$OUT/planned_tunnel.json"\n',
    )

    text = text.replace(
        '    "railway_bin=${RAILWAY_BIN}" \\\n'
        '    >"$OUT/op_meta.txt"\n'
        "\n"
        "  # Actual connect still requires future Founder authorization beyond G2B-17.\n"
        "  # G2B_REMOTE_CONNECT_EXEC=1 alone is insufficient without that future auth step;\n"
        "  # this binary never execs railway connect.\n"
        '  if [[ "${G2B_REMOTE_CONNECT_EXEC:-0}" == "1" ]]; then\n'
        '    die "REMOTE_CONNECT_BLOCKED"\n'
        "  fi\n"
        "  # Readiness complete: CLI resolved, plan written, no remote invoke.\n"
        "  return 0\n"
        "}\n",
        '    "railway_bin=${RAILWAY_BIN}" \\\n'
        '    "tunnel_controller=v5_1_8" \\\n'
        '    >"$OUT/op_meta.txt"\n'
        "\n"
        "  # Optional local mock tunnel lifecycle (no Railway network).\n"
        '  if [[ "${G2B_TUNNEL_BACKEND:-}" == "mock" ]]; then\n'
        "    run_tunnel_mock\n"
        "  fi\n"
        "\n"
        "  # Actual connect/tunnel still requires future Founder authorization.\n"
        "  # G2B_REMOTE_CONNECT_EXEC / G2B_TUNNEL_EXEC alone are insufficient;\n"
        "  # this binary never execs railway connect.\n"
        '  if [[ "${G2B_REMOTE_CONNECT_EXEC:-0}" == "1" ]]; then\n'
        '    die "REMOTE_CONNECT_BLOCKED"\n'
        "  fi\n"
        '  if [[ "${G2B_TUNNEL_EXEC:-0}" == "1" ]]; then\n'
        '    die "TUNNEL_EXEC_BLOCKED"\n'
        "  fi\n"
        "  # Readiness complete: CLI resolved, plan written, no remote invoke.\n"
        "  return 0\n"
        "}\n",
    )

    dest = TMP / "g2b_mongo_ro_run_v5_1_8.sh"
    h = write_lf(dest, text, 0o700)
    shutil.copy2(dest, STAGING / dest.name)
    return h


def main() -> None:
    if not TUNNEL_SRC.is_file():
        raise SystemExit("tunnel lib missing in staging")
    # normalize + install tunnel lib
    ttext = TUNNEL_SRC.read_text(encoding="utf-8")
    th = write_lf(TMP / "g2b_mongo_ro_tunnel_lib_v5_1_8.py", ttext, 0o600)
    write_lf(STAGING / "g2b_mongo_ro_tunnel_lib_v5_1_8.py", ttext, 0o600)

    lh = build_live_lib()
    rh = build_runner()
    print("TUNNEL", th)
    print("LIVE", lh)
    print("RUNNER", rh)
    print("V517_PRESERVED", sha(RUN_V517) == EXPECT_V517)


if __name__ == "__main__":
    main()
