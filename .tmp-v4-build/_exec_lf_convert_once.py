#!/usr/bin/env python3
"""Gate: verify convert-script hash, then exec it in-process via runpy. No install/probe."""
from __future__ import annotations

import hashlib
import runpy
import sys
from pathlib import Path

SCRIPT = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_lf_convert_run_install_v5_1_2.py")
EXPECTED = "5542efce09f95b8215d0a708ec25349fa3861d7d8470e13626d718cd76f0a3d3"

data = SCRIPT.read_bytes()
got = hashlib.sha256(data).hexdigest()
print("PRE_SHA", got)
if got != EXPECTED:
    print("STOP:HASH_MISMATCH")
    raise SystemExit(1)
print("HASH_MATCH")
# Execute as __main__
sys.argv = [str(SCRIPT)]
runpy.run_path(str(SCRIPT), run_name="__main__")
