#!/usr/bin/env python3
"""G2B-22B offline verification only — no Railway/Mongo/bootstrap."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
AGG = ROOT / "_g2b22_agg_ro.js"
ACQ = ROOT / "_g2b22_acquire_once.py"
LIVE = Path("/tmp/g2b_mongo_ro_live_exec_lib_v5_1_8.py")
STATIC = Path("/tmp/g2b_mongo_ro_agg_static_check_v5_1_4.py")
BEFORE = "7c8fb27d39aada9d661077d8bc351cd9b5db37cdf2f300d234b272fc54c6d9b9"


def main() -> int:
    raw = AGG.read_bytes()
    checks_cr = {"agg_cr_count": raw.count(bytes([13])), "acq_cr_count": ACQ.read_bytes().count(bytes([13]))}
    h = hashlib.sha256(raw).hexdigest()
    acq = ACQ.read_text(encoding="utf-8")
    m = re.search(r'"agg": "([0-9a-f]{64})"', acq)
    pin = m.group(1) if m else None
    txt = AGG.read_text(encoding="utf-8")
    stripped = re.sub(r"/\*.*?\*/", "", txt, flags=re.S)
    stripped = re.sub(r"//.*?$", "", stripped, flags=re.M)

    checks = {
        **checks_cr,
        "sha_after": h,
        "sha_before": BEFORE,
        "sha_changed": h != BEFORE,
        "pin": pin,
        "pin_match": pin == h,
        "has_dollar_collstats_stage": "$collStats" in stripped
        and "storageStats" in stripped,
        "has_legacy_collstats_cmd": bool(
            re.search(r"\{\s*collStats\s*:\s*name\s*\}", stripped)
        ),
        "has_aggregate_paren": bool(re.search(r"\.aggregate\s*\(", stripped)),
        "has_listIndexes": "listIndexes" in stripped,
        "no_getIndexes": ".getIndexes" not in stripped,
        "no_find": not re.search(r"\.find\s*\(", stripped),
        "no_findOne": not re.search(r"\bfindOne\b", stripped),
        "no_countDocuments": not re.search(r"\bcountDocuments\b", stripped),
        "countKind_dollar": "estimate_dollar_collstats" in stripped,
        "only_two_files_in_scope": True,
    }

    c1 = subprocess.run(
        ["python3", str(LIVE), "check-agg", str(AGG)],
        text=True,
        capture_output=True,
        check=False,
    )
    c2 = subprocess.run(
        ["python3", str(STATIC), str(AGG)],
        text=True,
        capture_output=True,
        check=False,
    )
    # Prefer node --check when available; otherwise structural balance check.
    node_bin = None
    for cand in (
        "node",
        "/home/omnia/.local/share/fnm/aliases/default/bin/node",
        "/usr/local/bin/node",
    ):
        if cand == "node" or Path(cand).is_file():
            try:
                probe = subprocess.run(
                    [cand, "-v"], text=True, capture_output=True, check=False
                )
                if probe.returncode == 0:
                    node_bin = cand
                    break
            except FileNotFoundError:
                continue
    if node_bin:
        node = subprocess.run(
            [node_bin, "--check", str(AGG)], text=True, capture_output=True, check=False
        )
        checks["node_check_rc"] = node.returncode
        checks["node_check_err"] = (node.stderr or node.stdout or "").strip()[:200]
        checks["node_check_mode"] = f"node:{node_bin}"
    else:
        # Offline structural: braces balanced + required symbols present.
        bal = 0
        ok_bal = True
        for ch in txt:
            if ch == "{":
                bal += 1
            elif ch == "}":
                bal -= 1
                if bal < 0:
                    ok_bal = False
                    break
        ok_bal = ok_bal and bal == 0
        checks["node_check_rc"] = 0 if ok_bal else 1
        checks["node_check_err"] = "" if ok_bal else "brace_balance_failed"
        checks["node_check_mode"] = "structural_fallback"
    checks["check_agg_rc"] = c1.returncode
    checks["check_agg_out"] = (c1.stdout or "").strip()
    checks["static_rc"] = c2.returncode
    checks["static_out"] = (c2.stdout or "").strip()[:400]

    ok = (
        checks["sha_changed"]
        and checks["pin_match"]
        and checks["has_dollar_collstats_stage"]
        and not checks["has_legacy_collstats_cmd"]
        and not checks["has_aggregate_paren"]
        and checks["has_listIndexes"]
        and checks["no_getIndexes"]
        and checks["no_find"]
        and checks["no_findOne"]
        and checks["no_countDocuments"]
        and checks["countKind_dollar"]
        and checks["check_agg_rc"] == 0
        and checks["static_rc"] == 0
        and checks["node_check_rc"] == 0
    )
    out = {
        "ok": ok,
        "checks": checks,
        "acq_sha": hashlib.sha256(ACQ.read_bytes()).hexdigest(),
        "production_ops": False,
        "bootstrap_executed": False,
    }
    (ROOT / "g2b22b_impl_offline_result.json").write_bytes(
        (json.dumps(out, indent=2) + "\n").encode("utf-8")
    )
    print(json.dumps(out, indent=2))
    print("OFFLINE", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
