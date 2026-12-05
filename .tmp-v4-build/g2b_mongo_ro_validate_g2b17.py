#!/usr/bin/env python3
"""G2B-17 suite — Railway CLI resolve + remote-exec readiness. No railway/mongosh exec."""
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
OUT = Path("/tmp/g2b-mongo-v5-1-7")
FIX = Path("/tmp/g2b-mongo-fixtures-g2b13")
RUN = Path("/tmp/g2b_mongo_ro_run_v5_1_7.sh")
RUN516 = Path("/tmp/g2b_mongo_ro_run_v5_1_6.sh")
RESOLVE = Path("/tmp/g2b_mongo_ro_rail_cli_resolve_v5_1_7.py")
LIVE_LIB = Path("/tmp/g2b_mongo_ro_live_exec_lib_v5_1_7.py")
SCRUB = Path("/tmp/g2b_mongo_ro_scrub_v5_1_4.py")
AGG = Path("/tmp/g2b_mongo_ro_agg_v5_1_4.js")

EXPECT_516 = "cc5c4929009221de7ada0a34ee41326548f6f6fceab8d947b877700b835ceb0e"
EXPECT_SCRUB = "ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced"
EXPECT_AGG = "02e0680279ec12ae4cddd3abe66786811e05861c490dddc068f73874a5dccb8f"
EXPECT_RAIL_ELF = "78023dc6b11713bd356b09bef2f941a1b43603d55c24da72c73c756af847bf2b"

CONNECT_AUTH = (
    "OMNIA — AUTORIZZAZIONE ESPLICITA — G2-B-MONGO-RO-AGG — UNA SOLA CONNESSIONE PRODUCTION"
)

pass_n = 0
fail_n = 0
RESULTS = OUT / "g2b17_suite_results.tsv"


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
    for n in ("ok.json", "mkox_only.json", "project_wrong.json"):
        if (src / n).is_file():
            shutil.copy2(src / n, FIX / n)


