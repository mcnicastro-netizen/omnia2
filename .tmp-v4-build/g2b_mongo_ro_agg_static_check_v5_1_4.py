#!/usr/bin/env python3
"""Structural static validation of agg_v5_1_4.js — no Mongo execution."""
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
    (r"\bcreateIndexes\b", "createIndexes"),
    (r"\bdropIndex\b", "dropIndex"),
    (r"\bdropIndexes\b", "dropIndexes"),
    (r"\breIndex\b", "reIndex"),
    (r"\bcollMod\b", "collMod"),
    (r"\bdropDatabase\b", "dropDatabase"),
    (r"\bdrop\s*\(", "drop"),
    (r"\bfindOne\b", "findOne"),
    (r"\.find\s*\(", "find"),
    (r"\$sample", "$sample"),
    (r"\$out\b", "$out"),
    (r"\$merge\b", "$merge"),
    (r"mongodump", "mongodump"),
    (r"mongorestore", "mongorestore"),
    (r"\baggregate\s*\(", "aggregate"),
    (r"\bmapReduce\b", "mapReduce"),
    (r"\bcopyDatabase\b", "copyDatabase"),
]

REQUIRED_DOMAIN_KEYS = (
    "users",
    "membership",
    "CommercialCustomer",
    "wallet",
    "billing",
    "listing",
    "trattative",
    "visite",
)


def strip_comments(text: str) -> str:
    stripped = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    stripped = re.sub(r"//.*?$", "", stripped, flags=re.M)
    return stripped


def check_text(text: str) -> list[str]:
    errors: list[str] = []
    stripped = strip_comments(text)
    for pat, name in FORBIDDEN:
        if re.search(pat, stripped):
            errors.append(f"forbidden:{name}")
    if "ALLOWLIST" not in text:
        errors.append("missing_allowlist")
    if "DOMAIN_FOCUS" not in text:
        errors.append("missing_domain_focus")
    for key in REQUIRED_DOMAIN_KEYS:
        if f"{key}:" not in text and f'"{key}"' not in text:
            # DOMAIN_FOCUS uses bare keys like users:
            if not re.search(rf"\b{re.escape(key)}\s*:", text):
                errors.append(f"missing_domain_key:{key}")
    if not re.search(r'\bDB_NAME\s*=\s*"omnia"\s*;', text):
        errors.append("db_name_not_locked_omnia")
    if re.search(r'\bDB_NAME\s*=\s*"(?!omnia)[^"]+"\s*;', text):
        errors.append("db_name_non_omnia")
    if "DB_NAME_LOCK_VIOLATION" not in text:
        errors.append("missing_db_name_lock_guard")
    if not re.search(r"\bEXACT_COUNT\s*=\s*false\b", text):
        errors.append("exact_count_not_locked_false")
    if re.search(r"\bEXACT_COUNT\s*=\s*true\b", text):
        errors.append("exact_count_true_forbidden")
    if re.search(r"\bcountDocuments\s*\(", stripped):
        errors.append("countDocuments_present")
    if "PER_CMD_MAX_TIME_MS" not in text and "maxTimeMS" not in text:
        errors.append("missing_maxtimems")
    if "CLIENT_BUDGET_MS" not in text:
        errors.append("missing_client_budget")
    if "acquisitionComplete" not in text:
        errors.append("missing_acquisition_complete_flag")
    if "partialNeverMeansComplete" not in text and "partialErrors" not in text:
        errors.append("missing_partial_completeness_policy")
    if "ALLOWLIST.length" not in text and not re.search(r"for\s*\(.*ALLOWLIST", text):
        errors.append("missing_sequential_allowlist_loop")
    if re.search(r"getCollectionNames\(\)[\s\S]{0,200}countDocuments", stripped):
        errors.append("counts_all_collections")
    # getSiblingDB only for omnia and admin
    sibling = re.findall(r'getSiblingDB\(\s*["\']([^"\']+)["\']\s*\)', stripped)
    for dbn in sibling:
        if dbn not in ("omnia", "admin"):
            errors.append(f"unexpected_sibling_db:{dbn}")
    return errors


def main() -> int:
    args = sys.argv[1:]
    reject_mode = False
    if args and args[0] == "--reject-sample":
        reject_mode = True
        args = args[1:]
    path = Path(args[0] if args else "/tmp/g2b_mongo_ro_agg_v5_1_4.js")
    text = path.read_text(encoding="utf-8")
    errors = check_text(text)
    ok = len(errors) == 0
    if reject_mode:
        print({"ok": (not ok), "mode": "reject_sample", "errors": errors, "file": str(path)})
        return 0 if (not ok) else 10
    print({"ok": ok, "errors": errors, "file": str(path)})
    return 0 if ok else 10


if __name__ == "__main__":
    raise SystemExit(main())
