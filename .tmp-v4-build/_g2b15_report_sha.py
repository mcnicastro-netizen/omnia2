#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import re
from pathlib import Path

p = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/REPORT-G2B-15-OPERATIONAL-PATH-IMPLEMENTATION-AND-TESTS.md")
text = p.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
# Ensure staging binaries LF match /tmp — re-read installed hashes into report if needed
body = re.sub(
    r"SHA-256 del contenuto report \*\*esclusa\*\* la riga hash di §15 \(LF\): `[^`]*`",
    "SHA-256 del contenuto report **esclusa** la riga hash di §15 (LF): ``",
    text,
    count=1,
)
h = hashlib.sha256(body.encode("utf-8")).hexdigest()
final = re.sub(
    r"SHA-256 del contenuto report \*\*esclusa\*\* la riga hash di §15 \(LF\): `[^`]*`",
    f"SHA-256 del contenuto report **esclusa** la riga hash di §15 (LF): `{h}`",
    text,
    count=1,
)
# Also replace placeholder if still present
final = final.replace("REPORT_BODY_SHA_PLACEHOLDER", h)
p.write_text(final, encoding="utf-8", newline="\n")
print(h)
