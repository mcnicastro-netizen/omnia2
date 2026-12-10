#!/usr/bin/env python3
import hashlib
import re
from pathlib import Path

base = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
for n in (
    "g2b_mongo_ro_run_v5_1_7.sh",
    "g2b_mongo_ro_live_exec_lib_v5_1_7.py",
    "g2b_mongo_ro_rail_cli_resolve_v5_1_7.py",
    "g2b_mongo_ro_validate_g2b17.py",
    "REPORT-G2B-17-RAILWAY-CLI-REMOTE-EXEC-READINESS.md",
    "_install_g2b17_package.py",
):
    p = base / n
    if p.exists():
        p.write_bytes(p.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n"))

p = base / "REPORT-G2B-17-RAILWAY-CLI-REMOTE-EXEC-READINESS.md"
text = p.read_text(encoding="utf-8")
body = re.sub(
    r"SHA-256 del contenuto report \*\*esclusa\*\* la riga hash di §16 \(LF\): `[^`]*`",
    "SHA-256 del contenuto report **esclusa** la riga hash di §16 (LF): ``",
    text,
    count=1,
)
h = hashlib.sha256(body.encode("utf-8")).hexdigest()
final = re.sub(
    r"SHA-256 del contenuto report \*\*esclusa\*\* la riga hash di §16 \(LF\): `[^`]*`",
    f"SHA-256 del contenuto report **esclusa** la riga hash di §16 (LF): `{h}`",
    text,
    count=1,
)
final = final.replace("REPORT_BODY_SHA_PLACEHOLDER", h)
p.write_text(final, encoding="utf-8", newline="\n")
print(h)
