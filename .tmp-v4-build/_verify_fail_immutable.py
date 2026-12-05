#!/usr/bin/env python3
import hashlib
from pathlib import Path

fail = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/REPORT-G2B-V5-1-2-SINGLE-PROBE-EXECUTION.md")
rep = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/REPORT-G2B-V5-1-2-SCRUBBER-ROOT-CAUSE-AND-SYNTHETIC-REPRODUCTION.md")
print("FAIL", hashlib.sha256(fail.read_bytes()).hexdigest(), fail.stat().st_size)
print("REPORT", hashlib.sha256(rep.read_bytes()).hexdigest(), rep.stat().st_size)
