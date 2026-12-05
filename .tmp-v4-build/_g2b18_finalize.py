#!/usr/bin/env python3
import hashlib
import re
import shutil
from pathlib import Path

# Persist scrubbed evidence into staging
src = Path("/tmp/g2b18-railway-identity/g2b18_identity_result.json")
dst = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/g2b18_identity_result.json")
if src.is_file():
    data = src.read_bytes().replace(b"\r\n", b"\n")
    dst.write_bytes(data)
    print("COPIED", dst)

p = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/REPORT-G2B-18-RAILWAY-PRODUCTION-TARGET-IDENTITY-VERIFICATION.md")
text = p.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
body = re.sub(
    r"SHA-256 del contenuto report \*\*esclusa\*\* la riga hash di §10 \(LF\): `[^`]*`",
    "SHA-256 del contenuto report **esclusa** la riga hash di §10 (LF): ``",
    text,
    count=1,
)
h = hashlib.sha256(body.encode("utf-8")).hexdigest()
final = re.sub(
    r"SHA-256 del contenuto report \*\*esclusa\*\* la riga hash di §10 \(LF\): `[^`]*`",
    f"SHA-256 del contenuto report **esclusa** la riga hash di §10 (LF): `{h}`",
    text,
    count=1,
)
final = final.replace("REPORT_BODY_SHA_PLACEHOLDER", h)
p.write_text(final, encoding="utf-8", newline="\n")
print("REPORT_BODY_SHA", h)
