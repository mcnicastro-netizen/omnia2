#!/usr/bin/env python3
"""Derive body-SHA from the live report (LF), embed it, verify round-trip."""
from pathlib import Path
import hashlib
import re

root = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
report_path = root / "REPORT-G2B-21E-LAUNCHER-LF-STATIC-ACCEPTANCE.md"
text = report_path.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
# Match hash line regardless of section symbol encoding
pat = re.compile(
    r"(SHA-256 del contenuto report \*\*esclusa\*\* la riga hash di .{1,3}9 \(LF\): `)([^`]*)(`)"
)
m = pat.search(text)
if not m:
    raise SystemExit("hash line not found")
# Body = report with empty hash value in that line
body = pat.sub(r"\1\3", text, count=1)
h = hashlib.sha256(body.encode("utf-8")).hexdigest()
final = pat.sub(r"\g<1>" + h + r"\g<3>", text, count=1)
report_path.write_bytes(final.encode("utf-8"))
(root / "_g2b21e_report_body_for_hash.md").write_bytes(body.encode("utf-8"))
# verify
text2 = report_path.read_text(encoding="utf-8")
body2 = pat.sub(r"\1\3", text2, count=1)
h2 = hashlib.sha256(body2.encode("utf-8")).hexdigest()
print("REPORT_BODY_SHA", h)
print("ROUNDTRIP", h == h2 and h in text2)
print(
    "launcher",
    hashlib.sha256((root / "_g2b21e_launcher_lf.sh").read_bytes()).hexdigest(),
)
print(
    "diag",
    hashlib.sha256((root / "_g2b21_remote_tunnel_diag.py").read_bytes()).hexdigest(),
)
