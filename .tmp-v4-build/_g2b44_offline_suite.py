#!/usr/bin/env python3
"""G2B-44 offline suite — no Railway/SSH remote, no mongosh live."""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path
from unittest import mock

STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
SCRIPT = STAGING / "_g2b44_direct_ssh_once.py"
ACQ = STAGING / "_g2b22_acquire_once.py"
HELPERS = STAGING / "_g2b38_fake_tunnel_helpers.py"
OUT = Path("/tmp/g2b44-offline")
RESULTS: list[dict] = []


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(mod)
    return mod


g2b44 = load(SCRIPT, "g2b44_direct_ssh")
acq = load(ACQ, "g2b22_acq")
helpers = load(HELPERS, "g2b38_helpers")


def record(tid: str, ok: bool, **kw):
    RESULTS.append({"id": tid, "ok": ok, **kw})
    print(tid, "PASS" if ok else "FAIL", kw.get("detail", ""))


def t01_argv_shape():
    # Placeholder SI UUID for argv shape only — NOT a real MongoDB SI id.
    fake_si = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
    argv = g2b44.build_ssh_argv(fake_si)
    rejected = False
    try:
        g2b44.build_ssh_argv(g2b44.MONGO_SERVICE_ID)
    except ValueError:
        rejected = True
    key_abs = str(g2b44.SSH_KEY.resolve())
    ok = (
        argv[0] == "ssh"
        and "-N" in argv
        and "-L" in argv
        and f"127.0.0.1:27118:127.0.0.1:27017" in argv
        and f"{fake_si}@ssh.railway.com" in argv
        and "ExitOnForwardFailure=yes" in argv
        and "BatchMode=yes" in argv
        and "IdentitiesOnly=yes" in argv
        and "-i" in argv
        and key_abs in argv
        and argv[argv.index("-i") + 1] == key_abs
        and argv[0] != "railway"
        and "connect" not in argv
        and rejected
        and g2b44.MONGO_SERVICE_ID not in " ".join(argv)
    )
    record("T01", ok, detail="explicit_-i_IdentitiesOnly=" + str(ok))


def t02_no_railway_connect_in_source():
    src = SCRIPT.read_text(encoding="utf-8")
    tree = ast.parse(src)
    # Fail if any Call invokes railway CLI with literal "connect" arg
    connect_calls = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        # look for list/tuple args containing string "connect" near Popen/run of RAIL
        for arg in list(node.args) + [kw.value for kw in node.keywords]:
            if isinstance(arg, (ast.List, ast.Tuple)):
                lits = [
                    el.value
                    for el in arg.elts
                    if isinstance(el, ast.Constant) and isinstance(el.value, str)
                ]
                if "connect" in lits:
                    connect_calls.append(lits)
    ok = (
        "build_ssh_argv" in src
        and '"railway_connect_invoked": False' in src
        and not connect_calls
        and "subprocess.Popen(\n            ssh_argv" in src
    )
    record("T02", ok, detail=f"connect_calls={connect_calls}")


def t03_single_mongosh_quit():
    src = SCRIPT.read_text(encoding="utf-8")
    n = len(re.findall(r'\["mongosh", uri, "--norc", "--quiet", "--eval", "quit\(0\)"\]', src))
    ok = n == 1 and src.count('subprocess.run(\n                ["mongosh"') == 1
    record("T03", ok, detail=f"mongosh_live_invocations={n}")


def t04_retry_zero():
    src = SCRIPT.read_text(encoding="utf-8")
    ok = '"retry": False' in src and '"attempts_tunnel": 1' in src and '"attempts_mongosh": 1' in src
    record("T04", ok, detail="retry_false_attempts_1")


def t05_hold_default_12():
    ok = g2b44.HOLD_S_DEFAULT == 12.0
    record("T05", ok, detail=str(g2b44.HOLD_S_DEFAULT))


def t06_ssh_user_requires_service_instance_id():
    """G2B-44C: no default SI; Service ID / deployment / runtime rejected."""
    env_backup = os.environ.get("G2B44_SSH_USER")
    try:
        os.environ.pop("G2B44_SSH_USER", None)
        missing = g2b44.resolve_ssh_user()
        os.environ["G2B44_SSH_USER"] = g2b44.MONGO_SERVICE_ID
        as_service = g2b44.resolve_ssh_user()
        os.environ["G2B44_SSH_USER"] = g2b44.MONGO_DEPLOYMENT_ID
        as_deploy = g2b44.resolve_ssh_user()
        os.environ["G2B44_SSH_USER"] = g2b44.MONGO_RUNTIME_INSTANCE_ID
        as_runtime = g2b44.resolve_ssh_user()
        os.environ["G2B44_SSH_USER"] = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
        as_ok = g2b44.resolve_ssh_user()
    finally:
        if env_backup is None:
            os.environ.pop("G2B44_SSH_USER", None)
        else:
            os.environ["G2B44_SSH_USER"] = env_backup
    ok = (
        g2b44.LOCAL_SERVICE_INSTANCE_ID is None
        and (not missing.get("ok"))
        and missing.get("reason") == "SSH_SERVICE_INSTANCE_ID_REQUIRED"
        and (not as_service.get("ok"))
        and as_service.get("reason") == "SSH_USER_IS_NOT_SERVICE_INSTANCE_ID"
        and (not as_deploy.get("ok"))
        and (not as_runtime.get("ok"))
        and bool(as_ok.get("ok"))
        and "Copy Service Instance ID" in g2b44.DASHBOARD_SI_HOWTO
    )
    record(
        "T06",
        ok,
        detail=f"missing={missing.get('reason')} svc={as_service.get('detail')}",
    )


