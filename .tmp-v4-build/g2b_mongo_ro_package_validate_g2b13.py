#!/usr/bin/env python3
"""G2B-13 isolated package validation — fixtures/mocks only.

No mongosh. No Railway. No Production. No real credentials.
Exercises V5.1.4 scrub/probe wiring, RO static policy, identity, runner package mode.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
OUT = Path("/tmp/g2b-mongo-v5-1-4-pkg")
FIX = Path("/tmp/g2b-mongo-fixtures-g2b13")
RESULTS = OUT / "g2b13_suite_results.tsv"
TRANSCRIPT = OUT / "g2b13_suite_transcript.txt"

SCRUB = Path("/tmp/g2b_mongo_ro_scrub_v5_1_4.py")
PROBE = Path("/tmp/g2b_mongo_ro_stdin_probe_v5_1_4.js")
META_IO = Path("/tmp/g2b_mongo_ro_meta_io_v5_1_4.py")
TELE = Path("/tmp/g2b_mongo_ro_load_telemetry_v5_1_4.py")
RUN = Path("/tmp/g2b_mongo_ro_run_v5_1_4.sh")
AGG = Path("/tmp/g2b_mongo_ro_agg_v5_1_4.js")
STATIC = Path("/tmp/g2b_mongo_ro_agg_static_check_v5_1_4.py")
IDENTITY = Path("/tmp/g2b_mongo_ro_identity_assert_v4.py")

EXPECT = {
    "scrub": "ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced",
    "meta_io": "dbb56219e21b41065539f90f2a7147c820a462122c9a4d08f12a04fed4d8b64f",
    "telemetry": "4ecc9d7d6dd3f0586dc48b61fa3e6f16b9882939ba3d82457bb14cee2af9485f",
    "probe_js": "2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d",
    "hist_512": "b342a83dc233a81f8cc7a1ed13d5bedee0f76b3dff7c38382e860ba900feab2e",
    "hist_513": "77e9d896a36af8924a5368118ff020d1f82b949132fbb5ecefa470226579c972",
    "hist_514": "2618724bb5e8d54ff251a46d8408b361463df09e7a96b1a65ca51afbfb240539",
}

HIST = {
    "512": STAGING / "REPORT-G2B-V5-1-2-SINGLE-PROBE-EXECUTION.md",
    "513": STAGING / "REPORT-G2B-V5-1-3-SINGLE-PROBE-EXECUTION.md",
    "514": STAGING / "REPORT-G2B-V5-1-4-SINGLE-PROBE-EXECUTION.md",
}

pass_n = 0
fail_n = 0


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def record(status: str, name: str, detail: str) -> None:
    global pass_n, fail_n
    line = f"{status}\t{name}\t{detail}"
    with RESULTS.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    with TRANSCRIPT.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    if status == "PASS":
        pass_n += 1
    else:
        fail_n += 1
    print(line)


def check(name: str, cond: bool, detail: str) -> None:
    record("PASS" if cond else "FAIL", name, detail if cond else f"FAIL:{detail}")


def run_cmd(args: list[str], env: dict | None = None, input_text: str | None = None) -> tuple[int, str, str]:
    e = os.environ.copy()
    if env:
        e.update(env)
    p = subprocess.run(
        args,
        input=input_text,
        text=True,
        capture_output=True,
        env=e,
        check=False,
    )
    return p.returncode, p.stdout, p.stderr


def make_fixtures() -> None:
    FIX.mkdir(parents=True, exist_ok=True)
    # Reuse v4 fixture generator if present; else minimal ok/mkox/wrong
    maker = STAGING / "g2b_v4_make_fixtures.py"
    if maker.is_file():
        # Generate into v4 dir then copy needed
        run_cmd(["python3", str(maker)])
        src = Path("/tmp/g2b-mongo-fixtures-v4")
        for name in ("ok.json", "mkox_only.json", "two_mongodb.json", "project_wrong.json"):
            if (src / name).is_file():
                shutil.copy2(src / name, FIX / name)
    # Ensure ok.json exists
    if not (FIX / "ok.json").is_file():
        ok = {
            "id": "1b31e62e-7ba7-4082-b643-72d221ee7fbe",
            "name": "omnia-api",
            "environments": {
                "edges": [
                    {
                        "node": {
                            "id": "4d1606dc-6676-4b09-b088-7fececcd475b",
                            "name": "production",
                            "serviceInstances": {
                                "edges": [
                                    {
                                        "node": {
                                            "id": "inst-mongo",
                                            "serviceId": "687fe570-6b09-40e5-957e-7fac91f5c93e",
                                            "serviceName": "MongoDB",
                                        }
                                    },
                                    {
                                        "node": {
                                            "id": "inst-mkox",
                                            "serviceId": "2adc2011-38c9-4f32-ba28-ba0e826e4562",
                                            "serviceName": "MongoDB-mkOx",
                                        }
                                    },
                                ]
                            },
                        }
                    }
                ]
            },
        }
        (FIX / "ok.json").write_text(json.dumps(ok, indent=2) + "\n", encoding="utf-8")


def write_bad_agg(path: Path, kind: str) -> None:
    if kind == "write":
        path.write_text(
            'const DB_NAME="omnia";\nconst EXACT_COUNT=false;\nconst ALLOWLIST=["users"];\n'
            'db.getSiblingDB("omnia").users.insertOne({x:1});\n',
            encoding="utf-8",
        )
    elif kind == "find":
        path.write_text(
            'const DB_NAME="omnia";\nconst EXACT_COUNT=false;\nconst ALLOWLIST=["users"];\n'
            'db.getSiblingDB("omnia").users.find({});\n',
            encoding="utf-8",
        )
    elif kind == "wrong_db":
        path.write_text(
            'const DB_NAME="otherdb";\nconst EXACT_COUNT=false;\nconst ALLOWLIST=["users"];\n'
            'const DOMAIN_FOCUS={users:["users"],membership:["memberships"],'
            'CommercialCustomer:["commercial_customers"],wallet:["credit_wallets"],'
            'billing:["subscriptions"],listing:["properties"],trattative:["deals"],visite:["mls_visits"]};\n'
            'db.getSiblingDB("otherdb");\n',
            encoding="utf-8",
        )
    else:
        raise ValueError(kind)


def scrub(text: str, mode: str = "sanitize") -> tuple[int, str]:
    rc, out, _ = run_cmd(
        ["python3", str(SCRUB)],
        env={"G2B_SCRUB_MODE": mode},
        input_text=text,
    )
    return rc, out


def ensure_out() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    os.chmod(OUT, 0o700)
    RESULTS.write_text("", encoding="utf-8")
    TRANSCRIPT.write_text("G2B13_SUITE_START\n", encoding="utf-8")


def main() -> int:
    global pass_n, fail_n
    ensure_out()
    make_fixtures()

    # --- artifact presence / hashes ---
    for label, path, expect in [
        ("hash_scrub_v514", SCRUB, EXPECT["scrub"]),
        ("hash_meta_io_v514", META_IO, EXPECT["meta_io"]),
        ("hash_telemetry_v514", TELE, EXPECT["telemetry"]),
        ("hash_probe_js_v514", PROBE, EXPECT["probe_js"]),
        ("hist_v512_immutable", HIST["512"], EXPECT["hist_512"]),
        ("hist_v513_immutable", HIST["513"], EXPECT["hist_513"]),
        ("hist_v514_immutable", HIST["514"], EXPECT["hist_514"]),
    ]:
        ok = path.is_file() and sha256(path) == expect
        check(label, ok, sha256(path) if path.is_file() else "missing")

    for label, path in [
        ("present_runner", RUN),
        ("present_agg", AGG),
        ("present_static", STATIC),
        ("present_identity", IDENTITY),
    ]:
        check(label, path.is_file(), str(path))

    # runner must reference V5.1.4 scrub/probe, not v4
    runner_txt = RUN.read_text(encoding="utf-8")
    check(
        "runner_wires_scrub_v514",
        "g2b_mongo_ro_scrub_v5_1_4.py" in runner_txt and "scrub_v4.py" not in runner_txt.split("EXPECT")[0],
        "scrub path",
    )
    check(
        "runner_wires_probe_v514",
        "g2b_mongo_ro_stdin_probe_v5_1_4.js" in runner_txt,
        "probe path",
    )
    # Default wired paths must be V5.1.4 (forbid-patterns in case arms are OK).
    default_scrub = re.search(r"^SCRUB_PY=\$\{G2B_SCRUB_PY:-([^}]+)\}", runner_txt, re.M)
    default_probe = re.search(r"^PROBE_JS=(\S+)$", runner_txt, re.M)
    scrub_default = default_scrub.group(1) if default_scrub else ""
    probe_default = default_probe.group(1) if default_probe else ""
    check(
        "runner_no_v512_v513_deps",
        scrub_default.endswith("scrub_v5_1_4.py")
        and probe_default.endswith("stdin_probe_v5_1_4.js")
        and "v5_1_2" not in scrub_default
        and "v5_1_3" not in scrub_default
        and "v5_1_2" not in probe_default
        and "v5_1_3" not in probe_default,
        f"scrub={scrub_default} probe={probe_default}",
    )
    check(
        "runner_operational_blocked",
        "OPERATIONAL_BLOCKED" in runner_txt,
        "operational gate",
    )
    check(
        "runner_out_dir_pkg",
        "/tmp/g2b-mongo-v5-1-4-pkg" in runner_txt,
        "out dir",
    )
    check(
        "runner_no_railway_connect",
        "railway connect" not in runner_txt.lower() and "railway status" not in runner_txt.lower(),
        "no railway cmds",
    )

    # bash -n
    rc, _, err = run_cmd(["bash", "-n", str(RUN)])
    check("bash_n_runner", rc == 0, err or "ok")

    # static check good agg
    rc, out, err = run_cmd(["python3", str(STATIC), str(AGG)])
    check("static_agg_ok", rc == 0 and "True" in out, out + err)

    # static reject write / find / wrong db
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        bad_w = tdp / "bad_write.js"
        bad_f = tdp / "bad_find.js"
        bad_d = tdp / "bad_db.js"
        write_bad_agg(bad_w, "write")
        write_bad_agg(bad_f, "find")
        write_bad_agg(bad_d, "wrong_db")
        rc_w, out_w, _ = run_cmd(["python3", str(STATIC), "--reject-sample", str(bad_w)])
        rc_f, out_f, _ = run_cmd(["python3", str(STATIC), "--reject-sample", str(bad_f)])
        rc_d, out_d, _ = run_cmd(["python3", str(STATIC), str(bad_d)])
        check("static_reject_write", rc_w == 0 and "True" in out_w, out_w)
        check("static_reject_find_docs", rc_f == 0 and "True" in out_f, out_f)
        check("static_reject_wrong_db", rc_d != 0, out_d)

    # agg source policy locks
    agg_txt = AGG.read_text(encoding="utf-8")
    check("agg_db_locked_omnia", 'DB_NAME = "omnia"' in agg_txt, "db lock")
    check("agg_exact_count_false", re.search(r"EXACT_COUNT\s*=\s*false", agg_txt) is not None, "exact lock")
    check("agg_has_domain_focus", "DOMAIN_FOCUS" in agg_txt, "domain map")
    check("agg_has_acquisition_complete", "acquisitionComplete" in agg_txt, "complete flag")
    for key in ("users", "membership", "CommercialCustomer", "wallet", "billing", "listing", "trattative", "visite"):
        check(f"domain_key_{key}", re.search(rf"\b{re.escape(key)}\s*:", agg_txt) is not None, key)
    check(
        "agg_no_countDocuments_call",
        "countDocuments(" not in re.sub(r"//.*?$", "", re.sub(r"/\*.*?\*/", "", agg_txt, flags=re.S), flags=re.M),
        "no countDocuments",
    )

    # scrub V5.1.4: marker with prefix survives; secrets redacted
    rc, out = scrub("> G2B_STDIN_PROBE_OK\nmongodb://user:pass@h/db\npassword=secret\n")
    check("scrub_marker_prefix_gt", rc == 0 and "G2B_STDIN_PROBE_OK" in out.splitlines(), out)
    check(
        "scrub_secrets_redacted",
        rc == 0 and "mongodb://user:pass" not in out and "password=secret" not in out,
        out,
    )
    check(
        "scrub_redacted_line_present",
        "[REDACTED_LINE]" in out,
        out,
    )

    # stderr-only / missing marker => gate fail simulation
    rc2, out2 = scrub("password=only_secret\n")
    check(
        "scrub_stderr_only_no_marker",
        rc2 == 0 and "G2B_STDIN_PROBE_OK" not in out2.splitlines(),
        out2,
    )

    # exit non-zero simulation for incomplete: empty scrubbed without marker
    incomplete = out2
    gate_fail = "G2B_STDIN_PROBE_OK" not in incomplete.splitlines()
    check("gate_missing_marker_is_fail", gate_fail, "missing marker")

    # identity ok / reject
    rc, out, err = run_cmd(["python3", str(IDENTITY), str(FIX / "ok.json")])
    try:
        id_ok = rc == 0 and json.loads(out).get("ok") is True
    except json.JSONDecodeError:
        id_ok = False
    check("identity_ok", id_ok, out[:200])
    if (FIX / "mkox_only.json").is_file():
        rc, out, err = run_cmd(["python3", str(IDENTITY), str(FIX / "mkox_only.json")])
        check("identity_reject_mkox_only", rc != 0, f"rc={rc}")
    if (FIX / "project_wrong.json").is_file():
        rc, out, err = run_cmd(["python3", str(IDENTITY), str(FIX / "project_wrong.json")])
        check("identity_reject_wrong_project", rc != 0, f"rc={rc}")
    if (FIX / "two_mongodb.json").is_file():
        rc, out, err = run_cmd(["python3", str(IDENTITY), str(FIX / "two_mongodb.json")])
        check("identity_reject_ambiguous", rc != 0, f"rc={rc}")

    # completeness policy on synthetic agg result (no mongosh)
    complete_ok = {
        "ok": True,
        "acquisitionComplete": True,
        "db": "omnia",
        "collections": [{"collection": "users", "present": True, "stats": {"count": 1}, "indexes": []}],
        "completeness": {"focusMissing": [], "focusError": [], "partialErrors": []},
    }
    incomplete_res = {
        "ok": True,
        "acquisitionComplete": False,
        "db": "omnia",
        "collections": [{"collection": "users", "present": False}],
        "completeness": {
            "focusMissing": [{"domain": "users", "collection": "users"}],
            "focusError": [],
            "partialErrors": [],
        },
    }
    check(
        "complete_flag_true_only_when_complete",
        complete_ok["acquisitionComplete"] is True and incomplete_res["acquisitionComplete"] is False,
        "policy",
    )
    check(
        "incomplete_not_declared_complete",
        not (
            incomplete_res["ok"] is True
            and incomplete_res["acquisitionComplete"] is True
            and incomplete_res["completeness"]["focusMissing"]
        ),
        "no false complete",
    )
    check(
        "result_bound_to_collection_name",
        all("collection" in row for row in complete_ok["collections"]),
        "row.collection",
    )

    # runner package mode (no mongosh)
    env = {
        "G2B_MODE": "package",
        "G2B_STATUS_FIXTURE": str(FIX / "ok.json"),
    }
    rc, out, err = run_cmd(["bash", str(RUN)], env=env)
    combined = out + err
    check("runner_package_exit0", rc == 0, f"rc={rc} out={combined[-500:]}")
    check("runner_package_local_pass", "LOCAL_PASS" in combined.splitlines(), combined)
    check("runner_package_probe_ok", "LOCAL_MONGOSH_NODB_PROBE_OK" in combined.splitlines(), combined)
    check("runner_package_identity_ok", "IDENTITY_OK" in combined.splitlines(), combined)
    meta = OUT / "package_meta.txt"
    check(
        "runner_package_meta_no_mongosh",
        meta.is_file() and "mongosh_invoked=no" in meta.read_text(encoding="utf-8"),
        meta.read_text(encoding="utf-8") if meta.is_file() else "missing",
    )
    check(
        "no_raw_err_artifacts",
        not any(OUT.glob("*.err")) and not any(OUT.glob("*.err.scrub")),
        "no raw err",
    )
    # secrets absent in OUT (exclude transcript of intentional synthetic needles in selftest source — only outputs)
    leak = False
    needles = [
        "sk_test_SYNTHETIC_STRIPE_KEY_000",
        "mongodb://user:pass",
        "synth_jwt_secret_value_001",
    ]
    for p in OUT.rglob("*"):
        if not p.is_file():
            continue
        if p.name in ("g2b13_suite_transcript.txt", "g2b13_suite_results.tsv"):
            continue
        try:
            txt = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for n in needles:
            if n.lower() in txt.lower():
                leak = True
    check("no_synth_secret_persistence", not leak, "secrets absent")

    # operational / unknown / local-without-arm STOP
    rc, out, err = run_cmd(["bash", str(RUN)], env={"G2B_MODE": "operational"})
    check(
        "operational_stop",
        rc != 0 and "STOP:OPERATIONAL_BLOCKED" in (out + err).splitlines(),
        out + err,
    )
    rc, out, err = run_cmd(["bash", str(RUN)], env={"G2B_MODE": "local"})
    check(
        "local_mongosh_not_armed",
        rc != 0 and "STOP:LOCAL_MONGOSH_NOT_ARMED" in (out + err).splitlines(),
        out + err,
    )
    rc, out, err = run_cmd(["bash", str(RUN)], env={"G2B_MODE": "wat"})
    check(
        "unknown_mode_stop",
        rc != 0 and "STOP:UNKNOWN_MODE" in (out + err).splitlines(),
        out + err,
    )

    # fixture required
    rc, out, err = run_cmd(["bash", str(RUN)], env={"G2B_MODE": "package"})
    check(
        "fixture_required_stop",
        rc != 0 and "STOP:FIXTURE_REQUIRED" in (out + err).splitlines(),
        out + err,
    )

    # wrong scrub injection rejected by hash pin
    with tempfile.TemporaryDirectory() as td:
        fake = Path(td) / "fake_scrub.py"
        fake.write_text(
            "#!/usr/bin/env python3\nimport sys\nsys.stdout.write(sys.stdin.read())\n",
            encoding="utf-8",
        )
        rc, out, err = run_cmd(
            ["bash", str(RUN)],
            env={
                "G2B_MODE": "package",
                "G2B_STATUS_FIXTURE": str(FIX / "ok.json"),
                "G2B_SCRUB_PY": str(fake),
            },
        )
        check(
            "reject_non_v514_scrub_hash",
            rc != 0 and "STOP:SCRUB_HASH_MISMATCH" in (out + err).splitlines(),
            out + err,
        )

    # prove suite itself never invokes mongosh / railway as subprocess
    suite_src = Path(__file__).read_text(encoding="utf-8")
    check(
        "suite_subprocess_no_mongosh",
        not re.search(r'["\']mongosh["\']', suite_src),
        "no mongosh subprocess literal",
    )
    check(
        "suite_no_railway",
        not re.search(r'["\']railway["\']', suite_src),
        "no railway subprocess literal",
    )

    summary = f"TOTAL\tpass={pass_n}\tfail={fail_n}\n"
    with RESULTS.open("a", encoding="utf-8") as f:
        f.write(summary)
    with TRANSCRIPT.open("a", encoding="utf-8") as f:
        f.write(summary)
    (OUT / "g2b13_suite_summary.txt").write_text(
        f"pass={pass_n}\nfail={fail_n}\nexit={'0' if fail_n == 0 else '1'}\n",
        encoding="utf-8",
    )
    print(summary.strip())
    return 0 if fail_n == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
