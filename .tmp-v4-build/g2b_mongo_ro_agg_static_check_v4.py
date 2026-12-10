#!/usr/bin/env python3
"""Structural static validation of agg_v4.js — no Mongo execution."""
from __future__ import annotations

import re
import sys
from pathlib import Path

FORBIDDEN = [
    (r"\binsertOne\b", "insertOne"),
    (r"\binsertMany\b", "insertMany"),
    (r"\bupdateOne\b", "updateOne"),
    (r"\bupdateMany\b", "updateMany"),
    (r"\bdeleteOne\b", "deleteOne"),
    (r"\bdeleteMany\b", "deleteMany"),
    (r"\breplaceOne\b", "replaceOne"),
    (r"\bfindAndModify\b", "findAndModify"),
    (r"\bcreateIndex\b", "createIndex"),
    (r"\bdropIndex\b", "dropIndex"),
    (r"\bdrop\s*\(", "drop"),
    (r"\bfindOne\b", "findOne"),
    (r"\.find\s*\(", "find"),
    (r"\$sample", "$sample"),
    (r"\$out\b", "$out"),
    (r"\$merge\b", "$merge"),
    (r"mongodump", "mongodump"),
    (r"mongorestore", "mongorestore"),
    (r"\baggregate\s*\(", "aggregate"),
]


def check_text(text: str, label: str) -> list[str]:
    errors: list[str] = []
    for pat, name in FORBIDDEN:
        if re.search(pat, text):
            errors.append(f"forbidden:{name}")
    if "ALLOWLIST" not in text:
        errors.append("missing_allowlist")
    # EXACT_COUNT must be locked false
    if not re.search(r"\bEXACT_COUNT\s*=\s*false\b", text):
        errors.append("exact_count_not_locked_false")
    if re.search(r"\bEXACT_COUNT\s*=\s*true\b", text):
        errors.append("exact_count_true_forbidden")
    # countDocuments must not appear as active call (policy: disabled)
    # Allow mention in comments only — strip // comments and /* */ blocks first
    stripped = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    stripped = re.sub(r"//.*?$", "", stripped, flags=re.M)
    if re.search(r"\bcountDocuments\s*\(", stripped):
        errors.append("countDocuments_present")
    # require budget constants
    if "PER_CMD_MAX_TIME_MS" not in text and "maxTimeMS" not in text:
        errors.append("missing_maxtimems")
    if "CLIENT_BUDGET_MS" not in text:
        errors.append("missing_client_budget")
    # require sequential for over allowlist
    if "ALLOWLIST.length" not in text and "for (let i = 0; i < ALLOWLIST.length" not in text:
        if not re.search(r"for\s*\(.*ALLOWLIST", text):
            errors.append("missing_sequential_allowlist_loop")
    # no getCollectionNames-driven counting loop over all names for documents
    if re.search(r"getCollectionNames\(\)[\s\S]{0,200}countDocuments", stripped):
        errors.append("counts_all_collections")
    return errors


def main() -> int:
    # Usage: check <file>  OR  check --reject-sample <file>
    args = sys.argv[1:]
    reject_mode = False
    if args and args[0] == "--reject-sample":
        reject_mode = True
        args = args[1:]
    path = Path(args[0] if args else "/tmp/g2b_mongo_ro_agg_v4.js")
    text = path.read_text(encoding="utf-8")
    errors = check_text(text, str(path))
    ok = len(errors) == 0
    if reject_mode:
        # expect NON-conforming sample => must have errors
        print({"ok": (not ok), "mode": "reject_sample", "errors": errors, "file": str(path)})
        return 0 if (not ok) else 10
    print({"ok": ok, "errors": errors, "file": str(path)})
    return 0 if ok else 10


if __name__ == "__main__":
    raise SystemExit(main())
