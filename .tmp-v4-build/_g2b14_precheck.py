#!/usr/bin/env python3
"""G2B-14 precheck only — no acquisition."""
from __future__ import annotations

import hashlib
from pathlib import Path

EXPECT = {
    "/tmp/g2b_mongo_ro_run_v5_1_4.sh": "a512078682267ee463272425398280fe7dc6a00f6c549b2e1b576e019cfdc8fd",
    "/tmp/g2b_mongo_ro_agg_v5_1_4.js": "02e0680279ec12ae4cddd3abe66786811e05861c490dddc068f73874a5dccb8f",
    "/tmp/g2b_mongo_ro_scrub_v5_1_4.py": "ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced",
    "/tmp/g2b_mongo_ro_meta_io_v5_1_4.py": "dbb56219e21b41065539f90f2a7147c820a462122c9a4d08f12a04fed4d8b64f",
    "/tmp/g2b_mongo_ro_load_telemetry_v5_1_4.py": "4ecc9d7d6dd3f0586dc48b61fa3e6f16b9882939ba3d82457bb14cee2af9485f",
    "/tmp/g2b_mongo_ro_stdin_probe_v5_1_4.js": "2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d",
    "/tmp/g2b_mongo_ro_identity_assert_v4.py": "f4150ab48d933bb1463e37c7386d979fb7d34a977bd5ad96a1f2a1cc3ad5ab0b",
    "/tmp/g2b_mongo_ro_agg_static_check_v5_1_4.py": "45d1585eb6f1e7fab0a9b1b747374067abc4affa245294a2434c476288b0b55a",
}

runner = Path("/tmp/g2b_mongo_ro_run_v5_1_4.sh").read_text(encoding="utf-8")
print("=== ARTIFACTS ===")
all_ok = True
for p, e in EXPECT.items():
    path = Path(p)
    sym = path.is_symlink()
    reg = path.is_file() and not sym
    mode = oct(path.stat().st_mode & 0o777) if path.exists() else None
    h = hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() and not sym else None
    ok = reg and h == e
    all_ok = all_ok and ok
    print(f"{'PASS' if ok else 'FAIL'}\t{p}\tmode={mode}\tsym={sym}\thash_ok={h==e}\t{h}")

print("=== GATE STATIC ===")
has_blocked = 'die "OPERATIONAL_BLOCKED"' in runner or "OPERATIONAL_BLOCKED" in runner
has_railway = "railway connect" in runner.lower() or "railway status" in runner.lower()
has_mongosh_prod = "railway" in runner.lower() and "mongosh" in runner.lower()
# mongosh may appear only in comments for local — check for connect+agg operational body
ops_impl = "run_operational" in runner or "load(\"$AGG_JS\")" in runner or "load(\"$AGG" in runner
print(f"operational_blocked_present={has_blocked}")
print(f"railway_cmds_present={has_railway}")
print(f"operational_connect_impl={ops_impl}")
print(f"default_scrub_v514={'scrub_v5_1_4.py' in runner}")
print(f"default_probe_v514={'stdin_probe_v5_1_4.js' in runner}")
print(f"mentions_v512={'v5_1_2' in runner}")
print(f"mentions_v513={'v5_1_3' in runner}")
print(f"PRECHECK_ARTIFACTS={'PASS' if all_ok else 'FAIL'}")
print(
    "GATE_ARMED="
    + ("NO" if has_blocked and not ops_impl and not has_railway else "UNEXPECTED")
)
