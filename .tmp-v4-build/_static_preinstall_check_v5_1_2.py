#!/usr/bin/env python3
"""Read-only pre-install static checks. No install, no probe, no runner exec."""
from pathlib import Path
import hashlib
import os
import subprocess

BASE = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
EXP = {
    "g2b_mongo_ro_meta_io_v5_1_2.py": "a3553aa561f6ffff1171f0df1cac287d82804340e2b331543a3c0df46faa65a7",
    "g2b_mongo_ro_load_telemetry_v5_1_2.py": "6f652c9241caf5a0ef635947406725e7c7193aa21a6b2c39fe0e9d709317fdad",
    "probe_debug_v5_1_2.sh": "8eeaf556a8c3cd3779c5da9ff41291b0797f6e253fc54b5d4d10f8067d4d504e",
    "test_probe_load_telemetry_v5_1_2.py": "8f953392d207eeb46da287128fa8928b69c7de7eec98f8ced44260276eb35206",
}
EXPECTED = {
    "_run_install_v5_1_2.LF.sh": "f0bf5616ffb0b0817bdf7b0b57ccbe5f0318c52bdb38ee0213a0538811bd174f",
    "_run_install_v5_1_2.sh": "de4a68b8da9616e3a338849617d2b8c00309ea5fed79447918f23ece603dc7d1",
    "_run_install_v5_1_2.sh.ORIGINAL-CRLF-PRESERVED": "de4a68b8da9616e3a338849617d2b8c00309ea5fed79447918f23ece603dc7d1",
    "_install_v5_1_2_exclusive.py": "40e19b171b353b1050665f6e6de01b69e80013b443fc9308ed0157403a27e6e7",
}

print("=== HELPERS ===")
for name, exp in EXPECTED.items():
    p = BASE / name
    d = p.read_bytes()
    h = hashlib.sha256(d).hexdigest()
    print(f"{name} exists={p.exists()} symlink={p.is_symlink()} cr={d.count(13)} match={h==exp} sha={h}")

lf = BASE / "_run_install_v5_1_2.LF.sh"
bn = subprocess.run(["bash", "-n", str(lf)], capture_output=True, text=True)
print(f"BASH_N_LF_RC={bn.returncode} stderr={bn.stderr!r}")

inst = (BASE / "_install_v5_1_2_exclusive.py").read_bytes()
print(f"INSTALLER_CR={inst.count(13)} INSTALLER_BYTES={len(inst)}")
# Would runner strip change hash?
stripped = inst.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
print(f"INSTALLER_AFTER_STRIP_SAME={stripped == inst}")
print(f"INSTALLER_STRIP_SHA={hashlib.sha256(stripped).hexdigest()}")

print("=== ARTIFACTS ===")
for name, exp in EXP.items():
    p = BASE / name
    d = p.read_bytes()
    h = hashlib.sha256(d).hexdigest()
    print(f"{name} symlink={p.is_symlink()} cr={d.count(13)} match={h==exp} sha={h}")

print("=== TMP ===")
for p in (
    "/tmp/g2b_mongo_ro_meta_io_v5_1_2.py",
    "/tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py",
    "/tmp/probe_debug_v5_1_2.sh",
    "/tmp/g2b-mongo-v5-1-2",
):
    print(p, os.path.lexists(p))
