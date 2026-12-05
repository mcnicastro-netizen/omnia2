#!/usr/bin/env python3
"""G2B-22A static remediation — NO remote, NO bootstrap execution."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
V514 = ROOT / "g2b_mongo_ro_agg_v5_1_4.js"
NEW_AGG = ROOT / "_g2b22_agg_ro.js"
LIVE = Path("/tmp/g2b_mongo_ro_live_exec_lib_v5_1_8.py")
STATIC = Path("/tmp/g2b_mongo_ro_agg_static_check_v5_1_4.py")


def lf_write(path: Path, text: str) -> str:
    data = text.replace("\r\n", "\n").replace("\r", "\n")
    if not data.endswith("\n"):
        data += "\n"
    path.write_bytes(data.encode("utf-8"))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_agg() -> str:
    src = V514.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
    # Header note for G2B-22A
    header = (
        "// G2B-22A derivative of V5.1.4 — listIndexes ONLY (no getIndexes fallback).\n"
        "// Does not modify g2b_mongo_ro_agg_v5_1_4.js. collStats via runCommand (package SoT).\n"
    )
    # Replace safeIndexes to fail closed without getIndexes
    new_safe = '''function safeIndexes(d, name) {
  if (budgetExceeded()) stopBudget();
  try {
    const li = runCmd(d, { listIndexes: name });
    if (li && li.ok === 1 && li.cursor && li.cursor.firstBatch) {
      return li.cursor.firstBatch.map(function (ix) {
        return { name: ix.name, key: ix.key, unique: !!ix.unique, sparse: !!ix.sparse };
      });
    }
  } catch (e1) {}
  return { error: "listindexes_failed" };
}
'''
    src2, n = re.subn(
        r"function safeIndexes\(d, name\) \{.*?\n\}",
        new_safe.rstrip(),
        src,
        count=1,
        flags=re.S,
    )
    if n != 1:
        raise SystemExit(f"safeIndexes_replace_failed n={n}")
    if "getIndexes" in src2:
        raise SystemExit("getIndexes_still_present")
    if "findOne" in re.sub(r"/\*.*?\*/", "", src2, flags=re.S):
        # allow only in comments already stripped partially
        pass
    body = header + src2
    # Ensure DB lock unchanged
    if 'const DB_NAME = "omnia";' not in body:
        raise SystemExit("db_lock_missing")
    return body


BOOTSTRAP = r'''#!/usr/bin/env python3
"""G2B-22 bootstrap — requires explicit G2B22_EXECUTE=1 after G2B-22A acceptance.

