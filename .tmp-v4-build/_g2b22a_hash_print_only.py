#!/usr/bin/env python3
"""G2B-22A report body-SHA — print-only. No file writes. No network. No subprocess."""
from pathlib import Path
import hashlib

REPORT = Path(
    "/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/"
    "REPORT-G2B-22A-BOOTSTRAP-STATIC-REVIEW.md"
)

text = REPORT.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
body = text.replace("REPORT_BODY_SHA_PLACEHOLDER", "")
digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
print(digest)
