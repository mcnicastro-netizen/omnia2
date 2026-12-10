#!/usr/bin/env python3
from pathlib import Path
import hashlib
import re

root = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
report_path = root / "REPORT-G2B-21-REMOTE-TUNNEL-EXECUTION.md"
text = report_path.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
pat = re.compile(
    r"(SHA-256 del contenuto report \*\*esclusa\*\* la riga hash di .{1,3}15 \(LF\): `)([^`]*)(`)"
)
m = pat.search(text)
if not m:
    raise SystemExit("hash line not found")
body = pat.sub(r"\1\3", text, count=1)
h = hashlib.sha256(body.encode("utf-8")).hexdigest()
final = pat.sub(r"\g<1>" + h + r"\g<3>", text, count=1)
final = final.replace("REPORT_BODY_SHA_PLACEHOLDER", h)
report_path.write_bytes(final.encode("utf-8"))
text2 = report_path.read_text(encoding="utf-8")
body2 = pat.sub(r"\1\3", text2, count=1)
h2 = hashlib.sha256(body2.encode("utf-8")).hexdigest()
print("REPORT_BODY_SHA", h)
print("ROUNDTRIP", h == h2 and h in text2)
