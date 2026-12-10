#!/usr/bin/env python3
"""G2-B-MONGO-RO-AGG V5.1.4 scrubber — fail-closed sanitizer.

Immutable predecessors: V4 / V5.1.3 scrub (not modified).

V5.1.4 delta (narrow, privacy-preserving), after offline G2B-09 forensics:
1. looks_secret(original line) ALWAYS first — no unwrap from secret lines.
2. ANSI/CSI sequences stripped only for allowlist matching; emit bare token only.
3. Matched outer delimiter pair from fixed set \" ' [ ] ( ) { } — one layer,
   exact allowlisted inner, no nested delimiters/backslashes (generalizes V5.1.3 quotes).
4. Exact REPL chrome prefixes from fixed set (\"> \", \"| \") removed only when the
   remainder is an allowlisted form under rules 2–3.
5. No raw passthrough, no broad whitelist, no gate change.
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
    re.compile(r"(?<![A-Za-z0-9])[A-Za-z0-9+/_-]{32,}={0,2}(?![A-Za-z0-9])"),
]

_UNICODE_QUOTES = "\u201c\u201d\u2018\u2019\u00ab\u00bb\uff02\uff07"
_ANSI_CSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07]*(?:\x07|\x1b\\)|\x1b[@-Z\\-_]")
_DELIMS = {"(": ")", "[": "]", "{": "}", '"': '"', "'": "'"}
_PREFIXES = ("> ", "| ")


def looks_secret(line: str) -> bool:
    if any(p.search(line) for p in DENY):
        return True
    if re.search(r"[^\s:@/]+:[^\s:@/]+@[^\s]+", line):
        return True
    return False


def strip_ansi(text: str) -> str:
    return _ANSI_CSI.sub("", text)


def _exact_allowlist(s: str) -> str | None:
    if any(ch in s for ch in _UNICODE_QUOTES):
        return None
    if ALLOWLIST_LINE.match(s):
        return s
    return None


def _delim_unwrap(s: str) -> str | None:
    if len(s) < 2:
        return None
    open_ch = s[0]
    close_ch = _DELIMS.get(open_ch)
    if close_ch is None or s[-1] != close_ch:
        return None
    if open_ch == close_ch:
        if s.count(open_ch) != 2:
            return None
    elif s.count(open_ch) != 1 or s.count(close_ch) != 1:
        return None
    inner = s[1:-1]
    if any(ch in inner for ch in "\"'[](){}\\"):
        return None
    return _exact_allowlist(inner)


def allowlisted_emit(line: str) -> str | None:
    """Return safe token to emit, or None."""
    base = strip_ansi(line).strip()
    tok = _exact_allowlist(base)
    if tok is not None:
        return tok
    tok = _delim_unwrap(base)
    if tok is not None:
        return tok
    for prefix in _PREFIXES:
        if base.startswith(prefix):
            rest = base[len(prefix) :]
            tok = _exact_allowlist(rest) or _delim_unwrap(rest)
            if tok is not None:
                return tok
    return None


def scrub_text(text: str, reject_unknown: bool) -> tuple[str, bool]:
    out: list[str] = []
    for line in text.splitlines():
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
