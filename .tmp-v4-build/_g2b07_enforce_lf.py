#!/usr/bin/env python3
from pathlib import Path

files = [
    "_install_v5_1_3_exclusive.py",
    "test_g2b07_i03_installer_collision.py",
]
base = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
for name in files:
    p = base / name
    data = p.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    p.write_bytes(data)
    print(name, data.count(13), len(data))
