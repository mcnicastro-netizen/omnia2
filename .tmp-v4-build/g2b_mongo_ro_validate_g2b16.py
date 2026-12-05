#!/usr/bin/env python3
"""G2B-16 suite — LIVE_EXEC / connection readiness. No network/railway/mongosh exec."""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
from pathlib import Path

STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
OUT = Path("/tmp/g2b-mongo-v5-1-6")
FIX = Path("/tmp/g2b-mongo-fixtures-g2b13")
RUN = Path("/tmp/g2b_mongo_ro_run_v5_1_6.sh")
RUN515 = Path("/tmp/g2b_mongo_ro_run_v5_1_5.sh")
LIVE_LIB = Path("/tmp/g2b_mongo_ro_live_exec_lib_v5_1_6.py")
SCRUB = Path("/tmp/g2b_mongo_ro_scrub_v5_1_4.py")
PROBE = Path("/tmp/g2b_mongo_ro_stdin_probe_v5_1_4.js")
AGG = Path("/tmp/g2b_mongo_ro_agg_v5_1_4.js")

EXPECT_515 = "577f776d13e30aa3e4c42b7559721cbb48c45e7e4ed4d2dc143cfa126ad1d312"
EXPECT_SCRUB = "ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced"
EXPECT_PROBE = "2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d"
EXPECT_AGG = "02e0680279ec12ae4cddd3abe66786811e05861c490dddc068f73874a5dccb8f"

CONNECT_AUTH = (
    "OMNIA — AUTORIZZAZIONE ESPLICITA — G2-B-MONGO-RO-AGG — UNA SOLA CONNESSIONE PRODUCTION"
)
ACQUIRE_AUTH = (
    "OMNIA — AUTORIZZAZIONE ESPLICITA — G2-B-MONGO-RO-AGG — UNA SOLA ACQUISIZIONE PRODUCTION"
)

pass_n = 0
fail_n = 0
RESULTS = OUT / "g2b16_suite_results.tsv"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def record(status: str, name: str, detail: str) -> None:
    global pass_n, fail_n
    line = f"{status}\t{name}\t{detail}"
    RESULTS.open("a", encoding="utf-8").write(line + "\n")
    print(line)
    if status == "PASS":
        pass_n += 1
    else:
        fail_n += 1


def check(name: str, cond: bool, detail: str) -> None:
    record("PASS" if cond else "FAIL", name, detail if cond else f"FAIL:{detail}")


def run(args: list[str], env: dict | None = None) -> tuple[int, str]:
    e = os.environ.copy()
    for k in list(e):
        if k.startswith("G2B_"):
            del e[k]
    if env:
        e.update(env)
    p = subprocess.run(args, text=True, capture_output=True, env=e, check=False)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def base_ready(extra: dict | None = None) -> dict:
    d = {
        "G2B_MODE": "operational",
        "G2B_OPERATIONAL_BACKEND": "production",
        "G2B_PRODUCTION_PHASE": "readiness",
        "G2B_CONNECT_BACKEND": "mock",
        "G2B_PRODUCTION_CONNECT_AUTH": CONNECT_AUTH,
        "G2B_LIVE_EXEC": "1",
        "G2B_ALLOW_NETWORK": "1",
        "G2B_PRODUCTION_CONNECT": "1",
        "G2B_STATUS_FIXTURE": str(FIX / "ok.json"),
    }
    if extra:
        d.update(extra)
    return d


def ensure_fix() -> None:
    FIX.mkdir(parents=True, exist_ok=True)
    if (STAGING / "g2b_v4_make_fixtures.py").is_file():
        subprocess.run(["python3", str(STAGING / "g2b_v4_make_fixtures.py")], check=False)
    src = Path("/tmp/g2b-mongo-fixtures-v4")
    for n in (
        "ok.json",
        "mkox_only.json",
        "project_wrong.json",
        "env_name_wrong.json",
        "service_name_wrong.json",
        "two_mongodb.json",
    ):
        if (src / n).is_file():
            shutil.copy2(src / n, FIX / n)


