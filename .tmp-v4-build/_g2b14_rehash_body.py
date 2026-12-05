#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import re
from pathlib import Path

p = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/REPORT-G2B-14-PRODUCTION-READ-ONLY-AGGREGATED-ACQUISITION.md")
text = p.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
# Remove the hash value line under section 13 for stable body hash
text2 = re.sub(
    r"(## 13\. SHA-256 di questo report\n\n)SHA-256 del contenuto report[^\n]*\n",
    r"\1SHA-256 del contenuto report **esclusa** la riga hash di §13 (LF): `REPLACE`\n",
    text,
    count=1,
)
body = text2.replace("`REPLACE`", "")
# Actually hash content with empty backticks value
body = re.sub(
    r"SHA-256 del contenuto report \*\*esclusa\*\* la riga hash di §13 \(LF\): `[^`]*`",
    "SHA-256 del contenuto report **esclusa** la riga hash di §13 (LF): ``",
    text,
    count=1,
)
h = hashlib.sha256(body.encode("utf-8")).hexdigest()
final = re.sub(
    r"SHA-256 del contenuto report \*\*esclusa\*\* la riga hash di §13 \(LF\): `[^`]*`",
    f"SHA-256 del contenuto report **esclusa** la riga hash di §13 (LF): `{h}`",
    text,
    count=1,
)
p.write_text(final, encoding="utf-8", newline="\n")
print(h)
print(hashlib.sha256(p.read_bytes()).hexdigest())
