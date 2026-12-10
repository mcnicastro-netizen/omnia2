#!/usr/bin/env python3
"""G2-B-MONGO-RO-AGG V5.1.3 scrubber — fail-closed sanitizer.

Derived from V4 scrub used by the V5.1.2 probe (immutable).

V5.1.3 delta (minimal, privacy-preserving):
- Exact allowlisted diagnostic tokens still pass unchanged.
- A single matching ASCII quote pair around an allowlisted token
  (e.g. "G2B_STDIN_PROBE_OK") is unwrapped ONLY when:
    * looks_secret(original line) is False (checked before unwrap);
    * after strip, first and last chars are the same ASCII quote (" or ');
    * inner has no quote chars, no backslashes, and matches allowlist exactly.
- Nested quotes, escapes, Unicode/smart quotes, prefixes, ANSI, embedding,
  and secret-bearing lines remain REDACTED_LINE (fail-closed).
- No raw passthrough, no broad whitelist, no gate change.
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

# Smart / fullwidth quotes must never participate in unwrap.
_UNICODE_QUOTES = (
    "\u201c\u201d\u2018\u2019\u00ab\u00bb\uff02\uff07"
)


def looks_secret(line: str) -> bool:
    if any(p.search(line) for p in DENY):
        return True
    if re.search(r"[^\s:@/]+:[^\s:@/]+@[^\s]+", line):
        return True
    return False


def allowlisted_emit(line: str) -> str | None:
    """Return the safe token to emit, or None if line is not an allowlisted form."""
    s = line.strip()
    if any(ch in s for ch in _UNICODE_QUOTES):
        return None
    if ALLOWLIST_LINE.match(s):
        return s
    if len(s) < 2:
        return None
    q = s[0]
    if q not in "\"'":
        return None
    if s[-1] != q:
        return None
    # Exactly one outer ASCII quote pair; no nested/internal quotes or escapes.
    if s.count(q) != 2:
        return None
    inner = s[1:-1]
    if "'" in inner or '"' in inner or "\\" in inner:
        return None
    if not ALLOWLIST_LINE.match(inner):
        return None
    return inner


def scrub_text(text: str, reject_unknown: bool) -> tuple[str, bool]:
    """Return (scrubbed, ok). ok=False means fail-closed reject."""
    out: list[str] = []
    for line in text.splitlines():
        # Secrets win: never extract markers from a secret-bearing line.
        if looks_secret(line):
            out.append("[REDACTED_LINE]")
            continue
        token = allowlisted_emit(line)
        if token is not None:
            out.append(token)
            continue
        if reject_unknown and line.strip():
            return "", False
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
        return 11
    sys.stdout.write(scrubbed)
    if scrubbed and not scrubbed.endswith("\n"):
        sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