def main() -> int:
    global pass_n, fail_n
    OUT.mkdir(parents=True, exist_ok=True)
    os.chmod(OUT, 0o700)
    RESULTS.write_text("", encoding="utf-8")
    ensure_fix()

    check("v515_immutable", sha(RUN515) == EXPECT_515, sha(RUN515))
    check("scrub_immutable", sha(SCRUB) == EXPECT_SCRUB, sha(SCRUB))
    check("probe_immutable", sha(PROBE) == EXPECT_PROBE, sha(PROBE))
    check("agg_immutable", sha(AGG) == EXPECT_AGG, sha(AGG))
    check("present_run516", RUN.is_file() and not RUN.is_symlink(), str(RUN))
    check("present_live_lib", LIVE_LIB.is_file() and not LIVE_LIB.is_symlink(), str(LIVE_LIB))
    check("distinct_from_515", sha(RUN) != EXPECT_515, "new hash")
    rc, _ = run(["bash", "-n", str(RUN)])
    check("bash_n", rc == 0, f"rc={rc}")

    # LIVE_EXEC gates
    e = base_ready()
    e.pop("G2B_LIVE_EXEC", None)
    rc, out = run(["bash", str(RUN)], e)
    check("live_exec_absent", rc != 0 and "STOP:LIVE_EXEC_REQUIRED" in out, out[-300:])

    rc, out = run(["bash", str(RUN)], base_ready({"G2B_LIVE_EXEC": "false"}))
    check("live_exec_false", rc != 0 and "STOP:LIVE_EXEC_DISABLED" in out, out[-300:])

    rc, out = run(["bash", str(RUN)], base_ready({"G2B_LIVE_EXEC": "yes"}))
    check("live_exec_malformed", rc != 0 and "STOP:LIVE_EXEC_INVALID" in out, out[-300:])

    rc, out = run(["bash", str(RUN)], base_ready({"G2B_LIVE_EXEC": "1", "G2B_LIVE_EXEC_DISABLE": "1"}))
    check("live_exec_conflict", rc != 0 and "STOP:LIVE_CONFLICT" in out, out[-300:])

    rc, out = run(
        ["bash", str(RUN)],
        base_ready({"G2B_ALLOW_NETWORK": "1", "G2B_FORCE_OFFLINE": "1"}),
    )
    check("network_offline_conflict", rc != 0 and "STOP:LIVE_CONFLICT" in out, out[-300:])

    # Target correct mock readiness PASS
    rc, out = run(["bash", str(RUN)], base_ready())
    check("ready_mock_ok", rc == 0 and "LOCAL_PASS" in out, out[-400:])
    meta = (OUT / "op_meta.txt").read_text(encoding="utf-8") if (OUT / "op_meta.txt").is_file() else ""
    check(
        "ready_meta_not_connected",
        "connection_ready=yes" in meta and "connected=no" in meta and "acquired=no" in meta,
        meta,
    )

    # Wrong targets
    for name, fix in [
        ("ready_wrong_project", "project_wrong.json"),
        ("ready_wrong_env", "env_name_wrong.json"),
        ("ready_wrong_service", "service_name_wrong.json"),
        ("ready_mkox", "mkox_only.json"),
        ("ready_ambiguous", "two_mongodb.json"),
    ]:
        if not (FIX / fix).is_file():
            record("FAIL", name, f"missing {fix}")
            continue
        rc, out = run(["bash", str(RUN)], base_ready({"G2B_STATUS_FIXTURE": str(FIX / fix)}))
        check(name, rc != 0 and "STOP:IDENTITY_REJECT" in out, out[-300:])

    rc, out = run(["bash", str(RUN)], base_ready({"G2B_DB_NAME": "other"}))
    check("ready_wrong_db", rc != 0 and "STOP:DB_OVERRIDE_FORBIDDEN" in out, out[-200:])

    # Railway CLI missing via mock simulate
    rc, out = run(["bash", str(RUN)], base_ready({"G2B_READY_SIMULATE": "rail_missing"}))
    check("rail_cli_missing_sim", rc != 0 and "STOP:RAIL_CLI_MISSING" in out, out[-300:])

    rc, out = run(["bash", str(RUN)], base_ready({"G2B_READY_SIMULATE": "auth_fail"}))
    check("rail_auth_fail_sim", rc != 0 and "STOP:RAIL_AUTH_FAIL" in out, out[-300:])

    # Founder connect auth absent / mismatch
    e = base_ready()
    e.pop("G2B_PRODUCTION_CONNECT_AUTH")
    rc, out = run(["bash", str(RUN)], e)
    check("connect_auth_absent", rc != 0 and "STOP:CONNECT_AUTH_REQUIRED" in out, out[-300:])

    rc, out = run(["bash", str(RUN)], base_ready({"G2B_PRODUCTION_CONNECT_AUTH": "nope"}))
    check("connect_auth_mismatch", rc != 0 and "STOP:CONNECT_AUTH_MISMATCH" in out, out[-300:])

    # Acquire without consent
    rc, out = run(
        ["bash", str(RUN)],
        {
            "G2B_MODE": "operational",
            "G2B_OPERATIONAL_BACKEND": "production",
            "G2B_PRODUCTION_PHASE": "acquire",
            "G2B_LIVE_EXEC": "1",
            "G2B_ALLOW_NETWORK": "1",
            "G2B_PRODUCTION_CONNECT": "1",
            "G2B_STATUS_FIXTURE": str(FIX / "ok.json"),
            "G2B_ACQUIRE_BACKEND": "mock",
        },
    )
    check("acquire_without_consent", rc != 0 and "STOP:ACQUIRE_AUTH_REQUIRED" in out, out[-300:])

    # LIVE_EXEC alone is not Founder auth — production readiness without CONNECT_AUTH already tested
    # Attempt live connect without REMOTE_EXEC
    rc, out = run(
        ["bash", str(RUN)],
        base_ready(
            {
                "G2B_CONNECT_BACKEND": "live",
                "G2B_SKIP_CLI_CHECK": "1",  # avoid env-dependent CLI
                "G2B_ATTEMPT_CONNECT": "1",
            }
        ),
    )
    check(
        "live_attempt_without_remote_exec",
        rc != 0 and "STOP:REMOTE_EXEC_DISABLED" in out,
        out[-400:],
    )

    # With REMOTE_EXEC but binaries still disabled
    rc, out = run(
        ["bash", str(RUN)],
        base_ready(
            {
                "G2B_CONNECT_BACKEND": "live",
                "G2B_SKIP_CLI_CHECK": "1",
                "G2B_ATTEMPT_CONNECT": "1",
                "G2B_REMOTE_EXEC": "1",
            }
        ),
    )
    check(
        "remote_exec_without_binaries",
        rc != 0 and "STOP:REMOTE_BIN_DISABLED" in out,
        out[-400:],
    )

    # Command policy
    for kind in ("ro_collstats", "write_insert", "read_find", "admin_drop"):
        rc, out = run(["python3", str(LIVE_LIB), "verify-sample", kind])
        check(f"cmd_{kind}", rc == 0, out)

    rc, out = run(["python3", str(LIVE_LIB), "check-agg", str(AGG)])
    check("agg_ro_ok", rc == 0, out)

    # Altered helper
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        fake = Path(td) / "scrub.py"
        fake.write_text("import sys\nsys.stdout.write(sys.stdin.read())\n", encoding="utf-8")
        rc, out = run(["bash", str(RUN)], base_ready({"G2B_SCRUB_PY": str(fake)}))
        check("altered_scrub", rc != 0 and "STOP:SCRUB_HASH_MISMATCH" in out, out[-300:])
        link = Path(td) / "scrub_link.py"
        try:
            link.symlink_to(SCRUB)
            rc, out = run(["bash", str(RUN)], base_ready({"G2B_SCRUB_PY": str(link)}))
            check(
                "symlink_scrub",
                rc != 0 and ("STOP:SYMLINK_REFUSED" in out or "STOP:SCRUB_HASH_MISMATCH" in out),
                out[-300:],
            )
        except OSError:
            record("PASS", "symlink_scrub", "symlink_unsupported_skip")

    # Marker / incomplete / timeout / secrets via readiness simulate
    for sim, needle in [
        ("incomplete", "STOP:INCOMPLETE_READY"),
        ("timeout", "STOP:TIMEOUT"),
    ]:
        rc, out = run(["bash", str(RUN)], base_ready({"G2B_READY_SIMULATE": sim}))
        check(f"sim_{sim}", rc != 0 and needle in out, out[-300:])

    # secrets scrubbed on readiness ok path
    rc, out = run(["bash", str(RUN)], base_ready({"G2B_READY_SIMULATE": "secrets"}))
    check("sim_secrets_pass", rc == 0 and "LOCAL_PASS" in out, out[-300:])
    scrubbed = (
        (OUT / "ready_stdout.scrub").read_text(encoding="utf-8")
        if (OUT / "ready_stdout.scrub").is_file()
        else ""
    )
    check(
        "sim_secrets_redacted",
        "mongodb://user:pass" not in scrubbed and "G2B_STDIN_PROBE_OK" in scrubbed,
        scrubbed,
    )

    # Use mock-pipeline marker failures via acquire mock backend
    rc, out = run(
        ["bash", str(RUN)],
        {
            "G2B_MODE": "operational",
            "G2B_OPERATIONAL_BACKEND": "production",
            "G2B_PRODUCTION_PHASE": "acquire",
            "G2B_PRODUCTION_ACQUIRE_AUTH": ACQUIRE_AUTH,
            "G2B_LIVE_EXEC": "1",
            "G2B_ALLOW_NETWORK": "1",
            "G2B_PRODUCTION_CONNECT": "1",
            "G2B_STATUS_FIXTURE": str(FIX / "ok.json"),
            "G2B_ACQUIRE_BACKEND": "mock",
            "G2B_MOCK_SIMULATE": "no_marker",
        },
    )
    check("acquire_marker_absent", rc != 0 and "STOP:MARKER_MISSING" in out, out[-300:])

    rc, out = run(
        ["bash", str(RUN)],
        {
            "G2B_MODE": "operational",
            "G2B_OPERATIONAL_BACKEND": "production",
            "G2B_PRODUCTION_PHASE": "acquire",
            "G2B_PRODUCTION_ACQUIRE_AUTH": ACQUIRE_AUTH,
            "G2B_LIVE_EXEC": "1",
            "G2B_ALLOW_NETWORK": "1",
            "G2B_PRODUCTION_CONNECT": "1",
            "G2B_STATUS_FIXTURE": str(FIX / "ok.json"),
            "G2B_ACQUIRE_BACKEND": "mock",
            "G2B_MOCK_SIMULATE": "stderr_only",
        },
    )
    check("acquire_marker_stderr_only", rc != 0 and "STOP:MARKER_MISSING" in out, out[-300:])

    rc, out = run(
        ["bash", str(RUN)],
        {
            "G2B_MODE": "operational",
            "G2B_OPERATIONAL_BACKEND": "production",
            "G2B_PRODUCTION_PHASE": "acquire",
            "G2B_PRODUCTION_ACQUIRE_AUTH": ACQUIRE_AUTH,
            "G2B_LIVE_EXEC": "1",
            "G2B_ALLOW_NETWORK": "1",
            "G2B_PRODUCTION_CONNECT": "1",
            "G2B_STATUS_FIXTURE": str(FIX / "ok.json"),
            "G2B_ACQUIRE_BACKEND": "mock",
            "G2B_MOCK_SIMULATE": "nonzero",
        },
    )
    check("acquire_nonzero", rc != 0 and "STOP:MOCK_RC_NONZERO" in out, out[-300:])

    # argv injection
    rc, out = run(["bash", str(RUN), "evil"], base_ready())
    check("argv_injection", rc != 0 and "STOP:ARGV_INJECTION_REFUSED" in out, out[-200:])

    # phase missing / invalid
    e = base_ready()
    e.pop("G2B_PRODUCTION_PHASE")
    rc, out = run(["bash", str(RUN)], e)
    check("phase_required", rc != 0 and "STOP:PHASE_REQUIRED" in out, out[-200:])

    rc, out = run(["bash", str(RUN)], base_ready({"G2B_PRODUCTION_PHASE": "hack"}))
    check("phase_invalid", rc != 0 and "STOP:PHASE_INVALID" in out, out[-200:])

    # V5.1.5 still refuses in-tree live
    rc, out = run(
        ["bash", str(RUN515)],
        {
            "G2B_MODE": "operational",
            "G2B_OPERATIONAL_BACKEND": "production",
            "G2B_PRODUCTION_ACQUIRE_AUTH": ACQUIRE_AUTH,
            "G2B_STATUS_FIXTURE": str(FIX / "ok.json"),
            "G2B_ALLOW_NETWORK": "1",
            "G2B_PRODUCTION_CONNECT": "1",
            "G2B_LIVE_EXEC": "1",
        },
    )
    check("v515_still_refused_in_tree", rc != 0 and "STOP:LIVE_EXEC_REFUSED_IN_TREE" in out, out[-300:])

    # Non-access: suite and runner have no unguarded exec
    run_txt = RUN.read_text(encoding="utf-8")
    check(
        "runner_no_unguarded_railway_exec",
        not re.search(r"^\s*railway\b", run_txt, re.M),
        "no direct railway",
    )
    check(
        "runner_no_unguarded_mongosh_exec",
        not re.search(r"^\s*mongosh\b", run_txt, re.M),
        "no direct mongosh",
    )
    suite_src = Path(__file__).read_text(encoding="utf-8")
    check("suite_no_railway_bin", not re.search(r'["\']railway["\']', suite_src), "ok")
    check("suite_no_mongosh_bin", not re.search(r'["\']mongosh["\']', suite_src), "ok")

    # which-report does not invoke
    rc, out = run(["python3", str(LIVE_LIB), "which-report"])
    check("which_report_no_invoke", rc == 0 and '"invoked": false' in out, out)

    # No secret persistence
    leak = False
    for p in OUT.rglob("*"):
        if not p.is_file() or p.name.startswith("g2b16_"):
            continue
        t = p.read_text(encoding="utf-8", errors="ignore")
        if "mongodb://user:pass" in t or "sk_test_SYNTHETIC" in t:
            leak = True
    check("no_secret_persist", not leak, "scan")

    # Mock acquire PASS with consent (local only)
    rc, out = run(
        ["bash", str(RUN)],
        {
            "G2B_MODE": "operational",
            "G2B_OPERATIONAL_BACKEND": "production",
            "G2B_PRODUCTION_PHASE": "acquire",
            "G2B_PRODUCTION_ACQUIRE_AUTH": ACQUIRE_AUTH,
            "G2B_LIVE_EXEC": "1",
            "G2B_ALLOW_NETWORK": "1",
            "G2B_PRODUCTION_CONNECT": "1",
            "G2B_STATUS_FIXTURE": str(FIX / "ok.json"),
            "G2B_ACQUIRE_BACKEND": "mock",
            "G2B_MOCK_SIMULATE": "ok",
        },
    )
    check("acquire_mock_ok", rc == 0 and "LOCAL_PASS" in out, out[-300:])

    summary = f"TOTAL\tpass={pass_n}\tfail={fail_n}\n"
    RESULTS.open("a", encoding="utf-8").write(summary)
    (OUT / "g2b16_suite_summary.txt").write_text(
        f"pass={pass_n}\nfail={fail_n}\nexit={'0' if fail_n == 0 else '1'}\n", encoding="utf-8"
    )
    print(summary.strip())
    return 0 if fail_n == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