def main() -> int:
    global pass_n, fail_n
    OUT.mkdir(parents=True, exist_ok=True)
    os.chmod(OUT, 0o700)
    RESULTS.write_text("", encoding="utf-8")
    ensure_fix()

    check("v516_immutable", sha(RUN516) == EXPECT_516, sha(RUN516))
    check("scrub_immutable", sha(SCRUB) == EXPECT_SCRUB, sha(SCRUB))
    check("agg_immutable", sha(AGG) == EXPECT_AGG, sha(AGG))
    check("present_run517", RUN.is_file() and not RUN.is_symlink(), str(RUN))
    check("present_resolve", RESOLVE.is_file(), str(RESOLVE))
    check("distinct_from_516", sha(RUN) != EXPECT_516, "new hash")
    rc, _ = run(["bash", "-n", str(RUN)])
    check("bash_n", rc == 0, f"rc={rc}")

    # CLI resolve off-PATH
    rc, out = run(["python3", str(RESOLVE), "resolve"])
    check("resolve_ok", rc == 0, out[-400:])
    try:
        data = json.loads(out)
    except json.JSONDecodeError:
        data = {}
    check("resolve_pin_ok", data.get("pin_ok") is True and data.get("sha256") == EXPECT_RAIL_ELF, str(data)[:300])
    check("resolve_elf", data.get("is_elf") is True, str(data.get("is_elf")))
    check("resolve_not_executed", data.get("executed") is False, str(data.get("executed")))
    check("resolve_off_path", data.get("on_path") is False, str(data.get("on_path")))
    check("resolve_path_contains_railway_cli", "@railway/cli" in str(data.get("path", "")), str(data.get("path")))

    # Fake ELF with wrong pin: resolver must fall through to pinned default ELF
    with tempfile.TemporaryDirectory() as td:
        fake = Path(td) / "railway"
        fake.write_bytes(b"\x7fELF" + b"\x00" * 100)
        rc, out = run(
            ["python3", str(RESOLVE), "resolve"],
            {"G2B_RAILWAY_BIN": str(fake), "G2B_RAILWAY_PIN": "1"},
        )
        try:
            d2 = json.loads(out)
        except json.JSONDecodeError:
            d2 = {}
        check(
            "resolve_skips_bad_pin_to_default",
            rc == 0 and d2.get("sha256") == EXPECT_RAIL_ELF,
            out[-300:],
        )

    # mock readiness still works
    rc, out = run(["bash", str(RUN)], base_ready())
    check("mock_ready_pass", rc == 0 and "LOCAL_PASS" in out, out[-300:])

    # live readiness with real CLI resolve (no attempt connect)
    rc, out = run(
        ["bash", str(RUN)],
        base_ready({"G2B_CONNECT_BACKEND": "live"}),
    )
    check("live_ready_cli_resolved", rc == 0 and "LOCAL_PASS" in out, out[-400:])
    res_path = OUT / "railway_cli_resolve.json"
    check("live_ready_wrote_resolve", res_path.is_file(), str(res_path))
    if res_path.is_file():
        rj = json.loads(res_path.read_text(encoding="utf-8"))
        check("live_ready_pin", rj.get("pin_ok") is True, str(rj)[:200])

    # remote-exec readiness with arms — should PASS without REMOTE_BIN_REFUSED
    rc, out = run(
        ["bash", str(RUN)],
        base_ready(
            {
                "G2B_CONNECT_BACKEND": "live",
                "G2B_ATTEMPT_CONNECT": "1",
                "G2B_REMOTE_EXEC": "1",
                "G2B_REMOTE_BINARIES": "1",
            }
        ),
    )
    check(
        "remote_exec_ready_pass",
        rc == 0 and "LOCAL_PASS" in out and "REMOTE_BIN_REFUSED" not in out,
        out[-500:],
    )
    meta = (OUT / "op_meta.txt").read_text(encoding="utf-8") if (OUT / "op_meta.txt").is_file() else ""
    check(
        "remote_exec_ready_meta",
        "remote_exec_ready=yes" in meta
        and "connected=no" in meta
        and "railway_invoked=no" in meta
        and "network=no" in meta,
        meta,
    )
    plan = OUT / "planned_connect.json"
    check("planned_connect_written", plan.is_file(), str(plan))
    if plan.is_file():
        pj = json.loads(plan.read_text(encoding="utf-8"))
        check("planned_uses_abs_railway", "@railway/cli" in str(pj.get("railway_bin", pj.get("railway"))), str(pj)[:300])
        check("planned_not_executed", pj.get("executed") is False, str(pj.get("executed")))

    # Attempting actual connect flag still blocked
    rc, out = run(
        ["bash", str(RUN)],
        base_ready(
            {
                "G2B_CONNECT_BACKEND": "live",
                "G2B_ATTEMPT_CONNECT": "1",
                "G2B_REMOTE_EXEC": "1",
                "G2B_REMOTE_BINARIES": "1",
                "G2B_REMOTE_CONNECT_EXEC": "1",
            }
        ),
    )
    check(
        "remote_connect_still_blocked",
        rc != 0 and "STOP:REMOTE_CONNECT_BLOCKED" in out,
        out[-400:],
    )

    # Without remote arms still disabled
    rc, out = run(
        ["bash", str(RUN)],
        base_ready(
            {
                "G2B_CONNECT_BACKEND": "live",
                "G2B_ATTEMPT_CONNECT": "1",
            }
        ),
    )
    check("remote_exec_disabled", rc != 0 and "STOP:REMOTE_EXEC_DISABLED" in out, out[-300:])

    rc, out = run(
        ["bash", str(RUN)],
        base_ready(
            {
                "G2B_CONNECT_BACKEND": "live",
                "G2B_ATTEMPT_CONNECT": "1",
                "G2B_REMOTE_EXEC": "1",
            }
        ),
    )
    check("remote_bin_disabled", rc != 0 and "STOP:REMOTE_BIN_DISABLED" in out, out[-300:])

    # V5.1.6 still ends with REMOTE_BIN_REFUSED when fully armed
    rc, out = run(
        ["bash", str(RUN516)],
        {
            "G2B_MODE": "operational",
            "G2B_OPERATIONAL_BACKEND": "production",
            "G2B_PRODUCTION_PHASE": "readiness",
            "G2B_CONNECT_BACKEND": "live",
            "G2B_PRODUCTION_CONNECT_AUTH": CONNECT_AUTH,
            "G2B_LIVE_EXEC": "1",
            "G2B_ALLOW_NETWORK": "1",
            "G2B_PRODUCTION_CONNECT": "1",
            "G2B_STATUS_FIXTURE": str(FIX / "ok.json"),
            "G2B_SKIP_CLI_CHECK": "1",
            "G2B_ATTEMPT_CONNECT": "1",
            "G2B_REMOTE_EXEC": "1",
            "G2B_REMOTE_BINARIES": "1",
        },
    )
    check("v516_still_remote_bin_refused", rc != 0 and "STOP:REMOTE_BIN_REFUSED" in out, out[-300:])

    # Identity reject still works on live path
    if (FIX / "mkox_only.json").is_file():
        rc, out = run(
            ["bash", str(RUN)],
            base_ready({"G2B_CONNECT_BACKEND": "live", "G2B_STATUS_FIXTURE": str(FIX / "mkox_only.json")}),
        )
        check("live_mkox_reject", rc != 0 and "STOP:IDENTITY_REJECT" in out, out[-300:])

    # No railway/mongosh subprocess in suite or unguarded runner exec
    run_txt = RUN.read_text(encoding="utf-8")
    check("runner_no_unguarded_railway", not re.search(r"^\s*railway\b", run_txt, re.M) and not re.search(r"^\s*\"?\$\{?RAILWAY_BIN", run_txt, re.M), "no exec")
    # Ensure we never have bare execution of $RAILWAY_BIN without comment-only — look for exec lines
    check(
        "runner_no_exec_railway_bin",
        not re.search(r"^\s*(exec\s+)?(\"\$RAILWAY_BIN\"|\$RAILWAY_BIN)\b", run_txt, re.M),
        "no RAILWAY_BIN exec",
    )
    suite_src = Path(__file__).read_text(encoding="utf-8")
    check("suite_no_railway_literal_exec", not re.search(r'run\(\[.*"railway"', suite_src), "ok")
    check("suite_no_mongosh_literal_exec", not re.search(r'["\']mongosh["\']', suite_src), "ok")

    # Altered scrub still fails
    with tempfile.TemporaryDirectory() as td:
        fake = Path(td) / "scrub.py"
        fake.write_text("import sys\nsys.stdout.write(sys.stdin.read())\n", encoding="utf-8")
        rc, out = run(["bash", str(RUN)], base_ready({"G2B_SCRUB_PY": str(fake)}))
        check("altered_scrub", rc != 0 and "STOP:SCRUB_HASH_MISMATCH" in out, out[-200:])

    # Connect auth still required
    e = base_ready({"G2B_CONNECT_BACKEND": "live"})
    e.pop("G2B_PRODUCTION_CONNECT_AUTH")
    rc, out = run(["bash", str(RUN)], e)
    check("connect_auth_required", rc != 0 and "STOP:CONNECT_AUTH_REQUIRED" in out, out[-200:])

    summary = f"TOTAL\tpass={pass_n}\tfail={fail_n}\n"
    RESULTS.open("a", encoding="utf-8").write(summary)
    (OUT / "g2b17_suite_summary.txt").write_text(
        f"pass={pass_n}\nfail={fail_n}\nexit={'0' if fail_n == 0 else '1'}\n", encoding="utf-8"
    )
    print(summary.strip())
    return 0 if fail_n == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
