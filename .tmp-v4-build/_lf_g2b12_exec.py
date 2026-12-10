#!/usr/bin/env python3
from pathlib import Path
p = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_g2b12_exec_probe_once.sh")
d = p.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
p.write_bytes(d)
print("cr", d.count(13), "bytes", len(d))