Static review guard: G2B22A_STATIC_ACCEPTANCE=1 → exit 90 (no acquire).
Does not modify G2B-21 / V5.1.8 artifacts.
"""
from pathlib import Path
import os
import subprocess
import sys

root = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")

# --- G2B-22A static guard (must be first) ---
if os.environ.get("G2B22A_STATIC_ACCEPTANCE", "").strip() == "1":
    print("STOP:G2B22A_STATIC_ACCEPTANCE_NO_EXEC")
    raise SystemExit(90)

# Live execute must be separately armed after Founder GO post-22A
if os.environ.get("G2B22_EXECUTE", "").strip() != "1":
    print("STOP:G2B22_EXECUTE_REQUIRED")
    raise SystemExit(91)

for n in ("_g2b22_run_once.sh", "_g2b22_acquire_once.py", "_g2b22_bootstrap_run.py", "_g2b22_agg_ro.js"):
    p = root / n
    if not p.exists():
        continue
    b = p.read_bytes()
    f = b.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    if f != b:
        p.write_bytes(f)
    if n.endswith(".sh"):
        p.chmod(0o755)

env = os.environ.copy()
env["G2B22_ALLOW_ACQUIRE"] = "1"
env["G2B22_EXECUTE"] = "1"
env["G2B22_LIVE_AUTH"] = (
    "OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-22 — ACQUISIZIONE CONTROLLATA DI SOLE "
    "AGGREGAZIONI READ-ONLY SU MONGODB RAILWAY PRODUCTION — DATABASE omnia — "
    "SOLO CONTEGGI, INDICI E METADATI — NESSUNA LETTURA DOCUMENTI, NESSUNA "
    "SCRITTURA, NESSUN DUMP/RESTORE, NESSUNA MODIFICA O DEPLOY"
)
env["G2B22_OUT"] = "/tmp/g2b22-acquire"
Path("/tmp/g2b22-acquire").mkdir(parents=True, exist_ok=True)
os.chmod("/tmp/g2b22-acquire", 0o700)

rc = subprocess.call([sys.executable, str(root / "_g2b22_acquire_once.py")], env=env)
raise SystemExit(rc)
'''


def patch_acquire(agg_sha: str) -> None:
    p = ROOT / "_g2b22_acquire_once.py"
    text = p.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace(
        'AGG = Path("/tmp/g2b_mongo_ro_agg_v5_1_4.js")',
        'AGG = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_g2b22_agg_ro.js")',
    )
    # Update expected agg hash key usage
    text = re.sub(
        r'"agg": "[0-9a-f]{64}"',
        f'"agg": "{agg_sha}"',
        text,
        count=1,
    )
    # require_auth: also require G2B22_EXECUTE
    old_auth = '''def require_auth() -> None:
    if os.environ.get("G2B22_ALLOW_ACQUIRE", "").strip() != "1":
        raise SystemExit("STOP:G2B22_ARM_REQUIRED")
    auth = os.environ.get("G2B22_LIVE_AUTH", "").strip()
    if auth != G2B22_AUTH_EXPECTED:
        raise SystemExit("STOP:G2B22_AUTH_MISMATCH")
'''
    new_auth = '''def require_auth() -> None:
    if os.environ.get("G2B22A_STATIC_ACCEPTANCE", "").strip() == "1":
        raise SystemExit("STOP:G2B22A_STATIC_ACCEPTANCE_NO_EXEC")
    if os.environ.get("G2B22_EXECUTE", "").strip() != "1":
        raise SystemExit("STOP:G2B22_EXECUTE_REQUIRED")
    if os.environ.get("G2B22_ALLOW_ACQUIRE", "").strip() != "1":
        raise SystemExit("STOP:G2B22_ARM_REQUIRED")
    auth = os.environ.get("G2B22_LIVE_AUTH", "").strip()
    if auth != G2B22_AUTH_EXPECTED:
        raise SystemExit("STOP:G2B22_AUTH_MISMATCH")
'''
    if old_auth not in text:
        raise SystemExit("require_auth_block_missing")
    text = text.replace(old_auth, new_auth, 1)

    # Replace dual mongosh with single session (identity + load)
    old_block = '''        # DB identity probe — metadata only (db name + listCollectionNames count), no docs
        probe = (
            f'const d=db.getSiblingDB("{DB_NAME}");'
            f'print(JSON.stringify({{db:d.getName(),ok:d.getName()==="{DB_NAME}"}}));'
        )
        env = os.environ.copy()
        # Pass URI only via argv to mongosh; do not export MONGO_URL into env logs
        probe_p = subprocess.run(
            ["mongosh", uri, "--quiet", "--eval", probe],
            text=True,
            capture_output=True,
            timeout=60,
            check=False,
        )
        commands.append(
            {
                "name": "mongosh_db_identity_probe_ONCE",
                "argv": ["mongosh", "[REDACTED_URI]", "--quiet", "--eval", "dbNameProbe"],
                "rc": probe_p.returncode,
                "stdout_scrubbed": scrub_text(probe_p.stdout or "")[:1000],
                "stderr_scrubbed": scrub_text(probe_p.stderr or "")[:1000],
            }
        )
        probe_json = parse_json_loose(probe_p.stdout or "")
        if (
            probe_p.returncode != 0
            or not isinstance(probe_json, dict)
            or probe_json.get("db") != DB_NAME
            or not probe_json.get("ok")
        ):
            cleanup = kill_owned_tree(proc)
            tunnel_meta["cleanup"] = cleanup
            persist(
                {
                    "overall": "STOP PRECONDITION",
                    "fase": "G2B-22",
                    "reason": "DB_IDENTITY",
                    "integrity": integ,
                    "identity": identity,
                    "tunnel": tunnel_meta,
                    "commands": commands,
                    "db_probe": probe_json,
                    "mongosh": True,
                    "query_documents": False,
                    "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                }
            )
            print("STOP:DB_IDENTITY")
            return 21

        # Single acquisition session: load pinned agg only
        load_eval = f'load("{AGG.as_posix()}");'
        acq = subprocess.run(
            ["mongosh", uri, "--quiet", "--eval", load_eval],
            text=True,
            capture_output=True,
            timeout=90,
            check=False,
        )
        commands.append(
            {
                "name": "mongosh_load_agg_v5_1_4_ONCE",
                "argv": ["mongosh", "[REDACTED_URI]", "--quiet", "--eval", f'load("{AGG.name}")'],
                "rc": acq.returncode,
                "stdout_scrubbed": scrub_text(acq.stdout or "")[:2000],
                "stderr_scrubbed": scrub_text(acq.stderr or "")[:2000],
                "note": "single session; allowlisted agg only",
            }
        )
'''
    new_block = '''        # Single mongosh session: DB identity gate then load G2B-22A agg (listIndexes-only).
        session_eval = (
            f'const __d=db.getSiblingDB("{DB_NAME}");'
            f'if (__d.getName()!=="{DB_NAME}") {{'
            f'print(JSON.stringify({{ok:false,error:"DB_IDENTITY",db:__d.getName()}})); quit(1);}}'
            f'load("{AGG.as_posix()}");'
        )
        acq = subprocess.run(
            ["mongosh", uri, "--quiet", "--eval", session_eval],
            text=True,
            capture_output=True,
            timeout=90,
            check=False,
        )
        commands.append(
            {
                "name": "mongosh_identity_and_load_agg_ONCE",
                "argv": [
                    "mongosh",
                    "[REDACTED_URI]",
                    "--quiet",
                    "--eval",
                    "identityGate+load(_g2b22_agg_ro.js)",
                ],
                "rc": acq.returncode,
                "stdout_scrubbed": scrub_text(acq.stdout or "")[:2000],
                "stderr_scrubbed": scrub_text(acq.stderr or "")[:2000],
                "note": "single mongosh process; identity then allowlisted agg",
            }
        )
'''
    if old_block not in text:
        raise SystemExit("mongosh_block_missing")
    text = text.replace(old_block, new_block, 1)

    # Update ALLOWLIST note for listIndexes-only / collStats command
    text = text.replace(
        '{"op": "collStats", "form": "runCommand({collStats:name})", "purpose": "count/size estimate"},',
        '{"op": "collStats", "form": "runCommand({collStats:name})", "purpose": "count/size estimate (cmd; package SoT, not $collStats stage)"},',
    )

    # Forbid getIndexes in static_ro_gates patterns
    if ' (r"\\binsertOne\\b", "insertOne"),' in text and "getIndexes" not in text[text.find("for pat, name in"):text.find("return {")]:
        text = text.replace(
            ' (r"\\binsertOne\\b", "insertOne"),\n',
            ' (r"\\binsertOne\\b", "insertOne"),\n'
            '        (r"\\.getIndexes\\s*\\(", "getIndexes"),\n',
            1,
        )

    lf_write(p, text)


def patch_run_once() -> None:
    text = r'''#!/usr/bin/env bash
# G2B-22 single acquire launcher — post G2B-22A gates.
# Requires: G2B22_EXECUTE=1 (Founder GO). Static: G2B22A_STATIC_ACCEPTANCE=1 → refuse.
set -euo pipefail
STAGING="/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build"
SCRIPT="${STAGING}/_g2b22_acquire_once.py"
OUT="/tmp/g2b22-acquire"

if [[ "${G2B22A_STATIC_ACCEPTANCE:-}" == "1" ]]; then
  echo "STOP:G2B22A_STATIC_ACCEPTANCE_NO_EXEC"
  exit 90
fi
if [[ "${G2B22_EXECUTE:-}" != "1" ]]; then
  echo "STOP:G2B22_EXECUTE_REQUIRED"
  exit 91
fi

mkdir -p "$OUT"
chmod 700 "$OUT"

export G2B22_OUT="$OUT"
export G2B22_EXECUTE="1"
export G2B22_ALLOW_ACQUIRE="1"
export G2B22_LIVE_AUTH='OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-22 — ACQUISIZIONE CONTROLLATA DI SOLE AGGREGAZIONI READ-ONLY SU MONGODB RAILWAY PRODUCTION — DATABASE omnia — SOLO CONTEGGI, INDICI E METADATI — NESSUNA LETTURA DOCUMENTI, NESSUNA SCRITTURA, NESSUN DUMP/RESTORE, NESSUNA MODIFICA O DEPLOY'

python3 - <<'PY'
from pathlib import Path
for name in ("_g2b22_run_once.sh", "_g2b22_acquire_once.py", "_g2b22_agg_ro.js"):
    p = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build") / name
    if not p.exists():
        continue
    b = p.read_bytes()
    f = b.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    if f != b:
        p.write_bytes(f)
PY

echo "G2B22_START $(date -u +%Y-%m-%dT%H:%M:%SZ)"
set +e
python3 "$SCRIPT"
rc=$?
set -e
echo "G2B22_END $(date -u +%Y-%m-%dT%H:%M:%SZ) rc=$rc"
if [[ -f "$OUT/g2b22_result.json" ]]; then
  cp -f "$OUT/g2b22_result.json" "${STAGING}/g2b22_result.json"
  chmod 600 "${STAGING}/g2b22_result.json"
fi
exit "$rc"
'''
    lf_write(ROOT / "_g2b22_run_once.sh", text)
    (ROOT / "_g2b22_run_once.sh").chmod(0o755)


def offline_checks(agg_sha: str) -> dict:
    # Local only: check-agg + static + getIndexes absence + guards present
    c1 = subprocess.run(
        ["python3", str(LIVE), "check-agg", str(NEW_AGG)],
        text=True,
        capture_output=True,
        check=False,
    )
    c2 = subprocess.run(
        ["python3", str(STATIC), str(NEW_AGG)],
        text=True,
        capture_output=True,
        check=False,
    )
    boot = (ROOT / "_g2b22_bootstrap_run.py").read_text(encoding="utf-8")
    acq = (ROOT / "_g2b22_acquire_once.py").read_text(encoding="utf-8")
    agg = NEW_AGG.read_text(encoding="utf-8")
    # Guard path offline: run bootstrap with STATIC only
    g = subprocess.run(
        ["python3", str(ROOT / "_g2b22_bootstrap_run.py")],
        text=True,
        capture_output=True,
        check=False,
        env={
            "PATH": "/usr/bin:/bin",
            "HOME": "/tmp",
            "G2B22A_STATIC_ACCEPTANCE": "1",
        },
    )
    g2 = subprocess.run(
        ["python3", str(ROOT / "_g2b22_bootstrap_run.py")],
        text=True,
        capture_output=True,
        check=False,
        env={"PATH": "/usr/bin:/bin", "HOME": "/tmp"},
    )
    return {
        "agg_sha": agg_sha,
        "check_agg_rc": c1.returncode,
        "check_agg_out": (c1.stdout or "")[:300],
        "static_rc": c2.returncode,
        "static_out": (c2.stdout or "")[:300],
        "no_getIndexes": "getIndexes" not in agg,
        "has_listIndexes": "listIndexes" in agg,
        "has_collStats_cmd": "collStats: name" in agg or "collStats:name" in agg.replace(" ", ""),
        "no_find": ".find(" not in re.sub(r"/\*.*?\*/", "", agg, flags=re.S),
        "bootstrap_static_guard_rc": g.returncode,
        "bootstrap_static_guard_out": (g.stdout or "") + (g.stderr or ""),
        "bootstrap_no_execute_rc": g2.returncode,
        "bootstrap_no_execute_out": (g2.stdout or "") + (g2.stderr or ""),
        "acquire_requires_execute": "STOP:G2B22_EXECUTE_REQUIRED" in acq,
        "single_mongosh_name": "mongosh_identity_and_load_agg_ONCE" in acq,
        "v514_untouched": hashlib.sha256(V514.read_bytes()).hexdigest()
        == "02e0680279ec12ae4cddd3abe66786811e05861c490dddc068f73874a5dccb8f",
    }


def main() -> int:
    # Normalize remediate script itself
    me = Path(__file__)
    me.write_bytes(me.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n"))

    agg_body = build_agg()
    agg_sha = lf_write(NEW_AGG, agg_body)
    lf_write(ROOT / "_g2b22_bootstrap_run.py", BOOTSTRAP)
    patch_acquire(agg_sha)
    patch_run_once()
    # rewrite bootstrap properly (lf_write already done)
    checks = offline_checks(agg_sha)
    meta = {
        "agg_sha256": agg_sha,
        "bootstrap_sha256": hashlib.sha256((ROOT / "_g2b22_bootstrap_run.py").read_bytes()).hexdigest(),
        "acquire_sha256": hashlib.sha256((ROOT / "_g2b22_acquire_once.py").read_bytes()).hexdigest(),
        "run_once_sha256": hashlib.sha256((ROOT / "_g2b22_run_once.sh").read_bytes()).hexdigest(),
        "offline": checks,
        "remote_executed": False,
        "g2b22_auth_consumed": False,
    }
    (ROOT / "g2b22a_static_result.json").write_bytes(
        (json.dumps(meta, indent=2) + "\n").encode("utf-8")
    )
    print(json.dumps(meta, indent=2))
    ok = (
        checks["no_getIndexes"]
        and checks["has_listIndexes"]
        and checks["bootstrap_static_guard_rc"] == 90
        and checks["bootstrap_no_execute_rc"] == 91
        and checks["acquire_requires_execute"]
        and checks["single_mongosh_name"]
        and checks["v514_untouched"]
        and checks["check_agg_rc"] == 0
        and checks["static_rc"] == 0
    )
    print("OFFLINE", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
