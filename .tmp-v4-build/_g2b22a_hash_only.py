#!/usr/bin/env python3
from pathlib import Path
import hashlib

p = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/REPORT-G2B-22A-BOOTSTRAP-STATIC-REVIEW.md")
t = p.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
body = t.replace("REPORT_BODY_SHA_PLACEHOLDER", "")
h = hashlib.sha256(body.encode("utf-8")).hexdigest()
p.write_bytes(t.replace("REPORT_BODY_SHA_PLACEHOLDER", h).encode("utf-8"))
print(h)
