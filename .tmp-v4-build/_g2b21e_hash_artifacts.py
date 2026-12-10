#!/usr/bin/env python3
from pathlib import Path
import hashlib

root = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
diag = root / "_g2b21_remote_tunnel_diag.py"
for name in [
    "_g2b21e_launcher_lf.sh",
    "_g2b21e_static_accept.py",
    "g2b_mongo_ro_validate_g2b21e.py",
    "_install_g2b21e_launcher.py",
    "_g2b21e_bootstrap.py",
    "_g2b21e_hash_artifacts.py",
]:
    p = root / name
    if not p.exists():
        continue
    b = p.read_bytes()
    f = b.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    if f != b:
        p.write_bytes(f)
        print("rewrote", name)
    else:
        print("lf_ok", name)

for name in [
    "_g2b21e_launcher_lf.sh",
    "_g2b21e_static_accept.py",
    "g2b_mongo_ro_validate_g2b21e.py",
    "_g2b21_remote_tunnel_diag.py",
    "g2b21e_suite_results.tsv",
    "g2b21e_static_result.json",
]:
    p = root / name
    print(hashlib.sha256(p.read_bytes()).hexdigest(), name)

assert (
    hashlib.sha256(diag.read_bytes()).hexdigest()
    == "447e50ac6e28b27a726ac408dfc7491952d444b2a83223ecd0ca4f14115b9fb8"
)
print("DIAG_PIN_OK")
