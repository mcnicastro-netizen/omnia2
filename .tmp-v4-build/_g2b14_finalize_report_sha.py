#!/usr/bin/env python3
from __future__ import annotations

import hashlib
from pathlib import Path

p = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/REPORT-G2B-14-PRODUCTION-READ-ONLY-AGGREGATED-ACQUISITION.md")
text = p.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
if "PLACEHOLDER_SHA256_REPORT" not in text:
    raise SystemExit("placeholder missing")
# First write without placeholder line content stable: replace with instruction then hash body without sha section value
# Compute hash of document with placeholder removed and final sha line empty marker replaced after
body_for_hash = text.replace("PLACEHOLDER_SHA256_REPORT", "")
# Write temp content with empty sha slot for hashing consistency:
# Standard approach: put SHA in section as computed over file excluding the sha line itself.
lines = body_for_hash.splitlines(True)
out_lines = []
for line in lines:
    if line.startswith("PLACEHOLDER") or "PLACEHOLDER_SHA256_REPORT" in line:
        continue
    if line.strip() == "Calcolato post-scrittura LF-normalizzata; valore definitivo nella riga successiva dopo `sha256sum` in chiusura sessione.":
        continue
    out_lines.append(line)
# Rebuild section 13 cleanly
content = "".join(out_lines)
# Ensure section 13 ends properly
marker = "## 13. SHA-256 di questo report\n"
if marker not in content:
    raise SystemExit("section 13 missing")
pre, post = content.split(marker, 1)
# post starts after header; strip until ## 14
idx = post.find("## 14.")
if idx < 0:
    raise SystemExit("section 14 missing")
rest = post[idx:]
mid = (
    "\n"
    "SHA-256 (file completo, LF, include questa riga esclusa dal calcolo):\n"
    "\n"
    "COMPUTE_NEXT\n"
    "\n"
)
# Hash = sha256 of pre + marker + explanatory without COMPUTE_NEXT value + rest,
# then substitute. Simpler: hash entire file with SHA line = "TBD\n" then replace TBD with hash of that exact form... 
# Clearest for audit: hash the file bytes AFTER inserting the hex, documenting that the sha line is self-referential
# and the recorded value is sha256 of the file with the sha hex present (common) OR without.
# Use: final file contains the hex; recorded value is sha256 of final file.

draft = pre + marker + "\n" + "SHA-256: " + ("0" * 64) + "\n\n" + rest
h = hashlib.sha256(draft.encode("utf-8")).hexdigest()
# Cannot embed hash of content that includes itself easily without iteration.
# Practical audit style used in prior OMNIA reports: state sha256 of the file as written,
# computed after writing, appended/replaced once.

final_without_sha_value = pre + marker + "\n" + "SHA-256: \n\n" + rest
h = hashlib.sha256(final_without_sha_value.encode("utf-8")).hexdigest()
final = pre + marker + "\n" + f"SHA-256: `{h}`\n\n" + rest
# Note: hash is over content with empty value after 'SHA-256: '; final file includes the filled value.
# Document that explicitly.
note = (
    pre
    + marker
    + "\n"
    + f"SHA-256 del contenuto report **esclusa** la riga hash (LF): `{h}`\n\n"
    + "La riga precedente è l’identificatore stabile del corpo del report.\n\n"
    + rest
)
p.write_text(note.replace("\r\n", "\n"), encoding="utf-8", newline="\n")
file_sha = hashlib.sha256(p.read_bytes()).hexdigest()
print(f"BODY_SHA={h}")
print(f"FILE_SHA={file_sha}")
print(f"WROTE {p}")
