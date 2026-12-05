#!/usr/bin/env python3
import hashlib
import re
from pathlib import Path

p = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/REPORT-G2B-21E-LAUNCHER-LF-STATIC-ACCEPTANCE.md")
text = p.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
pat = r"SHA-256 del contenuto report \*\*esclusa\*\* la riga hash di §9 \(LF\): `[^`]*`"
body = re.sub(pat, "SHA-256 del contenuto report **esclusa** la riga hash di §9 (LF): ``", text, count=1)
h = hashlib.sha256(body.encode("utf-8")).hexdigest()
final = re.sub(
    pat,
    f"SHA-256 del contenuto report **esclusa** la riga hash di §9 (LF): `{h}`",
    text,
    count=1,
)
final = final.replace("REPORT_BODY_SHA_PLACEHOLDER", h)
p.write_bytes(final.encode("utf-8"))
print("REPORT_BODY_SHA", h)
