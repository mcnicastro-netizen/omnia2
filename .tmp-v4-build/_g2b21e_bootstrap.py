#!/usr/bin/env python3
from pathlib import Path
import runpy

root = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
inst = root / "_install_g2b21e_launcher.py"
# Normalize installer source only (not the approved diag script).
inst.write_bytes(inst.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n"))
runpy.run_path(str(inst), run_name="__main__")