def t07_arming_gate():
    env = os.environ.copy()
    env.pop("G2B44_DIRECT_SSH", None)
    env.pop("G2B44_SSH_USER", None)
    p = subprocess.run(
        [sys.executable, str(SCRIPT)],
        env=env,
        text=True,
        capture_output=True,
        timeout=10,
        check=False,
    )
    # Armed without SI must still refuse (rc 13), not open SSH
    env2 = os.environ.copy()
    env2["G2B44_DIRECT_SSH"] = "1"
    env2.pop("G2B44_SSH_USER", None)
    p2 = subprocess.run(
        [sys.executable, str(SCRIPT)],
        env=env2,
        text=True,
        capture_output=True,
        timeout=15,
        check=False,
    )
    ok = (
        p.returncode == 90
        and "NOT_ARMED" in (p.stdout or "")
        and p2.returncode == 13
        and "SSH_SERVICE_INSTANCE_ID_REQUIRED" in ((p2.stdout or "") + (p2.stderr or ""))
    )
    record("T07", ok, detail=f"rc90={p.returncode} rc13={p2.returncode}")


def t08_scrub_banner():
    sample = helpers.railway_banner_sample()
    scrubbed = acq.scrub_text(sample)
    leak = "fakepassword_do_not_leak" in scrubbed or "fakeuser" in scrubbed
    record("T08", not leak, detail="scrub")


def t09_spontaneous_class_path_present():
    src = SCRIPT.read_text(encoding="utf-8")
    ok = "SPONTANEOUS_CHILD_DEATH" in src and "HOLD_OK_THEN_MONGOSH_OK" in src
    ok = ok and "DEATH_ON_OR_AFTER_FIRST_CLIENT" in src
    record("T09", ok, detail="three_discriminators")


def t10_port_free_on_fail_paths():
    src = SCRIPT.read_text(encoding="utf-8")
    # verify_port_free_independent should appear on early fails
    n = src.count("verify_port_free_independent")
    ok = n >= 5 and "port_27118_free_after" in src
    record("T10", ok, detail=f"verify_calls={n}")


def t11_no_query_ops():
    src = SCRIPT.read_text(encoding="utf-8")
    forbidden = ["find(", "aggregate(", "load(", "getSiblingDB", "listIndexes", "_g2b22_agg"]
    hits = [f for f in forbidden if f in src]
    record("T11", not hits, detail=str(hits))


def t12_self_sha_function():
    data = SCRIPT.read_bytes()
    ok = g2b44.sha256_bytes(data) == hashlib.sha256(data).hexdigest()
    record("T12", ok, detail=g2b44.sha256_bytes(data)[:16] + "...")


def t13_key_material_gate_local():
    """G2B-45: fingerprint pin + presentability gate exist; live unlock may fail offline."""
    src = SCRIPT.read_text(encoding="utf-8")
    ok = (
        "EXPECTED_PUBKEY_FINGERPRINT" in src
        and "verify_ssh_key_material" in src
        and "SSH_PRIVATE_KEY_LOCKED_NO_AGENT" in src
        and "IdentitiesOnly=yes" in src
        and g2b44.EXPECTED_PUBKEY_FINGERPRINT.startswith("SHA256:")
    )
    # Live check: pair/fingerprint must match registered; presentability depends on agent
    live = g2b44.verify_ssh_key_material()
    ok = ok and live.get("pub_blob_matches_registered") is True
    ok = ok and live.get("fingerprints_match") is True
    ok = ok and live.get("pub_fingerprint") == g2b44.EXPECTED_PUBKEY_FINGERPRINT
    # Do NOT require live.ok here — locked key without agent is the known blocker.
    record(
        "T13",
        ok,
        detail=f"live_reason={live.get('reason')} presentable={live.get('ok')}",
    )


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    tests = [
        t01_argv_shape,
        t02_no_railway_connect_in_source,
        t03_single_mongosh_quit,
        t04_retry_zero,
        t05_hold_default_12,
        t06_ssh_user_requires_service_instance_id,
        t07_arming_gate,
        t08_scrub_banner,
        t09_spontaneous_class_path_present,
        t10_port_free_on_fail_paths,
        t11_no_query_ops,
        t12_self_sha_function,
        t13_key_material_gate_local,
    ]
    for fn in tests:
        try:
            fn()
        except Exception as e:
            record(fn.__name__, False, detail=str(e))
            traceback.print_exc()
    summary = {
        "suite": "G2B-44-OFFLINE",
        "passed": sum(1 for r in RESULTS if r["ok"]),
        "failed": sum(1 for r in RESULTS if not r["ok"]),
        "results": RESULTS,
        "script_sha256": hashlib.sha256(SCRIPT.read_bytes()).hexdigest(),
    }
    path = OUT / "g2b44_offline_result.json"
    path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    (STAGING / "g2b44_offline_result.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("---")
    print(f"PASSED {summary['passed']} FAILED {summary['failed']}")
    print("SCRIPT_SHA", summary["script_sha256"])
    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
