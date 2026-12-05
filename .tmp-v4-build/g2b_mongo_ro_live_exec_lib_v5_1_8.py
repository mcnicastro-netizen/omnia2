#!/usr/bin/env python3
"""G2B-20 LIVE_EXEC library V5.1.8 — extends G2B-17; mock only, no network.

Adds tunnel-only planned cmdline. Does not invoke railway/mongosh.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

EXPECT_SCRUB = "ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced"
EXPECT_PROBE = "2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d"
EXPECT_AGG = "02e0680279ec12ae4cddd3abe66786811e05861c490dddc068f73874a5dccb8f"

# Future Founder formulas (exact match). Not issued by G2B-16.
CONNECT_AUTH_EXPECTED = (
    "OMNIA — AUTORIZZAZIONE ESPLICITA — G2-B-MONGO-RO-AGG — UNA SOLA CONNESSIONE PRODUCTION"
)
ACQUIRE_AUTH_EXPECTED = (
    "OMNIA — AUTORIZZAZIONE ESPLICITA — G2-B-MONGO-RO-AGG — UNA SOLA ACQUISIZIONE PRODUCTION"
)

FORBIDDEN_CMD_PATTERNS = [
    (r"\binsertOne\b", "insertOne"),
    (r"\binsertMany\b", "insertMany"),
    (r"\bupdateOne\b", "updateOne"),
    (r"\bupdateMany\b", "updateMany"),
    (r"\bdeleteOne\b", "deleteOne"),
    (r"\bdeleteMany\b", "deleteMany"),
    (r"\breplaceOne\b", "replaceOne"),
    (r"\bfindAndModify\b", "findAndModify"),
    (r"\bcreateIndex\b", "createIndex"),
    (r"\bcreateIndexes\b", "createIndexes"),
    (r"\bdropIndex\b", "dropIndex"),
    (r"\bdropIndexes\b", "dropIndexes"),
    (r"\breIndex\b", "reIndex"),
    (r"\bcollMod\b", "collMod"),
    (r"\bdropDatabase\b", "dropDatabase"),
    (r"\bfindOne\b", "findOne"),
    (r"\.find\s*\(", "find"),
    (r"\$sample", "$sample"),
    (r"\$out\b", "$out"),
    (r"\$merge\b", "$merge"),
    (r"\baggregate\s*\(", "aggregate"),
    (r"mongodump", "mongodump"),
    (r"mongorestore", "mongorestore"),
    (r"\bmapReduce\b", "mapReduce"),
]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def strip_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"//.*?$", "", text, flags=re.M)
    return text


def check_agg_ro_policy(agg_path: Path) -> list[str]:
    text = agg_path.read_text(encoding="utf-8")
    stripped = strip_comments(text)
    errors: list[str] = []
    for pat, name in FORBIDDEN_CMD_PATTERNS:
        if re.search(pat, stripped):
            errors.append(f"forbidden:{name}")
    if not re.search(r'\bDB_NAME\s*=\s*"omnia"\s*;', text):
        errors.append("db_not_omnia")
    return errors


def planned_connect_cmdline(agg_js: str, railway_bin: str = "railway") -> dict:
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
        "stdin": f'load("{agg_js}")\n',
        "db_locked": "omnia",
        "service_locked": "MongoDB",
        "railway_bin": railway_bin,
        "executed": False,
        "note": "tunnel-only is the RO channel-verify path; acquire still uses stdin load(agg)",
    }


def scrub_text(scrub_py: Path, raw: str) -> tuple[int, str]:
    p = subprocess.run(
        ["python3", str(scrub_py)],
        input=raw,
        text=True,
        capture_output=True,
        env={**os.environ, "G2B_SCRUB_MODE": "sanitize"},
        check=False,
    )
    return p.returncode, p.stdout


def run_readiness_mock(out_dir: Path, scrub_py: Path, agg_js: str, simulate: str = "ok") -> int:
    """Connection readiness mock — no remote. simulate: ok|rail_missing|auth_fail|timeout|secrets|incomplete"""
    out_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(out_dir, 0o700)

    if simulate == "rail_missing":
        print("STOP:RAIL_CLI_MISSING", flush=True)
        return 1
    if simulate == "mongosh_missing":
        print("STOP:MONGOSH_MISSING", flush=True)
        return 1
    if simulate == "auth_fail":
        print("STOP:RAIL_AUTH_FAIL", flush=True)
        return 1
    if simulate == "timeout":
        print("STOP:TIMEOUT", flush=True)
        return 1
    if simulate == "incomplete":
        print("STOP:INCOMPLETE_READY", flush=True)
        return 1

    plan = planned_connect_cmdline(agg_js)
    raw = "> G2B_STDIN_PROBE_OK\n"
    if simulate == "secrets":
        raw += "mongodb://user:pass@host/db\npassword=secret\n"
    rc, scrubbed = scrub_text(scrub_py, raw)
    if rc != 0:
        print("STOP:SCRUBBER_FAILED", flush=True)
        return 1
    (out_dir / "ready_stdout.scrub").write_text(
        scrubbed if scrubbed.endswith("\n") else scrubbed + "\n", encoding="utf-8"
    )
    if "G2B_STDIN_PROBE_OK" not in scrubbed.splitlines():
        print("STOP:MARKER_MISSING", flush=True)
        return 1
    if "mongodb://user:pass" in scrubbed or "password=secret" in scrubbed:
        print("STOP:SCRUB_LEAK", flush=True)
        return 1

    meta = {
        "phase": "readiness",
        "connection_ready": True,
        "connected": False,
        "acquired": False,
        "railway_invoked": False,
        "mongosh_invoked": False,
        "network": False,
        "remote_exec": False,
        "live_exec_armed": True,
        "plan": plan,
    }
    (out_dir / "ready_meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    (out_dir / "op_meta.txt").write_text(
        "phase=readiness\nconnection_ready=yes\nconnected=no\nacquired=no\n"
        "railway_invoked=no\nmongosh_invoked=no\nnetwork=no\nremote_exec=no\nmarker=ok\n",
        encoding="utf-8",
    )
    print("LOCAL_PASS", flush=True)
    return 0


def verify_sample(kind: str) -> int:
    samples = {
        "ro_collstats": "runCmd(d, { collStats: name })",
        "write_insert": "db.users.insertOne({x:1})",
        "read_find": "db.users.find({})",
        "admin_drop": "db.dropDatabase()",
    }
    text = samples.get(kind, "")
    errs = [n for pat, n in FORBIDDEN_CMD_PATTERNS if re.search(pat, text)]
    if kind.startswith("ro_"):
        ok = len(errs) == 0
    else:
        ok = len(errs) > 0
    print(json.dumps({"ok": ok, "kind": kind, "errors": errs}))
    return 0 if ok else 10


def which_report() -> int:
    """Report whether real binaries exist — never executes them."""
    print(
        json.dumps(
            {
                "railway_on_path": shutil.which("railway") is not None,
                "mongosh_on_path": shutil.which("mongosh") is not None,
                "invoked": False,
            }
        )
    )
    return 0


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        return 2
    cmd = argv[1]
    if cmd == "readiness-mock":
        return run_readiness_mock(Path(argv[2]), Path(argv[3]), argv[4], argv[5] if len(argv) > 5 else "ok")
    if cmd == "check-agg":
        errs = check_agg_ro_policy(Path(argv[2]))
        print(json.dumps({"ok": len(errs) == 0, "errors": errs}))
        return 0 if not errs else 10
    if cmd == "verify-sample":
        return verify_sample(argv[2])
    if cmd == "planned-cmdline":
        rbin = argv[3] if len(argv) > 3 else "railway"
        print(json.dumps(planned_connect_cmdline(argv[2], rbin), indent=2))
        return 0
    if cmd == "which-report":
        return which_report()
    if cmd == "expected-connect-auth":
        print(CONNECT_AUTH_EXPECTED)
        return 0
    if cmd == "expected-acquire-auth":
        print(ACQUIRE_AUTH_EXPECTED)
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
