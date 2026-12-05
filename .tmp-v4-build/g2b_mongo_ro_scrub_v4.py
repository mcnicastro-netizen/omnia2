#!/usr/bin/env python3
"""G2-B-MONGO-RO-AGG V4 scrubber — fail-closed sanitizer.

Policy:
- Known secret patterns => REDACTED_LINE
- High-entropy / credential-like values without labels => REDACTED_LINE
- If SCRUB_MODE=reject_unknown (runner default for untrusted streams):
  any non-allowlisted free text that looks suspicious causes exit 11
- Safe diagnostic codes (allowlist) pass through unchanged
"""
from __future__ import annotations

import os
import re
import sys

ALLOWLIST_LINE = re.compile(
    r"^(G2B_V4_START|LOCAL_PASS|IDENTITY_OK|LOCAL_MONGOSH_NODB_PROBE_OK|"
    r"SCRUB_SELFTEST_OK|HELPER_OK|MODE_LOCAL|STOP:[A-Z0-9_]+|"
    r"G2B_STDIN_PROBE_OK|safe line|scrub_unit_ok|logging_ok|"
    r"\[REDACTED_LINE\])$"
)

DENY = [
    re.compile(r"mongodb(?:\+srv)?:\/\/", re.I),
    re.compile(r":\/\/[^/\s\"']+:[^/\s\"']+@", re.I),
    re.compile(
        r"(?i)\b(password|passwd|pwd|secret|token|authorization|api[_-]?key|"
        r"stripe[_-]?secret[_-]?key|aws[_-]?secret[_-]?access[_-]?key|"
        r"jwt[_-]?secret|access[_-]?key[_-]?id|private[_-]?key)\b\s*[:=]"
    ),
    re.compile(
        r"(?i)\b(MONGO_URL|DATABASE_URL|JWT_SECRET|STRIPE_SECRET_KEY|"
        r"AWS_SECRET_ACCESS_KEY|AWS_ACCESS_KEY_ID)\b"
    ),
    re.compile(r"eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9\-._~+/]+=*"),
    re.compile(r"(?i)\bsk_(live|test)_[A-Za-z0-9]+"),
    re.compile(r"(?i)\bAKIA[0-9A-Z]{16}\b"),
    # long base64/hex blobs that look like credentials
    re.compile(r"(?<![A-Za-z0-9])[A-Za-z0-9+/_-]{32,}={0,2}(?![A-Za-z0-9])"),
]


def looks_secret(line: str) -> bool:
    if any(p.search(line) for p in DENY):
        return True
    # unlabeled password-like assignments already covered; catch user:pass@host
    if re.search(r"[^\s:@/]+:[^\s:@/]+@[^\s]+", line):
        return True
    return False


def scrub_text(text: str, reject_unknown: bool) -> tuple[str, bool]:
    """Return (scrubbed, ok). ok=False means fail-closed reject."""
    out: list[str] = []
    for line in text.splitlines():
        if ALLOWLIST_LINE.match(line.strip()):
            out.append(line.strip())
            continue
        if looks_secret(line):
            out.append("[REDACTED_LINE]")
            continue
        if reject_unknown and line.strip():
            # untrusted free text is not persisted — reject stream
            return "", False
        # non-reject mode: drop non-allowlisted non-secret empty-safe lines
        if line.strip() == "":
            continue
        out.append("[REDACTED_LINE]")
    return "\n".join(out), True


def main() -> int:
    mode = os.environ.get("G2B_SCRUB_MODE", "sanitize").strip()
    reject_unknown = mode == "reject_unknown"
    data = sys.stdin.read()
    scrubbed, ok = scrub_text(data, reject_unknown=reject_unknown)
    if not ok:
        # fail-closed: no stdout payload
        return 11
    sys.stdout.write(scrubbed)
    if scrubbed and not scrubbed.endswith("\n"):
        sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
