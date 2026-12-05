#!/usr/bin/env python3
"""G2B-21E: install LF-only launcher + static validator. No remote exec."""
from __future__ import annotations

import hashlib
from pathlib import Path

STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
EXPECT_DIAG = "447e50ac6e28b27a726ac408dfc7491952d444b2a83223ecd0ca4f14115b9fb8"
AUTH = (
    "OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-21 — DIAGNOSI REMOTA E UN SOLO "
    "TENTATIVO DI CREAZIONE SSH TUNNEL RAILWAY PRODUCTION — NESSUNA QUERY, "
    "NESSUNA ACQUISIZIONE MONGODB"
)

LAUNCHER = r'''#!/usr/bin/env bash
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
'''

VALIDATOR = r'''#!/usr/bin/env python3
"""G2B-21E static acceptance for LF launcher. Local only. No Railway. No tunnel exec."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
LAUNCHER = STAGING / "_g2b21e_launcher_lf.sh"
DIAG = STAGING / "_g2b21_remote_tunnel_diag.py"
OLD_WRAPPER = STAGING / "_g2b21_run_live_once.sh"
EXPECT_DIAG = "447e50ac6e28b27a726ac408dfc7491952d444b2a83223ecd0ca4f14115b9fb8"
EXPECT_RUN = "6047fe3244f2f036d634438833b0be33413fffebd1c571a57c6fbd0c2cdd7b54"
EXPECT_TUN = "9a0ce3c84f0370619925c460973a1b244df190799a9ad64a7e237eae54d0432b"
AUTH = (
    "OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-21 — DIAGNOSI REMOTA E UN SOLO "
    "TENTATIVO DI CREAZIONE SSH TUNNEL RAILWAY PRODUCTION — NESSUNA QUERY, "
    "NESSUNA ACQUISIZIONE MONGODB"
)
RESULTS: list[tuple[str, bool, str]] = []


def record(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((name, ok, detail))
    status = "PASS" if ok else "FAIL"
    print(f"{status}\t{name}\t{detail}")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    raw = LAUNCHER.read_bytes()
    text = raw.decode("utf-8")
    diag_sha = sha(DIAG)
    launch_sha = sha(LAUNCHER)

    record("launcher_exists", LAUNCHER.is_file(), str(LAUNCHER))
    record("launcher_lf_only", b"\r" not in raw, f"cr_count={raw.count(b'\\r')}")
    record("launcher_shebang", text.startswith("#!/usr/bin/env bash\n"), text.split("\n", 1)[0])
    record("diag_unchanged", diag_sha == EXPECT_DIAG, diag_sha)
    record(
        "launcher_pins_diag_sha",
        EXPECT_DIAG in text and "EXPECT_DIAG_SHA=" in text,
        "pin present",
    )
    record(
        "arm_allow_live",
        'G2B21_ALLOW_LIVE_TUNNEL="1"' in text or "G2B21_ALLOW_LIVE_TUNNEL=1" in text,
        "export arm",
    )
    # Exact auth string inside single quotes for bash
    record("arm_auth_exact", AUTH in text, "formula G2B-21")
    record(
        "not_g2b_live_exec_runner_flag",
        "G2B_LIVE_EXEC" not in text,
        "no runner confusion flag",
    )
    record("unsets_offline", "unset G2B21_OFFLINE" in text, "")
    record("unsets_mock_tunnel", "unset G2B21_MOCK_TUNNEL" in text, "")
    record("single_python_invoke", text.count('python3 "${SCRIPT}"') == 1, "count")
    record("no_retry_loop", "while " not in text and "until " not in text, "no while/until")
    record("attempts_max_declared", "ATTEMPTS_MAX=1" in text and "RETRY=0" in text, "")
    record("target_lock_port_27118", 'LOCAL_PORT="27118"' in text, "")
    record(
        "target_lock_banner",
        "omnia-api/production/MongoDB/27118" in text or "omnia-api/production/MongoDB/${LOCAL_PORT}" in text,
        "",
    )
    # JSON field names may mention mongosh_invoked; forbid invoking the binary as a command.
    record(
        "no_mongosh_command",
        not re.search(r"(^|[\s;|&])mongosh([\s;|&]|$)", text, re.M),
        "no mongosh binary invoke",
    )
    record(
        "no_mongo_uri_or_query_tools",
        "aggregate" not in text and "load(agg)" not in text and "mongosh " not in text,
        "",
    )
    record("no_keys_add", "ssh keys add" not in text and "keys add" not in text, "")
    record("static_guard", "G2B21E_STATIC_ACCEPTANCE" in text and "exit 90" in text, "")
    record("invokes_approved_script_only", "_g2b21_remote_tunnel_diag.py" in text, "")
    record("does_not_rewrite_diag", "sed " not in text and "truncate" not in text, "")
    record(
        "old_crlf_wrapper_not_used",
        "_g2b21_run_live_once.sh" not in text,
        "superseded path absent",
    )

    diag_txt = DIAG.read_text(encoding="utf-8")
    record(
        "diag_live_auth_gate_present",
        "G2B21_ALLOW_LIVE_TUNNEL" in diag_txt and "G2B21_LIVE_AUTH" in diag_txt,
        "gate symbols",
    )
    m = re.search(
        r'expected_live_auth = \(\s*"([^"]+)"\s*"([^"]+)"\s*"([^"]+)"\s*\)',
        diag_txt,
    )
    if m:
        diag_auth = m.group(1) + m.group(2) + m.group(3)
        record(
            "launcher_auth_matches_diag",
            diag_auth == AUTH and AUTH in text,
            diag_auth[:56] + "...",
        )
    else:
        record("launcher_auth_matches_diag", False, "parse_failed")

    # V5.1.8 pins unchanged (not launched here)
    run_p = STAGING / "g2b_mongo_ro_run_v5_1_8.sh"
    tun_p = STAGING / "g2b_mongo_ro_tunnel_lib_v5_1_8.py"
    record("v518_runner_pin", sha(run_p) == EXPECT_RUN, sha(run_p))
    record("v518_tunnel_pin", sha(tun_p) == EXPECT_TUN, sha(tun_p))

    # Local non-remote exercise: bash -n syntax check (no exec of body remote path)
    syn = subprocess.run(
        ["bash", "-n", str(LAUNCHER)],
        text=True,
        capture_output=True,
        check=False,
    )
    record("bash_syntax_n", syn.returncode == 0, (syn.stderr or syn.stdout or "")[:200])

    # Static-acceptance guard path: execute launcher ONLY with guard env → must exit 90
    # without calling python diag / railway. This is local and does not consume G2B-21.
    guarded = subprocess.run(
        ["bash", str(LAUNCHER)],
        text=True,
        capture_output=True,
        check=False,
        env={
            "PATH": "/usr/bin:/bin",
            "HOME": "/tmp",
            "G2B21E_STATIC_ACCEPTANCE": "1",
        },
    )
    out = (guarded.stdout or "") + (guarded.stderr or "")
    record(
        "static_guard_blocks_exec",
        guarded.returncode == 90 and "STOP:G2B21E_STATIC_ACCEPTANCE_NO_EXEC" in out,
        f"rc={guarded.returncode}",
    )
    record(
        "static_guard_no_diag_run",
        "G2B21_LAUNCHER_START" not in out and "SCRIPT_SHA=" not in out,
        "stopped before arming path",
    )

    # Old wrapper CRLF contrast (informational, not a hard dep)
    if OLD_WRAPPER.is_file():
        old = OLD_WRAPPER.read_bytes()
        record(
            "old_wrapper_has_crlf_contrast",
            b"\r" in old and b"\r" not in raw,
            f"old_cr={old.count(b'\\r')} new_cr={raw.count(b'\\r')}",
        )

    passed = sum(1 for _, ok, _ in RESULTS if ok)
    failed = sum(1 for _, ok, _ in RESULTS if not ok)
    tsv = STAGING / "g2b21e_suite_results.tsv"
    lines = ["id\tresult\tdetail"]
    for i, (name, ok, detail) in enumerate(RESULTS, 1):
        lines.append(f"T{i:02d}\t{'PASS' if ok else 'FAIL'}\t{name}:{detail}")
    tsv.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

    meta = {
        "launcher_sha256": launch_sha,
        "diag_sha256": diag_sha,
        "diag_match_g2b21c": diag_sha == EXPECT_DIAG,
        "passed": passed,
        "failed": failed,
        "total": len(RESULTS),
        "remote_executed": False,
        "tunnel_executed": False,
        "g2b21_auth_consumed": False,
    }
    (STAGING / "g2b21e_static_result.json").write_text(
        json.dumps(meta, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps(meta, indent=2))
    print(f"SUITE {passed}/{len(RESULTS)} PASS failed={failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
'''


def write_lf(path: Path, content: str) -> str:
    data = content.replace("\r\n", "\n").replace("\r", "\n")
    if not data.endswith("\n"):
        data += "\n"
    path.write_bytes(data.encode("utf-8"))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    # Refuse if diag drifted
    diag = STAGING / "_g2b21_remote_tunnel_diag.py"
    dsha = hashlib.sha256(diag.read_bytes()).hexdigest()
    if dsha != EXPECT_DIAG:
        print("STOP:DIAG_SHA_MISMATCH", dsha)
        return 2

    launch_path = STAGING / "_g2b21e_launcher_lf.sh"
    val_path = STAGING / "g2b_mongo_ro_validate_g2b21e.py"
    lsha = write_lf(launch_path, LAUNCHER)
    vsha = write_lf(val_path, VALIDATOR)
    launch_path.chmod(0o755)
    val_path.chmod(0o755)
    # Prove LF
    assert b"\r" not in launch_path.read_bytes()
    assert b"\r" not in val_path.read_bytes()
    # Auth embedded
    assert AUTH in launch_path.read_text(encoding="utf-8")
    print("DIAG_SHA", dsha)
    print("LAUNCHER_SHA", lsha)
    print("VALIDATOR_SHA", vsha)
    print("INSTALL_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
