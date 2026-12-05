#!/usr/bin/env python3
import hashlib
import re
from pathlib import Path

p = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/REPORT-G2B-19-RAILWAY-CONNECTION-AND-AGGREGATED-ACQUISITION.md")
text = p.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
body = re.sub(
    r"SHA-256 del contenuto report \*\*esclusa\*\* la riga hash di §11 \(LF\): `[^`]*`",
    "SHA-256 del contenuto report **esclusa** la riga hash di §11 (LF): ``",
    text,
    count=1,
)
h = hashlib.sha256(body.encode("utf-8")).hexdigest()
final = re.sub(
    r"SHA-256 del contenuto report \*\*esclusa\*\* la riga hash di §11 \(LF\): `[^`]*`",
    f"SHA-256 del contenuto report **esclusa** la riga hash di §11 (LF): `{h}`",
    text,
    count=1,
)
final = final.replace("REPORT_BODY_SHA_PLACEHOLDER", h)
p.write_text(final, encoding="utf-8", newline="\n")
print("REPORT_BODY_SHA", h)
