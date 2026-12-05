#!/usr/bin/env python3
from pathlib import Path
p = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_g2b08_exec_probe_once.sh")
d = p.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
p.write_bytes(d)
print("bytes", len(d), "cr", d.count(13))
print(d.decode())
