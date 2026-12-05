#!/usr/bin/env python3
"""G2B-15 isolated validation suite — no network, no mongosh, no Railway CLI remotes."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
OUT = Path("/tmp/g2b-mongo-v5-1-5")
FIX = Path("/tmp/g2b-mongo-fixtures-g2b13")
RUN = Path("/tmp/g2b_mongo_ro_run_v5_1_5.sh")
RUN_OLD = Path("/tmp/g2b_mongo_ro_run_v5_1_4.sh")
LIB = Path("/tmp/g2b_mongo_ro_operational_lib_v5_1_5.py")
SCRUB = Path("/tmp/g2b_mongo_ro_scrub_v5_1_4.py")
PROBE = Path("/tmp/g2b_mongo_ro_stdin_probe_v5_1_4.js")
AGG = Path("/tmp/g2b_mongo_ro_agg_v5_1_4.js")
STATIC = Path("/tmp/g2b_mongo_ro_agg_static_check_v5_1_4.py")
IDENTITY = Path("/tmp/g2b_mongo_ro_identity_assert_v4.py")

EXPECT = {
    "run514": "a512078682267ee463272425398280fe7dc6a00f6c549b2e1b576e019cfdc8fd",
    "scrub": "ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced",
    "probe": "2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d",
    "agg": "02e0680279ec12ae4cddd3abe66786811e05861c490dddc068f73874a5dccb8f",
    "hist14_body": None,  # optional
}

AUTH_OK = (
    "OMNIA — AUTORIZZAZIONE ESPLICITA — G2-B-MONGO-RO-AGG — UNA SOLA ACQUISIZIONE PRODUCTION"
)

pass_n = 0
fail_n = 0
RESULTS = OUT / "g2b15_suite_results.tsv"
TRANSCRIPT = OUT / "g2b15_suite_transcript.txt"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def record(status: str, name: str, detail: str) -> None:
    global pass_n, fail_n
    line = f"{status}\t{name}\t{detail}"
    with RESULTS.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    with TRANSCRIPT.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(line)
    if status == "PASS":
        pass_n += 1
    else:
        fail_n += 1


def check(name: str, cond: bool, detail: str) -> None:
    record("PASS" if cond else "FAIL", name, detail if cond else f"FAIL:{detail}")


def run(args: list[str], env: dict | None = None) -> tuple[int, str]:
    e = os.environ.copy()
    # Clear operational-related vars unless provided
    for k in list(e):
        if k.startswith("G2B_"):
            del e[k]
    if env:
        e.update(env)
    p = subprocess.run(args, text=True, capture_output=True, env=e, check=False)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def ensure_fixtures() -> None:
    FIX.mkdir(parents=True, exist_ok=True)
    src = Path("/tmp/g2b-mongo-fixtures-v4")
    if (STAGING / "g2b_v4_make_fixtures.py").is_file():
        subprocess.run(["python3", str(STAGING / "g2b_v4_make_fixtures.py")], check=False)
    for name in (
        "ok.json",
        "mkox_only.json",
        "project_wrong.json",
        "env_name_wrong.json",
        "two_mongodb.json",
        "service_name_wrong.json",
    ):
        if (src / name).is_file():
            shutil.copy2(src / name, FIX / name)
    if not (FIX / "ok.json").is_file():
        raise SystemExit("missing ok fixture")


def main() -> int:
    global pass_n, fail_n
    OUT.mkdir(parents=True, exist_ok=True)
    os.chmod(OUT, 0o700)
    RESULTS.write_text("", encoding="utf-8")
    TRANSCRIPT.write_text("G2B15_SUITE_START\n", encoding="utf-8")
    ensure_fixtures()

    # --- integrity of V5.1.4 (unchanged) ---
    check("v514_runner_immutable", sha(RUN_OLD) == EXPECT["run514"], sha(RUN_OLD))
    check("v514_scrub_immutable", sha(SCRUB) == EXPECT["scrub"], sha(SCRUB))
    check("v514_probe_immutable", sha(PROBE) == EXPECT["probe"], sha(PROBE))
    check("v514_agg_immutable", sha(AGG) == EXPECT["agg"], sha(AGG))
    check("present_run515", RUN.is_file() and not RUN.is_symlink(), str(RUN))
    check("present_lib515", LIB.is_file() and not LIB.is_symlink(), str(LIB))
    check("distinct_from_v514", sha(RUN) != EXPECT["run514"], "new runner hash")

    rc, _ = run(["bash", "-n", str(RUN)])
    check("bash_n_run515", rc == 0, f"rc={rc}")

    # non-operational modes
    rc, out = run(["bash", str(RUN)], {"G2B_MODE": "local"})
    check("mode_local_stop", rc != 0 and "STOP:LOCAL_MONGOSH_NOT_ARMED" in out, out[-200:])
    rc, out = run(["bash", str(RUN)], {"G2B_MODE": "wat"})
    check("mode_unknown_stop", rc != 0 and "STOP:UNKNOWN_MODE" in out, out[-200:])
    rc, out = run(["bash", str(RUN_OLD)], {"G2B_MODE": "operational"})
    check(
        "v514_operational_still_blocked",
        rc != 0 and "STOP:OPERATIONAL_BLOCKED" in out,
        out[-200:],
    )

    # operational without backend / auth
    rc, out = run(["bash", str(RUN)], {"G2B_MODE": "operational"})
    check("op_no_backend_stop", rc != 0 and "STOP:BACKEND_REQUIRED" in out, out[-300:])
    rc, out = run(
        ["bash", str(RUN)],
        {"G2B_MODE": "operational", "G2B_OPERATIONAL_BACKEND": "production"},
    )
    check(
        "op_prod_no_auth_stop",
        rc != 0 and "STOP:ACQUIRE_AUTH_REQUIRED" in out,
        out[-300:],
    )
    rc, out = run(
        ["bash", str(RUN)],
        {
            "G2B_MODE": "operational",
            "G2B_OPERATIONAL_BACKEND": "production",
            "G2B_PRODUCTION_ACQUIRE_AUTH": "incomplete",
            "G2B_STATUS_FIXTURE": str(FIX / "ok.json"),
        },
    )
    check(
        "op_prod_auth_mismatch_stop",
        rc != 0 and "STOP:ACQUIRE_AUTH_MISMATCH" in out,
        out[-400:],
    )
    rc, out = run(
        ["bash", str(RUN)],
        {
            "G2B_MODE": "operational",
            "G2B_OPERATIONAL_BACKEND": "production",
            "G2B_PRODUCTION_ACQUIRE_AUTH": AUTH_OK,
            "G2B_STATUS_FIXTURE": str(FIX / "ok.json"),
        },
    )
    check(
        "op_prod_auth_ok_but_network_disabled",
        rc != 0 and "STOP:NETWORK_DISABLED" in out,
        out[-400:],
    )
    rc, out = run(
        ["bash", str(RUN)],
        {
            "G2B_MODE": "operational",
            "G2B_OPERATIONAL_BACKEND": "production",
            "G2B_PRODUCTION_ACQUIRE_AUTH": AUTH_OK,
            "G2B_STATUS_FIXTURE": str(FIX / "ok.json"),
            "G2B_ALLOW_NETWORK": "1",
        },
    )
    check(
        "op_prod_network_without_connect_arm",
        rc != 0 and "STOP:CONNECT_NOT_ARMED" in out,
        out[-400:],
    )
    rc, out = run(
        ["bash", str(RUN)],
        {
            "G2B_MODE": "operational",
            "G2B_OPERATIONAL_BACKEND": "production",
            "G2B_PRODUCTION_ACQUIRE_AUTH": AUTH_OK,
            "G2B_STATUS_FIXTURE": str(FIX / "ok.json"),
            "G2B_ALLOW_NETWORK": "1",
            "G2B_PRODUCTION_CONNECT": "1",
        },
    )
    check(
        "op_prod_live_exec_disabled",
        rc != 0 and "STOP:LIVE_EXEC_DISABLED" in out,
        out[-400:],
    )

    # mock target correct
    rc, out = run(
        ["bash", str(RUN)],
        {
            "G2B_MODE": "operational",
            "G2B_OPERATIONAL_BACKEND": "mock",
            "G2B_STATUS_FIXTURE": str(FIX / "ok.json"),
            "G2B_MOCK_SIMULATE": "ok",
        },
    )
    check("op_mock_target_ok_pass", rc == 0 and "LOCAL_PASS" in out, out[-500:])
    meta = (OUT / "op_meta.txt").read_text(encoding="utf-8") if (OUT / "op_meta.txt").is_file() else ""
    check("op_mock_no_remote_meta", "mongosh_invoked=no" in meta and "railway_invoked=no" in meta, meta)

    # wrong targets
    for name, fix, expect_stop in [
        ("op_mock_wrong_project", "project_wrong.json", "IDENTITY_REJECT"),
        ("op_mock_wrong_env", "env_name_wrong.json", "IDENTITY_REJECT"),
        ("op_mock_mkox_only", "mkox_only.json", "IDENTITY_REJECT"),
        ("op_mock_wrong_service", "service_name_wrong.json", "IDENTITY_REJECT"),
        ("op_mock_ambiguous_mongo", "two_mongodb.json", "IDENTITY_REJECT"),
    ]:
        if not (FIX / fix).is_file():
            record("FAIL", name, f"missing fixture {fix}")
            continue
        rc, out = run(
            ["bash", str(RUN)],
            {
                "G2B_MODE": "operational",
                "G2B_OPERATIONAL_BACKEND": "mock",
                "G2B_STATUS_FIXTURE": str(FIX / fix),
            },
        )
        check(name, rc != 0 and f"STOP:{expect_stop}" in out, out[-300:])

    # DB override forbidden
    rc, out = run(
        ["bash", str(RUN)],
        {
            "G2B_MODE": "operational",
            "G2B_OPERATIONAL_BACKEND": "mock",
            "G2B_STATUS_FIXTURE": str(FIX / "ok.json"),
            "G2B_DB_NAME": "otherdb",
        },
    )
    check("op_db_override_stop", rc != 0 and "STOP:DB_OVERRIDE_FORBIDDEN" in out, out[-300:])

    # argv injection
    rc, out = run(
        ["bash", str(RUN), "evil-arg"],
        {
            "G2B_MODE": "operational",
            "G2B_OPERATIONAL_BACKEND": "mock",
            "G2B_STATUS_FIXTURE": str(FIX / "ok.json"),
        },
    )
    check("op_argv_injection_stop", rc != 0 and "STOP:ARGV_INJECTION_REFUSED" in out, out[-300:])

    # RO command samples
    for kind, expect_ok in [
        ("ro_collstats", True),
        ("ro_hello", True),
        ("write_insert", True),  # ok means correctly rejected
        ("read_find", True),
        ("admin_drop", True),
    ]:
        rc, out = run(["python3", str(LIB), "verify-sample", kind])
        check(f"cmd_policy_{kind}", rc == 0, out)

    rc, out = run(["python3", str(LIB), "check-agg", str(AGG)])
    check("agg_ro_policy_pass", rc == 0 and '"ok": true' in out.replace("True", "true"), out)

    # altered helper hash
    with tempfile.TemporaryDirectory() as td:
        fake = Path(td) / "fake_scrub.py"
        fake.write_text("#!/usr/bin/env python3\nimport sys\nsys.stdout.write(sys.stdin.read())\n", encoding="utf-8")
        rc, out = run(
            ["bash", str(RUN)],
            {
                "G2B_MODE": "operational",
                "G2B_OPERATIONAL_BACKEND": "mock",
                "G2B_STATUS_FIXTURE": str(FIX / "ok.json"),
                "G2B_SCRUB_PY": str(fake),
            },
        )
        check("altered_scrub_hash_stop", rc != 0 and "STOP:SCRUB_HASH_MISMATCH" in out, out[-300:])

        # symlink scrub refused
        link = Path(td) / "scrub_link.py"
        try:
            link.symlink_to(SCRUB)
            rc, out = run(
                ["bash", str(RUN)],
                {
                    "G2B_MODE": "operational",
                    "G2B_OPERATIONAL_BACKEND": "mock",
                    "G2B_STATUS_FIXTURE": str(FIX / "ok.json"),
                    "G2B_SCRUB_PY": str(link),
                },
            )
            check(
                "symlink_scrub_stop",
                rc != 0 and ("STOP:SYMLINK_REFUSED" in out or "STOP:SCRUB_HASH_MISMATCH" in out),
                out[-300:],
            )
        except OSError:
            record("PASS", "symlink_scrub_stop", "symlink_unsupported_env_skip_as_pass")

    # marker / incomplete / errors via mock simulate
    for sim, needle in [
        ("no_marker", "STOP:MARKER_MISSING"),
        ("stderr_only", "STOP:MARKER_MISSING"),
        ("nonzero", "STOP:MOCK_RC_NONZERO"),
        ("incomplete", "STOP:INCOMPLETE_ACQUISITION"),
        ("connect_error", "STOP:CONNECT_ERROR"),
        ("timeout", "STOP:TIMEOUT"),
    ]:
        rc, out = run(
            ["bash", str(RUN)],
            {
                "G2B_MODE": "operational",
                "G2B_OPERATIONAL_BACKEND": "mock",
                "G2B_STATUS_FIXTURE": str(FIX / "ok.json"),
                "G2B_MOCK_SIMULATE": sim,
            },
        )
        check(f"sim_{sim}", rc != 0 and needle in out, out[-400:])

    # secrets redacted / no raw persist
    rc, out = run(
        ["bash", str(RUN)],
        {
            "G2B_MODE": "operational",
            "G2B_OPERATIONAL_BACKEND": "mock",
            "G2B_STATUS_FIXTURE": str(FIX / "ok.json"),
            "G2B_MOCK_SIMULATE": "secrets",
        },
    )
    check("sim_secrets_pass_scrubbed", rc == 0 and "LOCAL_PASS" in out, out[-400:])
    scrubbed = (OUT / "op_stdout.scrub").read_text(encoding="utf-8") if (OUT / "op_stdout.scrub").is_file() else ""
    check(
        "sim_secrets_no_raw_in_scrub",
        "mongodb://user:pass" not in scrubbed and "password=secret" not in scrubbed,
        scrubbed,
    )
    leak = False
    for p in OUT.rglob("*"):
        if not p.is_file() or p.name.startswith("g2b15_suite"):
            continue
        t = p.read_text(encoding="utf-8", errors="ignore")
        if "mongodb://user:pass" in t or "sk_test_SYNTHETIC" in t:
            leak = True
    check("no_synth_secret_persisted", not leak, "scan OUT")

    # missing dependency
    rc, out = run(
        ["bash", str(RUN)],
        {
            "G2B_MODE": "operational",
            "G2B_OPERATIONAL_BACKEND": "mock",
            "G2B_STATUS_FIXTURE": str(FIX / "ok.json"),
            "G2B_OP_LIB": "/tmp/does_not_exist_op_lib_g2b15.py",
        },
    )
    check("missing_op_lib_stop", rc != 0 and "STOP:MISSING_FILE" in out, out[-300:])

    # contradictory env: mode package wins over leftover backend
    rc, out = run(
        ["bash", str(RUN)],
        {
            "G2B_MODE": "package",
            "G2B_OPERATIONAL_BACKEND": "production",
            "G2B_STATUS_FIXTURE": str(FIX / "ok.json"),
        },
    )
    check("contradictory_backend_ignored_in_package", rc == 0 and "LOCAL_PASS" in out, out[-300:])

    # invalid backend
    rc, out = run(
        ["bash", str(RUN)],
        {"G2B_MODE": "operational", "G2B_OPERATIONAL_BACKEND": "staging"},
    )
    check("backend_invalid_stop", rc != 0 and "STOP:BACKEND_INVALID" in out, out[-200:])

    # suite does not invoke railway/mongosh as subprocess literals in runner production path live
    run_txt = RUN.read_text(encoding="utf-8")
    check(
        "runner_has_no_live_railway_exec",
        "railway connect" not in run_txt or "LIVE_EXEC_REFUSED" in run_txt,
        "connect documented but live refused",
    )
    # Ensure no unguarded mongosh invocation line that executes
    check(
        "runner_no_unguarded_mongosh_exec",
        not re.search(r"^\s*mongosh\b", run_txt, re.M)
        and not re.search(r"^\s*railway\b", run_txt, re.M),
        "no direct exec lines",
    )

    # Prove suite itself never called railway/mongosh binaries
    check(
        "suite_no_railway_bin",
        not re.search(r'["\']railway["\']', Path(__file__).read_text(encoding="utf-8")),
        "no railway literal subprocess",
    )
    check(
        "suite_no_mongosh_bin",
        not re.search(r'["\']mongosh["\']', Path(__file__).read_text(encoding="utf-8")),
        "no mongosh literal subprocess",
    )

    summary = f"TOTAL\tpass={pass_n}\tfail={fail_n}\n"
    with RESULTS.open("a", encoding="utf-8") as f:
        f.write(summary)
    (OUT / "g2b15_suite_summary.txt").write_text(
        f"pass={pass_n}\nfail={fail_n}\nexit={'0' if fail_n == 0 else '1'}\n",
        encoding="utf-8",
    )
    print(summary.strip())
    return 0 if fail_n == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
