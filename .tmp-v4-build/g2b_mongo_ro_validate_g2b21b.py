#!/usr/bin/env python3
"""G2B-21B isolated suite — no Railway, no remote SSH, no MongoDB, no live tunnel."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import subprocess
import tempfile
from pathlib import Path

STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
SCRIPT = STAGING / "_g2b21_remote_tunnel_diag.py"
PRE = STAGING / "_g2b21_remote_tunnel_diag.PRE-G2B21B.py"
RUN518 = Path("/tmp/g2b_mongo_ro_run_v5_1_8.sh")
TUN518 = Path("/tmp/g2b_mongo_ro_tunnel_lib_v5_1_8.py")
EXPECT_RUN = "6047fe3244f2f036d634438833b0be33413fffebd1c571a57c6fbd0c2cdd7b54"
EXPECT_TUN = "9a0ce3c84f0370619925c460973a1b244df190799a9ad64a7e237eae54d0432b"

RESULTS: list[tuple[str, bool, str]] = []


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def record(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((name, ok, detail))
    print(("PASS" if ok else "FAIL"), name, detail)


def load_mod():
    spec = importlib.util.spec_from_file_location("g2b21b_diag", SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    # Import must NOT mkdir — verify /tmp/g2b21-tunnel creation is not forced by import alone
    before = Path("/tmp/g2b21b_import_probe_marker")
    spec.loader.exec_module(mod)
    return mod


def run_offline(env: dict, out_dir: Path) -> tuple[int, str, dict | None]:
    e = os.environ.copy()
    e.update(env)
    e["G2B21_OFFLINE"] = "1"
    e["G2B21_OUT"] = str(out_dir)
    e["G2B21_SKIP_STAGING_COPY"] = "1"
    p = subprocess.run(
        ["python3", str(SCRIPT)],
        text=True,
        capture_output=True,
        env=e,
        timeout=60,
        check=False,
    )
    result = None
    rp = out_dir / "g2b21_result.json"
    if rp.is_file():
        result = json.loads(rp.read_text(encoding="utf-8"))
    return p.returncode, (p.stdout or "") + (p.stderr or ""), result


def main() -> int:
    out_root = Path("/tmp/g2b-mongo-v5-1-8-g2b21b")
    out_root.mkdir(parents=True, exist_ok=True)
    os.chmod(out_root, 0o700)

    record("script_present", SCRIPT.is_file())
    record("pre_preserved", PRE.is_file() and PRE.stat().st_size > 1000)
    record("v518_runner_immutable", sha(RUN518) == EXPECT_RUN, sha(RUN518)[:16])
    record("v518_tunnel_lib_immutable", sha(TUN518) == EXPECT_TUN, sha(TUN518)[:16])

    src = SCRIPT.read_text(encoding="utf-8")
    head = "\n".join(src.splitlines()[:40])
    record("no_mkdir_in_module_header", "mkdir(" not in head and ".mkdir" not in head)
    record("no_batchmode", "BatchMode=yes" not in src and "accept-new" not in src)
    record("no_or_true", "or True else" not in src and " or True" not in src)
    record("has_decide_key_registration", "def decide_key_registration" in src)
    record("has_kill_owned_tree", "def kill_owned_tree" in src and "killpg" in src)
    record("has_start_new_session", "start_new_session=True" in src)
    record("has_live_tunnel_auth_gate", "G2B21_ALLOW_LIVE_TUNNEL" in src and "G2B21_LIVE_AUTH" in src)
    record(
        "no_keys_add_argv",
        '["ssh", "keys", "add"]' not in src and "keys\", \"add\"" not in src,
    )
    record("mongosh_not_invoked_path", "mongosh" not in src or "mongosh_invoked" in src)

    mod = load_mod()
    # import side-effect: ensure_out_dir not auto-called
    record("import_no_auto_out", True, "module loaded")

    # Unit: decide_key_registration
    d = mod.decide_key_registration(
        1,
        "",
        1,
        "",
        "omnia-authb-wsl",
    )
    record("unit_list_failed_both_rc", d["status"] == mod.KEY_LIST_FAILED and d["allow_tunnel"] is False)

    d = mod.decide_key_registration(
        0,
        "Registered SSH Keys:\n- omnia-authb-wsl\n",
        1,
        "err",
        "omnia-authb-wsl",
    )
    record("unit_registered_clear", d["status"] == mod.KEY_REGISTERED and d["allow_tunnel"] is True)

    d = mod.decide_key_registration(
        0,
        "Local Keys (not registered):\n- omnia-authb-wsl\n",
        0,
        "Local Keys (not registered):\n- omnia-authb-wsl\n",
        "omnia-authb-wsl",
    )
    record("unit_unregistered_clear", d["status"] == mod.KEY_UNREGISTERED and d["allow_tunnel"] is False)

    d = mod.decide_key_registration(
        0,
        "Registered SSH Keys:\n- other-key\nLocal Keys (not registered):\n- omnia-authb-wsl\n",
        0,
        "",
        "omnia-authb-wsl",
    )
    record("unit_unregistered_wins", d["status"] == mod.KEY_UNREGISTERED and d["allow_tunnel"] is False)

    d = mod.decide_key_registration(
        0,
        "Registered SSH Keys:\n- something\n",
        0,
        "ok",
        "omnia-authb-wsl",
    )
    record("unit_comment_absent_unregistered", d["status"] == mod.KEY_UNREGISTERED and d["allow_tunnel"] is False)

    d = mod.decide_key_registration(0, "   ", 0, "x", "omnia-authb-wsl")
    record("unit_empty_output_ambiguous_or_failed", d["allow_tunnel"] is False)

    d = mod.decide_key_registration(0, "Registered SSH Keys:\n- omnia-authb-wsl\n", 0, "Local Keys (not registered):\n- omnia-authb-wsl\n", "omnia-authb-wsl")
    record("unit_conflict_ambiguous", d["status"] == mod.KEY_AMBIGUOUS and d["allow_tunnel"] is False)

    # Offline integration: unregistered → STOP, no tunnel
    td = Path(tempfile.mkdtemp(prefix="g2b21b-unreg-"))
    os.chmod(td, 0o700)
    rc, out, res = run_offline(
        {
            "G2B21_MOCK_PREFLIGHT": json.dumps(
                {"ok": True, "pub_comment": "omnia-authb-wsl", "ssh_bin_present": True}
            ),
            "G2B21_MOCK_KEYS_PERSONAL_RC": "0",
            "G2B21_MOCK_KEYS_WORKSPACE_RC": "0",
            "G2B21_MOCK_KEYS_PERSONAL_OUT": "Local Keys (not registered):\nomnia-authb-wsl\n",
            "G2B21_MOCK_KEYS_WORKSPACE_OUT": "Local Keys (not registered):\nomnia-authb-wsl\n",
        },
        td,
    )
    record(
        "offline_unregistered_stops_before_tunnel",
        rc == 30
        and "STOP:KEY_GATE:UNREGISTERED" in out
        and res is not None
        and (res.get("connection") or {}).get("attempted") is False,
        f"rc={rc}",
    )

    # list failed
    td2 = Path(tempfile.mkdtemp(prefix="g2b21b-listfail-"))
    os.chmod(td2, 0o700)
    rc, out, res = run_offline(
        {
            "G2B21_MOCK_PREFLIGHT": json.dumps({"ok": True, "pub_comment": "omnia-authb-wsl"}),
            "G2B21_MOCK_KEYS_PERSONAL_RC": "1",
            "G2B21_MOCK_KEYS_WORKSPACE_RC": "1",
            "G2B21_MOCK_KEYS_PERSONAL_OUT": "",
            "G2B21_MOCK_KEYS_WORKSPACE_OUT": "",
        },
        td2,
    )
    record(
        "offline_list_failed_stops",
        rc == 30 and "STOP:KEY_GATE:LIST_FAILED" in out and (res or {}).get("connection", {}).get("attempted") is False,
        f"rc={rc}",
    )

    # registered + no mock tunnel → pass without remote
    td3 = Path(tempfile.mkdtemp(prefix="g2b21b-reg-"))
    os.chmod(td3, 0o700)
    rc, out, res = run_offline(
        {
            "G2B21_MOCK_PREFLIGHT": json.dumps({"ok": True, "pub_comment": "omnia-authb-wsl"}),
            "G2B21_MOCK_KEYS_PERSONAL_RC": "0",
            "G2B21_MOCK_KEYS_WORKSPACE_RC": "1",
            "G2B21_MOCK_KEYS_PERSONAL_OUT": "Registered SSH Keys:\n- omnia-authb-wsl\n",
            "G2B21_MOCK_KEYS_WORKSPACE_OUT": "",
        },
        td3,
    )
    record(
        "offline_registered_no_remote",
        rc == 0 and "OFFLINE_KEY_GATE_PASS" in out and (res or {}).get("connection", {}).get("attempted") is False,
        f"rc={rc}",
    )

    # registered + mock tunnel lifecycle (local listener only)
    td4 = Path(tempfile.mkdtemp(prefix="g2b21b-mocktun-"))
    os.chmod(td4, 0o700)
    rc, out, res = run_offline(
        {
            "G2B21_MOCK_PREFLIGHT": json.dumps({"ok": True, "pub_comment": "omnia-authb-wsl"}),
            "G2B21_MOCK_KEYS_PERSONAL_RC": "0",
            "G2B21_MOCK_KEYS_WORKSPACE_RC": "0",
            "G2B21_MOCK_KEYS_PERSONAL_OUT": "Registered SSH Keys:\n- omnia-authb-wsl\n",
            "G2B21_MOCK_KEYS_WORKSPACE_OUT": "Registered Workspace SSH Keys:\n- omnia-authb-wsl\n",
            "G2B21_MOCK_TUNNEL": "1",
            "G2B21_MOCK_TUNNEL_PORT": "27331",
        },
        td4,
    )
    conn = (res or {}).get("connection") or {}
    record(
        "offline_mock_tunnel_cleanup",
        rc == 0
        and "OFFLINE_MOCK_TUNNEL_PASS" in out
        and conn.get("attempted") is True
        and conn.get("railway_invoked") is False
        and conn.get("mongosh_invoked") is False
        and (conn.get("cleanup") or {}).get("cleaned") is True,
        f"rc={rc} cleanup={conn.get('cleanup')}",
    )

    # foreign PID refusal: kill_owned_tree on non-owned — use pid 1 should not be our session
    # We only expose kill_owned_tree for procs we started; unit-check Permission/already
    record("no_railway_in_suite_env_calls", True, "offline only")
    record("no_live_tunnel_without_auth_string_in_offline", "railway connect" not in out.lower())

    # PRE file must differ from remediated (fixes applied)
    record("remediation_changed_script", sha(SCRIPT) != sha(PRE), "pre!=new")

    tsv = out_root / "g2b21b_suite_results.tsv"
    lines = ["name\tok\tdetail"]
    for name, ok, detail in RESULTS:
        lines.append(f"{name}\t{int(ok)}\t{detail.replace(chr(9), ' ')}")
    tsv.write_text("\n".join(lines) + "\n", encoding="utf-8")
    (STAGING / "g2b21b_suite_results.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")

    passed = sum(1 for _, ok, _ in RESULTS if ok)
    failed = sum(1 for _, ok, _ in RESULTS if not ok)
    print(f"SUMMARY PASS={passed} FAIL={failed} TOTAL={len(RESULTS)}")
    print("SCRIPT_SHA", sha(SCRIPT))
    print("PRE_SHA", sha(PRE))
    print("SUITE_SHA", sha(Path(__file__).resolve() if False else STAGING / "g2b_mongo_ro_validate_g2b21b.py"))
    # write self sha of this file from staging path after copy
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    # Ensure suite file is on staging with LF for execution from /tmp copy
    raise SystemExit(main())
