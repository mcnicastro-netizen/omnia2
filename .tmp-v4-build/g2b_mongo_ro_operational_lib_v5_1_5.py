#!/usr/bin/env python3
"""G2B-15 operational library — mock pipeline + RO command policy.

No network. No mongosh. No Railway. Used by runner v5.1.5 and suite.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from pathlib import Path

EXPECT_SCRUB = "ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced"
EXPECT_PROBE = "2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d"
EXPECT_AGG = "02e0680279ec12ae4cddd3abe66786811e05861c490dddc068f73874a5dccb8f"

# Documented future Founder formula for a single Production acquire (NOT issued in G2B-15).
# Matching this string alone does NOT connect; NETWORK + CONNECT gates also required.
PRODUCTION_ACQUIRE_AUTH_EXPECTED = (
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

# Allowed runCommand shapes that agg_v5_1_4 may emit (static contract).
ALLOWED_RUNCOMMAND_KEYS = frozenset(
    {
        "hello",
        "buildInfo",
        "dbStats",
        "collStats",
        "listIndexes",
        "maxTimeMS",
        "scale",
    }
)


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
    if re.search(r'\bDB_NAME\s*=\s*"(?!omnia)[^"]+"\s*;', text):
        errors.append("db_non_omnia")
    if not re.search(r"\bEXACT_COUNT\s*=\s*false\b", text):
        errors.append("exact_count_unlocked")
    # Dynamic command construction: only Object.assign({}, cmd, {maxTimeMS})
    # Ensure no eval / Function constructor
    if re.search(r"\beval\s*\(", stripped) or re.search(r"\bFunction\s*\(", stripped):
        errors.append("dynamic_eval_forbidden")
    # Extract object keys passed to runCommand via simple patterns
    for m in re.finditer(r"runCmd\(\s*\w+\s*,\s*\{([^}]+)\}", stripped):
        body = m.group(1)
        keys = re.findall(r"([A-Za-z_][A-Za-z0-9_]*)\s*:", body)
        for k in keys:
            if k not in ALLOWED_RUNCOMMAND_KEYS:
                errors.append(f"runcommand_key_forbidden:{k}")
    return errors


def check_helpers(scrub: Path, probe: Path, agg: Path) -> list[str]:
    errs: list[str] = []
    if scrub.is_symlink() or probe.is_symlink() or agg.is_symlink():
        errs.append("symlink_helper")
    if not scrub.is_file() or sha256_file(scrub) != EXPECT_SCRUB:
        errs.append("scrub_hash_mismatch")
    if not probe.is_file() or sha256_file(probe) != EXPECT_PROBE:
        errs.append("probe_hash_mismatch")
    if not agg.is_file() or sha256_file(agg) != EXPECT_AGG:
        errs.append("agg_hash_mismatch")
    return errs


def scrub_text(scrub_py: Path, raw: str) -> tuple[int, str]:
    import subprocess

    p = subprocess.run(
        ["python3", str(scrub_py)],
        input=raw,
        text=True,
        capture_output=True,
        env={**os.environ, "G2B_SCRUB_MODE": "sanitize"},
        check=False,
    )
    return p.returncode, p.stdout


def mock_agg_payload(complete: bool = True, inject_secret_line: bool = False) -> str:
    """Synthetic scrubbed-bound payload: marker line + JSON aggregate (no PII)."""
    doc = {
        "ok": True,
        "acquisitionComplete": complete,
        "db": "omnia",
        "policy": {
            "allowlistOnly": True,
            "exactCountLockedFalse": True,
            "dbNameLocked": "omnia",
            "noDocumentExport": True,
            "partialNeverMeansComplete": True,
        },
        "collections": [
            {
                "collection": "users",
                "present": True,
                "domainFocus": ["users"],
                "stats": {
                    "countKind": "estimate_collstats",
                    "count": 3,
                    "size": 100,
                    "storageSize": 100,
                    "nindexes": 1,
                    "totalIndexSize": 10,
                },
                "exact": {"countKind": "skipped_by_policy", "count": None},
                "indexes": [{"name": "_id_", "key": {"_id": 1}, "unique": True, "sparse": False}],
            }
        ],
        "completeness": {"focusMissing": [], "focusError": [], "partialErrors": []},
    }
    if not complete:
        doc["acquisitionComplete"] = False
        doc["completeness"]["focusMissing"] = [{"domain": "users", "collection": "users"}]
        doc["collections"] = [{"collection": "users", "present": False, "domainFocus": ["users"]}]
    lines = ["> G2B_STDIN_PROBE_OK"]
    if inject_secret_line:
        lines.append("mongodb://user:pass@host/db")
        lines.append("password=secret")
    # JSON is not allowlisted — will become REDACTED; persist only structured file via mock writer
    lines.append("MOCK_AGG_JSON_FOLLOWING")
    return "\n".join(lines) + "\n", doc


def run_mock_pipeline(
    out_dir: Path,
    scrub_py: Path,
    *,
    simulate: str = "ok",
) -> int:
    """simulate: ok|no_marker|stderr_only|nonzero|incomplete|timeout|connect_error|secrets"""
    out_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(out_dir, 0o700)

    if simulate == "connect_error":
        (out_dir / "op_meta.txt").write_text("simulate=connect_error\ncomplete=no\n", encoding="utf-8")
        print("STOP:CONNECT_ERROR", flush=True)
        return 1
    if simulate == "timeout":
        (out_dir / "op_meta.txt").write_text("simulate=timeout\ncomplete=no\n", encoding="utf-8")
        print("STOP:TIMEOUT", flush=True)
        return 1
    if simulate == "nonzero":
        (out_dir / "op_meta.txt").write_text("simulate=nonzero\nrc=2\n", encoding="utf-8")
        print("STOP:MOCK_RC_NONZERO", flush=True)
        return 2

    complete = simulate != "incomplete"
    inject = simulate == "secrets"
    raw_marker_block, doc = mock_agg_payload(complete=complete, inject_secret_line=inject)

    if simulate == "no_marker":
        raw_marker_block = "password=secret\nonly noise\n"
    if simulate == "stderr_only":
        # stdout empty of marker; secrets only on a side channel we scrub and discard
        raw_marker_block = "password=secret\n"

    rc, scrubbed = scrub_text(scrub_py, raw_marker_block)
    if rc != 0:
        print("STOP:SCRUBBER_FAILED", flush=True)
        return 1

    # Never persist raw
    scrub_path = out_dir / "op_stdout.scrub"
    scrub_path.write_text(scrubbed if scrubbed.endswith("\n") else scrubbed + "\n", encoding="utf-8")
    os.chmod(scrub_path, 0o600)

    # Gate: marker must appear as exact allowlisted line in scrubbed stdout
    lines = [ln for ln in scrubbed.splitlines() if ln != ""]
    marker_ok = "G2B_STDIN_PROBE_OK" in lines
    if simulate == "stderr_only" or simulate == "no_marker":
        marker_ok = False

    if not marker_ok:
        (out_dir / "op_meta.txt").write_text(
            "rc=1\nmarker=missing\ncomplete=no\nbackend=mock\n", encoding="utf-8"
        )
        print("STOP:MARKER_MISSING", flush=True)
        return 1

    # Secrets must not appear in scrubbed
    if "mongodb://user:pass" in scrubbed or "password=secret" in scrubbed:
        print("STOP:SCRUB_LEAK", flush=True)
        return 1

    if not complete:
        # Persist structured incomplete result (no secrets) then STOP — not a successful acquire
        (out_dir / "agg_result.json").write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
        (out_dir / "op_meta.txt").write_text(
            "rc=0\nmarker=ok\ncomplete=no\nbackend=mock\nacquisitionComplete=false\n",
            encoding="utf-8",
        )
        print("STOP:INCOMPLETE_ACQUISITION", flush=True)
        return 1

    (out_dir / "agg_result.json").write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    (out_dir / "op_meta.txt").write_text(
        "rc=0\nmarker=ok\ncomplete=yes\nbackend=mock\nacquisitionComplete=true\nmongosh_invoked=no\nrailway_invoked=no\nnetwork=no\n",
        encoding="utf-8",
    )
    print("LOCAL_PASS", flush=True)
    return 0


def verify_command_sample(kind: str) -> int:
    """CLI for suite: verify policy on synthetic command samples."""
    samples = {
        "ro_collstats": 'runCmd(d, { collStats: name })',
        "ro_hello": "runCmd(admin, { hello: 1 })",
        "write_insert": "db.users.insertOne({x:1})",
        "read_find": "db.users.find({})",
        "admin_drop": "db.dropDatabase()",
    }
    text = samples.get(kind, "")
    if not text:
        print(json.dumps({"ok": False, "error": "unknown_sample"}))
        return 10
    errs = []
    for pat, name in FORBIDDEN_CMD_PATTERNS:
        if re.search(pat, text):
            errs.append(name)
    # RO samples should have zero forbid hits
    if kind.startswith("ro_"):
        ok = len(errs) == 0
    else:
        ok = len(errs) > 0  # expect rejection
    print(json.dumps({"ok": ok, "kind": kind, "errors": errs}))
    return 0 if ok else 10


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("usage", file=sys.stderr)
        return 2
    cmd = argv[1]
    if cmd == "check-agg":
        path = Path(argv[2])
        errs = check_agg_ro_policy(path)
        print(json.dumps({"ok": len(errs) == 0, "errors": errs}))
        return 0 if not errs else 10
    if cmd == "check-helpers":
        scrub, probe, agg = map(Path, argv[2:5])
        errs = check_helpers(scrub, probe, agg)
        print(json.dumps({"ok": len(errs) == 0, "errors": errs}))
        return 0 if not errs else 10
    if cmd == "mock-pipeline":
        out = Path(argv[2])
        scrub = Path(argv[3])
        simulate = argv[4] if len(argv) > 4 else "ok"
        return run_mock_pipeline(out, scrub, simulate=simulate)
    if cmd == "verify-sample":
        return verify_command_sample(argv[2])
    if cmd == "expected-auth":
        print(PRODUCTION_ACQUIRE_AUTH_EXPECTED)
        return 0
    print("unknown", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
