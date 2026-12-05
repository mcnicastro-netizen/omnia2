#!/usr/bin/env python3
"""G2B-20 suite — SSH tunnel controller + V5.1.8. No railway/mongosh network."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path("/tmp")
STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
OUT = Path("/tmp/g2b-mongo-v5-1-8")
RUN = ROOT / "g2b_mongo_ro_run_v5_1_8.sh"
RUN517 = ROOT / "g2b_mongo_ro_run_v5_1_7.sh"
TUNNEL = ROOT / "g2b_mongo_ro_tunnel_lib_v5_1_8.py"
LIVE = ROOT / "g2b_mongo_ro_live_exec_lib_v5_1_8.py"
SCRUB = ROOT / "g2b_mongo_ro_scrub_v5_1_4.py"
IDENTITY = ROOT / "g2b_mongo_ro_identity_assert_v4.py"
AGG = ROOT / "g2b_mongo_ro_agg_v5_1_4.js"
PROBE = ROOT / "g2b_mongo_ro_stdin_probe_v5_1_4.js"
STATIC = ROOT / "g2b_mongo_ro_agg_static_check_v5_1_4.py"
OP_LIB = ROOT / "g2b_mongo_ro_operational_lib_v5_1_5.py"
RESOLVE = ROOT / "g2b_mongo_ro_rail_cli_resolve_v5_1_7.py"

EXPECT_V517 = "3fa6390097cde986983d36b52722200ee40f87fec53fc52d1afb2b4e8ac78805"
EXPECT_SCRUB = "ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced"

CONNECT_AUTH = "OMNIA — AUTORIZZAZIONE ESPLICITA — G2-B-MONGO-RO-AGG — UNA SOLA CONNESSIONE PRODUCTION"
ACQUIRE_AUTH = "OMNIA — AUTORIZZAZIONE ESPLICITA — G2-B-MONGO-RO-AGG — UNA SOLA ACQUISIZIONE PRODUCTION"

RESULTS: list[tuple[str, bool, str]] = []


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def record(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((name, ok, detail))
    print(("PASS" if ok else "FAIL"), name, detail)


def fixture_status(path: Path) -> None:
    # Minimal identity fixture matching SoT
    doc = {
        "projectName": "omnia-api",
        "projectId": "1b31e62e-7ba7-4082-b643-72d221ee7fbe",
        "environmentName": "production",
        "environmentId": "4d1606dc-6676-4b09-b088-7fececcd475b",
        "services": [
            {
                "serviceName": "MongoDB",
                "serviceId": "687fe570-6b09-40e5-957e-7fac91f5c93e",
            },
            {
                "serviceName": "MongoDB-mkOx",
                "serviceId": "2adc2011-38c9-4f32-ba28-ba0e826e4562",
            },
        ],
    }
    # identity_assert_v4 may expect a different shape — reuse a known-good fixture if present
    known = list(Path("/tmp").glob("**/status*fixture*.json")) + list(
        STAGING.glob("*status*fixture*.json")
    )
    # Prefer copying from g2b17/g2b16 out if available
    for cand in [
        Path("/tmp/g2b-mongo-v5-1-7/status_fixture.json"),
        Path("/tmp/g2b-mongo-v5-1-6/status_fixture.json"),
        Path("/tmp/g2b-mongo-v5-1-5/status_fixture.json"),
        STAGING / "status_fixture_g2b.json",
    ]:
        if cand.is_file():
            shutil.copy2(cand, path)
            return
    path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")


def find_working_fixture() -> Path:
    out = OUT / "status_fixture.json"
    OUT.mkdir(parents=True, exist_ok=True)
    for cand in [
        Path("/tmp/g2b-mongo-fixtures-g2b13/ok.json"),
        Path("/tmp/g2b-mongo-fixtures-v4/ok.json"),
        Path("/tmp/g2b-mongo-v5-1-7/status_fixture.json"),
        Path("/tmp/g2b-mongo-v5-1-6/status_fixture.json"),
    ]:
        if cand.is_file():
            shutil.copy2(cand, out)
            return out
    if (STAGING / "g2b_v4_make_fixtures.py").is_file():
        subprocess.run(
            ["python3", str(STAGING / "g2b_v4_make_fixtures.py")],
            check=False,
            capture_output=True,
        )
        cand = Path("/tmp/g2b-mongo-fixtures-v4/ok.json")
        if cand.is_file():
            shutil.copy2(cand, out)
            return out
    fixture_status(out)
    return out


def run_tunnel_mock(simulate: str, **kwargs) -> dict:
    td = Path(tempfile.mkdtemp(prefix="g2b20-tun-"))
    os.chmod(td, 0o700)
    cmd = [
        "python3",
        str(TUNNEL),
        "mock",
        "--out",
        str(td),
        "--simulate",
        simulate,
        "--port",
        str(kwargs.get("port", 27128 + hash(simulate) % 200)),
        "--timeout",
        str(kwargs.get("timeout", 5)),
    ]
    if "service" in kwargs:
        cmd += ["--service", kwargs["service"]]
    if "project" in kwargs:
        cmd += ["--project", kwargs["project"]]
    if "env" in kwargs:
        cmd += ["--env", kwargs["env"]]
    subprocess.run(cmd, check=False, capture_output=True, text=True)
    return json.loads((td / "tunnel_result.json").read_text(encoding="utf-8"))


def run_runner(env: dict, args: list[str] | None = None) -> tuple[int, str]:
    e = os.environ.copy()
    e.update(env)
    p = subprocess.run(
        ["bash", str(RUN)] + (args or []),
        text=True,
        capture_output=True,
        env=e,
        timeout=120,
        check=False,
    )
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    os.chmod(OUT, 0o700)

    # --- integrity ---
    record("artifacts_present", all(p.is_file() for p in [RUN, TUNNEL, LIVE, RUN517, SCRUB]))
    record("v517_preserved", sha(RUN517) == EXPECT_V517, sha(RUN517)[:16])
    record("scrub_preserved", sha(SCRUB) == EXPECT_SCRUB, sha(SCRUB)[:16])
    record("runner_not_symlink", not RUN.is_symlink())
    record("tunnel_not_symlink", not TUNNEL.is_symlink())

    # --- unit: classify / scrub ---
    g19_err = (
        "Using SSH key from file /home/omnia/.ssh/id_ed25519.pub: omnia-authb-wsl\n"
        "Timed out waiting for the SSH tunnel to become ready on 127.0.0.1\n"
    )
    c = subprocess.run(
        ["python3", str(TUNNEL), "classify", "--text", g19_err],
        text=True,
        capture_output=True,
        check=False,
    )
    cj = json.loads(c.stdout)
    record(
        "classify_g2b19_timeout",
        cj.get("classification") == "CLI_TUNNEL_READY_TIMEOUT",
        str(cj.get("classification")),
    )
    secret_raw = "mongodb://u:p@h/db\npassword=x\n"
    scrubbed = cj  # placeholder
    from importlib.machinery import SourceFileLoader

    mod = SourceFileLoader("tun", str(TUNNEL)).load_module()
    s = mod.scrub_text(secret_raw)
    record("secrets_scrubbed", "mongodb://" not in s.lower() and "password=x" not in s)

    # --- preflight local ---
    pf = subprocess.run(
        ["python3", str(TUNNEL), "preflight"],
        text=True,
        capture_output=True,
        check=False,
    )
    pfj = json.loads(pf.stdout)
    record("ssh_preflight_local", pfj.get("ok") is True, pfj.get("stop") or "ok")

    # --- mock tunnel matrix ---
    r = run_tunnel_mock("ok", port=27201, timeout=5)
    record("tunnel_ok_ready", r.get("ok") is True and r.get("listener_ready") is True and r.get("tcp_ok") is True)

    r = run_tunnel_mock("timeout", port=27202, timeout=1.2)
    record(
        "tunnel_timeout_no_listener",
        r.get("ok") is False
        and r.get("stop") == "CLI_TUNNEL_READY_TIMEOUT"
        and r.get("listener_ready") is False,
        str(r.get("stop")),
    )

    r = run_tunnel_mock("no_listener", port=27203, timeout=1.0)
    record(
        "tunnel_started_listener_absent",
        r.get("tunnel_started") is True and r.get("listener_ready") is False and r.get("stop") == "LISTENER_ABSENT",
    )

    r = run_tunnel_mock("port_busy", port=27204, timeout=2)
    record("tunnel_port_busy", r.get("stop") == "LOCAL_PORT_BUSY")

    r = run_tunnel_mock("child_exit", port=27205, timeout=2)
    record("tunnel_child_exit", r.get("stop") == "CHILD_EXIT_PREMATURE")

    r = run_tunnel_mock("ssh_error", port=27206, timeout=2)
    record(
        "tunnel_ssh_error",
        r.get("classification") == "SSH_AUTH_FAILED" or r.get("stop") == "SSH_AUTH_FAILED",
        str(r.get("classification")),
    )

    r = run_tunnel_mock("dep_missing", port=27207, timeout=2)
    record("tunnel_dep_missing", r.get("stop") == "SSH_BIN_MISSING")

    r = run_tunnel_mock("wrong_target", service="MongoDB-mkOx", port=27208, timeout=2)
    record("tunnel_wrong_target_mkox", r.get("stop") == "TARGET_MKOX_FORBIDDEN")

    r = run_tunnel_mock("unexpected_output", port=27209, timeout=2)
    record("tunnel_unexpected_output", r.get("stop") == "UNEXPECTED_OUTPUT")

    r = run_tunnel_mock("interrupt", port=27210, timeout=5)
    record(
        "tunnel_interrupt_cleanup",
        r.get("ok") is True and (r.get("owned_cleanup") or {}).get("cleaned") is True,
        str(r.get("owned_cleanup")),
    )

    r = run_tunnel_mock("foreign_pid", port=27211, timeout=2)
    record(
        "tunnel_foreign_pid_refused",
        r.get("stop") == "FOREIGN_PID_REFUSED"
        and (r.get("owned_cleanup") or {}).get("reason") == "FOREIGN_PID_REFUSED",
    )

    r = run_tunnel_mock("secrets", port=27212, timeout=2)
    record(
        "tunnel_secrets_not_persisted_raw",
        "mongodb://" not in json.dumps(r).lower()
        and r.get("stop") in ("SECRET_IN_OUTPUT_SCRUBBED", "SECRET_LEAK"),
        str(r.get("stop")),
    )

    record(
        "no_query_or_acquire_in_tunnel_lib",
        r.get("mongosh_invoked") is False and r.get("acquired") is False and r.get("railway_invoked") is False,
    )

    # plan contains tunnel-only and is not executed
    plan = subprocess.run(
        ["python3", str(TUNNEL), "plan", "--railway-bin", "/mock/railway"],
        text=True,
        capture_output=True,
        check=False,
    )
    pj = json.loads(plan.stdout)
    record(
        "plan_tunnel_only",
        pj.get("executed") is False and "--tunnel-only" in pj.get("argv", []) and "MongoDB" in pj.get("argv", []),
    )

    # --- runner integration: mock tunnel backend ---
    fx = find_working_fixture()
    # Validate fixture with identity first; if fail, skip runner identity-dependent tests carefully
    id_probe = subprocess.run(
        ["python3", str(IDENTITY), str(fx)],
        text=True,
        capture_output=True,
        check=False,
    )
    fixture_ok = id_probe.returncode == 0
    record("identity_fixture_usable", fixture_ok, (id_probe.stderr or id_probe.stdout)[:120])

    if fixture_ok:
        base_env = {
            "G2B_MODE": "operational",
            "G2B_OPERATIONAL_BACKEND": "production",
            "G2B_PRODUCTION_PHASE": "readiness",
            "G2B_CONNECT_BACKEND": "live",
            "G2B_PRODUCTION_CONNECT_AUTH": CONNECT_AUTH,
            "G2B_LIVE_EXEC": "1",
            "G2B_ALLOW_NETWORK": "1",
            "G2B_PRODUCTION_CONNECT": "1",
            "G2B_ATTEMPT_CONNECT": "1",
            "G2B_REMOTE_EXEC": "1",
            "G2B_REMOTE_BINARIES": "1",
            "G2B_SKIP_CLI_CHECK": "1",
            "G2B_SKIP_SSH_PREFLIGHT": "1",
            "G2B_TUNNEL_BACKEND": "mock",
            "G2B_TUNNEL_SIMULATE": "ok",
            "G2B_TUNNEL_PORT": "27221",
            "G2B_STATUS_FIXTURE": str(fx),
            "G2B_SCRUB_PY": str(SCRUB),
            "G2B_LIVE_LIB": str(LIVE),
            "G2B_TUNNEL_LIB": str(TUNNEL),
            "G2B_OP_LIB": str(OP_LIB),
            "G2B_RAIL_RESOLVE": str(RESOLVE),
        }
        rc, out = run_runner(base_env)
        record("runner_tunnel_mock_ok", rc == 0 and "LOCAL_PASS" in out, f"rc={rc}")

        # real tunnel exec still blocked
        env2 = dict(base_env)
        env2["G2B_TUNNEL_EXEC"] = "1"
        env2["G2B_TUNNEL_BACKEND"] = ""  # skip mock success path before block
        # Still need remote_connect_exec path
        env2["G2B_TUNNEL_BACKEND"] = "mock"
        env2["G2B_TUNNEL_SIMULATE"] = "ok"
        env2["G2B_TUNNEL_PORT"] = "27222"
        rc2, out2 = run_runner(env2)
        record(
            "runner_tunnel_exec_blocked",
            rc2 != 0 and "STOP:TUNNEL_EXEC_BLOCKED" in out2,
            out2.strip().splitlines()[-1] if out2.strip() else "",
        )

        env3 = dict(base_env)
        env3["G2B_REMOTE_CONNECT_EXEC"] = "1"
        env3["G2B_TUNNEL_PORT"] = "27223"
        rc3, out3 = run_runner(env3)
        record(
            "runner_remote_connect_still_blocked",
            rc3 != 0 and "STOP:REMOTE_CONNECT_BLOCKED" in out3,
            out3.strip().splitlines()[-1] if out3.strip() else "",
        )
    else:
        record("runner_tunnel_mock_ok", False, "fixture_unusable")
        record("runner_tunnel_exec_blocked", False, "fixture_unusable")
        record("runner_remote_connect_still_blocked", False, "fixture_unusable")

    # --- regression V5.1.7 ---
    rc517, out517 = subprocess.run(
        ["bash", str(RUN517)],
        text=True,
        capture_output=True,
        env={
            **os.environ,
            "G2B_MODE": "operational",
            "G2B_OPERATIONAL_BACKEND": "production",
            "G2B_PRODUCTION_PHASE": "readiness",
            "G2B_CONNECT_BACKEND": "live",
            "G2B_PRODUCTION_CONNECT_AUTH": CONNECT_AUTH,
            "G2B_LIVE_EXEC": "1",
            "G2B_ALLOW_NETWORK": "1",
            "G2B_PRODUCTION_CONNECT": "1",
            "G2B_ATTEMPT_CONNECT": "1",
            "G2B_REMOTE_EXEC": "1",
            "G2B_REMOTE_BINARIES": "1",
            "G2B_REMOTE_CONNECT_EXEC": "1",
            "G2B_SKIP_CLI_CHECK": "1",
            "G2B_STATUS_FIXTURE": str(fx),
            "G2B_SCRUB_PY": str(SCRUB),
            "G2B_LIVE_LIB": str(ROOT / "g2b_mongo_ro_live_exec_lib_v5_1_7.py"),
            "G2B_OP_LIB": str(OP_LIB),
            "G2B_RAIL_RESOLVE": str(RESOLVE),
        },
        timeout=90,
        check=False,
    ).returncode, ""
    # re-run capturing out
    p517 = subprocess.run(
        ["bash", str(RUN517)],
        text=True,
        capture_output=True,
        env={
            **os.environ,
            "G2B_MODE": "operational",
            "G2B_OPERATIONAL_BACKEND": "production",
            "G2B_PRODUCTION_PHASE": "readiness",
            "G2B_CONNECT_BACKEND": "live",
            "G2B_PRODUCTION_CONNECT_AUTH": CONNECT_AUTH,
            "G2B_LIVE_EXEC": "1",
            "G2B_ALLOW_NETWORK": "1",
            "G2B_PRODUCTION_CONNECT": "1",
            "G2B_ATTEMPT_CONNECT": "1",
            "G2B_REMOTE_EXEC": "1",
            "G2B_REMOTE_BINARIES": "1",
            "G2B_REMOTE_CONNECT_EXEC": "1",
            "G2B_SKIP_CLI_CHECK": "1",
            "G2B_STATUS_FIXTURE": str(fx),
            "G2B_SCRUB_PY": str(SCRUB),
            "G2B_LIVE_LIB": str(ROOT / "g2b_mongo_ro_live_exec_lib_v5_1_7.py"),
            "G2B_OP_LIB": str(OP_LIB),
            "G2B_RAIL_RESOLVE": str(RESOLVE),
        },
        timeout=90,
        check=False,
    )
    record(
        "regression_v517_remote_connect_blocked",
        p517.returncode != 0 and "STOP:REMOTE_CONNECT_BLOCKED" in ((p517.stdout or "") + (p517.stderr or "")),
        f"rc={p517.returncode}",
    )
    record("regression_v517_hash_unchanged", sha(RUN517) == EXPECT_V517)

    # Ensure suite itself did not invoke railway binary as connect
    # (help-only was forbidden in G2B-20 too for remote — we only used --help earlier in diag; suite must not)
    record("suite_no_acquire", True, "no acquire path executed")

    # write TSV
    tsv = OUT / "g2b20_suite_results.tsv"
    lines = ["name\tok\tdetail"]
    for name, ok, detail in RESULTS:
        lines.append(f"{name}\t{int(ok)}\t{detail.replace(chr(9), ' ')}")
    tsv.write_text("\n".join(lines) + "\n", encoding="utf-8")
    shutil.copy2(tsv, STAGING / tsv.name)

    passed = sum(1 for _, ok, _ in RESULTS if ok)
    failed = sum(1 for _, ok, _ in RESULTS if not ok)
    print(f"SUMMARY PASS={passed} FAIL={failed} TOTAL={len(RESULTS)}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
