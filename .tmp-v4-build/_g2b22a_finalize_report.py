#!/usr/bin/env python3
from pathlib import Path
import hashlib
import re

p = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/REPORT-G2B-22A-BOOTSTRAP-STATIC-REVIEW.md")
text = p.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
pat = re.compile(
    r"(SHA-256 del contenuto report \*\*esclusa\*\* la riga hash di .{1,3}13 \(LF\): `)([^`]*)(`)"
)
if not pat.search(text):
    raise SystemExit("hash line missing")
body = pat.sub(r"\1\3", text, count=1)
h = hashlib.sha256(body.encode("utf-8")).hexdigest()
final = pat.sub(r"\g<1>" + h + r"\g<3>", text, count=1).replace(
    "REPORT_BODY_SHA_PLACEHOLDER", h
)
p.write_bytes(final.encode("utf-8"))
print("REPORT_BODY_SHA", h)
