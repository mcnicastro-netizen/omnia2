#!/usr/bin/env python3
from pathlib import Path
import runpy

p = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_run_single_probe_v5_1_3.py")
d = p.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
p.write_bytes(d)
runpy.run_path(str(p), run_name="__main__")
