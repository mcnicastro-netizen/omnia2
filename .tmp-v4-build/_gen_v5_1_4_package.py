#!/usr/bin/env python3
"""Generate V5.1.4 scrub/telemetry/probe/tests (LF). Does not install. Leaves V5.1.2/3 immutable."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

S = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")

SCRUB = r'''#!/usr/bin/env python3
"""G2-B-MONGO-RO-AGG V5.1.4 scrubber — fail-closed sanitizer.

Immutable predecessors: V4 / V5.1.3 scrub (not modified).

V5.1.4 delta (narrow, privacy-preserving), after offline G2B-09 forensics:
1. looks_secret(original line) ALWAYS first — no unwrap from secret lines.
2. ANSI/CSI sequences stripped only for allowlist matching; emit bare token only.
3. Matched outer delimiter pair from fixed set " ' [ ] ( ) { } — one layer,
   exact allowlisted inner, no nested delimiters/backslashes (generalizes V5.1.3 quotes).
4. Exact REPL chrome prefixes from fixed set ("> ", "| ") removed only when the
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
    if s.count(open_ch) != 1 or (close_ch != open_ch and s.count(close_ch) != 1):
        # For quotes open==close: exactly one pair => count==2
        if open_ch == close_ch:
            if s.count(open_ch) != 2:
                return None
        else:
            return None
    if open_ch == close_ch and s.count(open_ch) != 2:
        return None
    if open_ch != close_ch:
        if s.count(open_ch) != 1 or s.count(close_ch) != 1:
            return None
    inner = s[1:-1]
    if any(ch in inner for ch in "\"'[](){}\\"):
        return None
    return _exact_allowlist(inner)


def allowlisted_emit(line: str) -> str | None:
    """Return safe token to emit, or None."""
    # Work on ANSI-stripped view for recognition only.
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
'''


def write_lf(path: Path, text: str) -> str:
    data = text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def derive_probe_tele_meta(scrub_sha: str) -> dict[str, str]:
    hashes: dict[str, str] = {"scrub": scrub_sha}

    # meta_io from v5.1.3 with path lock bump
    meta = (S / "g2b_mongo_ro_meta_io_v5_1_3.py").read_text(encoding="utf-8")
    meta = meta.replace("V5.1.3", "V5.1.4").replace("v5_1_3", "v5_1_4")
    meta = meta.replace("/tmp/g2b-mongo-v5-1-3", "/tmp/g2b-mongo-v5-1-4")
    if "V5_1_3_OUT_DIR" not in meta:
        meta = meta.replace(
            'V5_1_2_OUT_DIR = "/tmp/g2b-mongo-v5-1-2"  # previous generation OUT — reject\n',
            'V5_1_2_OUT_DIR = "/tmp/g2b-mongo-v5-1-2"  # previous generation OUT — reject\n'
            'V5_1_3_OUT_DIR = "/tmp/g2b-mongo-v5-1-3"  # previous generation OUT — reject\n',
        )
        meta = meta.replace(
            '    if path == V5_1_2_OUT_DIR or path.startswith(V5_1_2_OUT_DIR + "/"):\n'
            '        die("V5_1_2_PATH_REJECT")\n',
            '    if path == V5_1_2_OUT_DIR or path.startswith(V5_1_2_OUT_DIR + "/"):\n'
            '        die("V5_1_2_PATH_REJECT")\n'
            '    if path == V5_1_3_OUT_DIR or path.startswith(V5_1_3_OUT_DIR + "/"):\n'
            '        die("V5_1_3_PATH_REJECT")\n',
        )
    hashes["meta"] = write_lf(S / "g2b_mongo_ro_meta_io_v5_1_4.py", meta)

    # telemetry from v5.1.3 + structural forensics helper
    tele = (S / "g2b_mongo_ro_load_telemetry_v5_1_3.py").read_text(encoding="utf-8")
    tele = tele.replace("V5.1.3", "V5.1.4").replace("v5_1_3", "v5_1_4")
    tele = tele.replace("/tmp/g2b-mongo-v5-1-3", "/tmp/g2b-mongo-v5-1-4")
    tele = tele.replace("_g2b_scrub_v5_1_3_dep", "_g2b_scrub_v5_1_4_dep")
    if "V5_1_3_OUT_DIR" not in tele:
        tele = tele.replace(
            'V5_1_2_OUT_DIR = "/tmp/g2b-mongo-v5-1-2"  # previous generation OUT — reject\n',
            'V5_1_2_OUT_DIR = "/tmp/g2b-mongo-v5-1-2"  # previous generation OUT — reject\n'
            'V5_1_3_OUT_DIR = "/tmp/g2b-mongo-v5-1-3"  # previous generation OUT — reject\n',
        )
        tele = tele.replace(
            '    if path == V5_1_2_OUT_DIR or path.startswith(V5_1_2_OUT_DIR + "/"):\n'
            '        raise TelemetryError("V5_1_2_PATH_REJECT")\n',
            '    if path == V5_1_2_OUT_DIR or path.startswith(V5_1_2_OUT_DIR + "/"):\n'
            '        raise TelemetryError("V5_1_2_PATH_REJECT")\n'
            '    if path == V5_1_3_OUT_DIR or path.startswith(V5_1_3_OUT_DIR + "/"):\n'
            '        raise TelemetryError("V5_1_3_PATH_REJECT")\n',
        )

    # Inject structural forensic helper + meta lines (allowlisted pattern extension)
    if "def marker_line_features" not in tele:
        tele = tele.replace(
            "def marker_present(data: bytes) -> bool:\n    return MARKER_BYTES in data\n",
            "def marker_present(data: bytes) -> bool:\n    return MARKER_BYTES in data\n\n\n"
            "def marker_line_features(data: bytes) -> dict[str, str]:\n"
            "    \"\"\"Safe structural features of the first line containing MARKER. No raw persist.\"\"\"\n"
            "    text = data.decode('utf-8', errors='replace')\n"
            "    feat = {\n"
            "        'load_marker_line_found': 'no',\n"
            "        'load_marker_line_len': '0',\n"
            "        'load_marker_line_exact': 'no',\n"
            "        'load_marker_line_ansi': 'no',\n"
            "        'load_marker_line_ascii_quote': 'no',\n"
            "        'load_marker_line_delim': 'no',\n"
            "        'load_marker_line_prefix_gt': 'no',\n"
            "    }\n"
            "    for line in text.splitlines():\n"
            "        if MARKER not in line:\n"
            "            continue\n"
            "        feat['load_marker_line_found'] = 'yes'\n"
            "        feat['load_marker_line_len'] = str(len(line))\n"
            "        stripped = line.strip()\n"
            "        feat['load_marker_line_exact'] = 'yes' if stripped == MARKER else 'no'\n"
            "        feat['load_marker_line_ansi'] = 'yes' if '\\x1b' in line else 'no'\n"
            "        feat['load_marker_line_ascii_quote'] = 'yes' if ('\\\"' in line or \\\"'\\\" in line) else 'no'\n"
            "        feat['load_marker_line_delim'] = 'yes' if any(ch in line for ch in '[](){}') else 'no'\n"
            "        feat['load_marker_line_prefix_gt'] = 'yes' if stripped.startswith('> ') else 'no'\n"
            "        break\n"
            "    return feat\n",
        )
        # Fix the botched quote escaping in generated string - I'll fix properly below

    hashes["tele"] = write_lf(S / "g2b_mongo_ro_load_telemetry_v5_1_4.py", tele)

    # probe from v5.1.3
    probe = (S / "probe_debug_v5_1_3.sh").read_text(encoding="utf-8")
    probe = probe.replace("V5.1.3", "V5.1.4").replace("v5_1_3", "v5_1_4")
    probe = probe.replace("/tmp/g2b-mongo-v5-1-3", "/tmp/g2b-mongo-v5-1-4")
    probe = probe.replace(
        "SCRUB_PY_SRC=/tmp/g2b_mongo_ro_scrub_v5_1_3.py",
        "SCRUB_PY_SRC=/tmp/g2b_mongo_ro_scrub_v5_1_4.py",
    )
    if "V5_1_3_PATH_REJECT" not in probe:
        probe = probe.replace(
            '  /tmp/g2b-mongo-v5-1-2|/tmp/g2b-mongo-v5-1-2/*)\n'
            '    die "V5_1_2_PATH_REJECT"\n'
            '    ;;\n'
            'esac',
            '  /tmp/g2b-mongo-v5-1-2|/tmp/g2b-mongo-v5-1-2/*)\n'
            '    die "V5_1_2_PATH_REJECT"\n'
            '    ;;\n'
            '  /tmp/g2b-mongo-v5-1-3|/tmp/g2b-mongo-v5-1-3/*)\n'
            '    die "V5_1_3_PATH_REJECT"\n'
            '    ;;\n'
            'esac',
        )
    # Source hardening: disable color for mongosh invocations
    if "NO_COLOR=1" not in probe:
        probe = probe.replace(
            "mongosh --nodb --quiet --file \"$PROBE_JS\"",
            "env NO_COLOR=1 TERM=dumb FORCE_COLOR=0 mongosh --nodb --quiet --file \"$PROBE_JS\"",
        )
        probe = probe.replace(
            "printf 'load(\"%s\")\\n' \"$PROBE_JS\" | mongosh --nodb --quiet",
            "printf 'load(\"%s\")\\n' \"$PROBE_JS\" | env NO_COLOR=1 TERM=dumb FORCE_COLOR=0 mongosh --nodb --quiet",
        )
    hashes["probe"] = write_lf(S / "probe_debug_v5_1_4.sh", probe)
    return hashes


def main() -> int:
    h_scrub = write_lf(S / "g2b_mongo_ro_scrub_v5_1_4.py", SCRUB)
    print("scrub", h_scrub)
    # Fix telemetry properly in a second pass after derive - the inject has escaping bugs.
    # Simpler: derive without broken inject, then patch telemetry file with a clean append.
    hashes = derive_probe_tele_meta(h_scrub)
    for k, v in hashes.items():
        print(k, v)

    # Rewrite telemetry features cleanly
    tele_path = S / "g2b_mongo_ro_load_telemetry_v5_1_4.py"
    tele = tele_path.read_text(encoding="utf-8")
    # Remove botched inject if present
    if "def marker_line_features" in tele and "load_marker_line_ascii_quote" in tele:
        # may be broken - regenerate tele from v513 cleanly without inject
        pass

    # Clean regenerate telemetry from v5.1.3
    tele = (S / "g2b_mongo_ro_load_telemetry_v5_1_3.py").read_text(encoding="utf-8")
    tele = tele.replace("V5.1.3", "V5.1.4").replace("v5_1_3", "v5_1_4")
    tele = tele.replace("/tmp/g2b-mongo-v5-1-3", "/tmp/g2b-mongo-v5-1-4")
    tele = tele.replace("_g2b_scrub_v5_1_3_dep", "_g2b_scrub_v5_1_4_dep")
    if "V5_1_3_OUT_DIR" not in tele:
        tele = tele.replace(
            'V5_1_2_OUT_DIR = "/tmp/g2b-mongo-v5-1-2"  # previous generation OUT — reject\n',
            'V5_1_2_OUT_DIR = "/tmp/g2b-mongo-v5-1-2"  # previous generation OUT — reject\n'
            'V5_1_3_OUT_DIR = "/tmp/g2b-mongo-v5-1-3"  # previous generation OUT — reject\n',
        )
        tele = tele.replace(
            '    if path == V5_1_2_OUT_DIR or path.startswith(V5_1_2_OUT_DIR + "/"):\n'
            '        raise TelemetryError("V5_1_2_PATH_REJECT")\n',
            '    if path == V5_1_2_OUT_DIR or path.startswith(V5_1_2_OUT_DIR + "/"):\n'
            '        raise TelemetryError("V5_1_2_PATH_REJECT")\n'
            '    if path == V5_1_3_OUT_DIR or path.startswith(V5_1_3_OUT_DIR + "/"):\n'
            '        raise TelemetryError("V5_1_3_PATH_REJECT")\n',
        )

    FEATURE_FN = '''
def marker_line_features(data: bytes) -> dict[str, str]:
    """Safe structural features of the first line containing MARKER. No raw persist."""
    text = data.decode("utf-8", errors="replace")
    feat = {
        "load_marker_line_found": "no",
        "load_marker_line_len": "0",
        "load_marker_line_exact": "no",
        "load_marker_line_ansi": "no",
        "load_marker_line_ascii_quote": "no",
        "load_marker_line_delim": "no",
        "load_marker_line_prefix_gt": "no",
    }
    for line in text.splitlines():
        if MARKER not in line:
            continue
        feat["load_marker_line_found"] = "yes"
        feat["load_marker_line_len"] = str(len(line))
        stripped = line.strip()
        feat["load_marker_line_exact"] = "yes" if stripped == MARKER else "no"
        feat["load_marker_line_ansi"] = "yes" if "\\x1b" in line or "\x1b" in line else "no"
        feat["load_marker_line_ascii_quote"] = "yes" if ("\\"" in line or "'" in line) else "no"
        feat["load_marker_line_delim"] = "yes" if any(ch in line for ch in "[](){}") else "no"
        feat["load_marker_line_prefix_gt"] = "yes" if stripped.startswith("> ") else "no"
        break
    return feat

'''
    # Fix FEATURE_FN quotes for ascii_quote line
    FEATURE_FN = '''
def marker_line_features(data: bytes) -> dict[str, str]:
    """Safe structural features of the first line containing MARKER. No raw persist."""
    text = data.decode("utf-8", errors="replace")
    feat = {
        "load_marker_line_found": "no",
        "load_marker_line_len": "0",
        "load_marker_line_exact": "no",
        "load_marker_line_ansi": "no",
        "load_marker_line_ascii_quote": "no",
        "load_marker_line_delim": "no",
        "load_marker_line_prefix_gt": "no",
    }
    for line in text.splitlines():
        if MARKER not in line:
            continue
        feat["load_marker_line_found"] = "yes"
        feat["load_marker_line_len"] = str(len(line))
        stripped = line.strip()
        feat["load_marker_line_exact"] = "yes" if stripped == MARKER else "no"
        feat["load_marker_line_ansi"] = "yes" if "\x1b" in line else "no"
        feat["load_marker_line_ascii_quote"] = "yes" if ('"' in line or "'" in line) else "no"
        feat["load_marker_line_delim"] = "yes" if any(ch in line for ch in "[](){}") else "no"
        feat["load_marker_line_prefix_gt"] = "yes" if stripped.startswith("> ") else "no"
        break
    return feat

'''
    tele = tele.replace(
        "def marker_present(data: bytes) -> bool:\n    return MARKER_BYTES in data\n",
        "def marker_present(data: bytes) -> bool:\n    return MARKER_BYTES in data\n"
        + FEATURE_FN,
    )

    # Extend telemetry regex and EvalResult — keep minimal: append forensic lines via meta_append in evaluate
    # Patch evaluate_load_streams to append features after core lines when meta_path set.
    if "marker_line_features(raw_stdout)" not in tele:
        tele = tele.replace(
            "    lines = result.telemetry_lines()\n"
            "    if meta_append_fn is not None:\n"
            "        for line in lines:\n"
            "            meta_append_fn(line)\n"
            "    elif meta_path is not None:\n",
            "    lines = result.telemetry_lines()\n"
            "    # Structural forensics (booleans/lengths only — never raw payload)\n"
            "    for k, v in marker_line_features(raw_stdout).items():\n"
            "        lines.append(f'{k}={v}')\n"
            "    if meta_append_fn is not None:\n"
            "        for line in lines:\n"
            "            meta_append_fn(line)\n"
            "    elif meta_path is not None:\n",
        )
        # Forensic lines won't match _TELEMETRY_LINE — append_meta_line will reject.
        # Use meta_append_fn path OR relax: write forensic via separate allowlist.
        # Simpler approach: print forensic to stdout as STOP-safe? No.
        # Best: extend _TELEMETRY_LINE regex and append_meta_line validation.

    # Extend _TELEMETRY_LINE
    old_re = (
        r'r"load_verdict=[A-Z0-9_]+)$"'
    )
    new_re = (
        r'r"load_verdict=[A-Z0-9_]+|"\n'
        r'    r"load_marker_line_found=(yes|no)|"\n'
        r'    r"load_marker_line_len=[0-9]+|"\n'
        r'    r"load_marker_line_exact=(yes|no)|"\n'
        r'    r"load_marker_line_ansi=(yes|no)|"\n'
        r'    r"load_marker_line_ascii_quote=(yes|no)|"\n'
        r'    r"load_marker_line_delim=(yes|no)|"\n'
        r'    r"load_marker_line_prefix_gt=(yes|no))$"'
    )
    if "load_marker_line_found" not in tele.split("_TELEMETRY_LINE")[1][:800]:
        tele = tele.replace(
            'r"load_verdict=[A-Z0-9_]+)$"\n',
            'r"load_verdict=[A-Z0-9_]+|"\n'
            '    r"load_marker_line_found=(yes|no)|"\n'
            '    r"load_marker_line_len=[0-9]+|"\n'
            '    r"load_marker_line_exact=(yes|no)|"\n'
            '    r"load_marker_line_ansi=(yes|no)|"\n'
            '    r"load_marker_line_ascii_quote=(yes|no)|"\n'
            '    r"load_marker_line_delim=(yes|no)|"\n'
            '    r"load_marker_line_prefix_gt=(yes|no))$"\n',
        )

    # Fix evaluate: forensic lines appended to lines but telemetry_lines() already validated.
    # We append after telemetry_lines() — need to validate forensic with _TELEMETRY_LINE manually
    # and use append_meta_line which checks _TELEMETRY_LINE — good if regex extended.

    # Problem: when meta_append_fn is used in tests, fine. When append_meta_line, forensic must match.
    # Also result.telemetry_lines() doesn't include forensic — we add after — good.

    # But wait - we insert forensic into `lines` then if meta_path, append_meta_line each.
    # append_meta_line checks _TELEMETRY_LINE — extended. Good.

    # When meta_append_fn is None and meta_path is None, forensic unused — OK.

    h_tele = write_lf(tele_path, tele)
    print("tele_fixed", h_tele)

    # Fix meta similarly clean
    meta = (S / "g2b_mongo_ro_meta_io_v5_1_3.py").read_text(encoding="utf-8")
    meta = meta.replace("V5.1.3", "V5.1.4").replace("v5_1_3", "v5_1_4")
    meta = meta.replace("/tmp/g2b-mongo-v5-1-3", "/tmp/g2b-mongo-v5-1-4")
    if "V5_1_3_OUT_DIR" not in meta:
        meta = meta.replace(
            'V5_1_2_OUT_DIR = "/tmp/g2b-mongo-v5-1-2"  # previous generation OUT — reject\n',
            'V5_1_2_OUT_DIR = "/tmp/g2b-mongo-v5-1-2"  # previous generation OUT — reject\n'
            'V5_1_3_OUT_DIR = "/tmp/g2b-mongo-v5-1-3"  # previous generation OUT — reject\n',
        )
        meta = meta.replace(
            '    if path == V5_1_2_OUT_DIR or path.startswith(V5_1_2_OUT_DIR + "/"):\n'
            '        die("V5_1_2_PATH_REJECT")\n',
            '    if path == V5_1_2_OUT_DIR or path.startswith(V5_1_2_OUT_DIR + "/"):\n'
            '        die("V5_1_2_PATH_REJECT")\n'
            '    if path == V5_1_3_OUT_DIR or path.startswith(V5_1_3_OUT_DIR + "/"):\n'
            '        die("V5_1_3_PATH_REJECT")\n',
        )
    print("meta", write_lf(S / "g2b_mongo_ro_meta_io_v5_1_4.py", meta))

    # Fix probe clean
    probe = (S / "probe_debug_v5_1_3.sh").read_text(encoding="utf-8")
    probe = probe.replace("V5.1.3", "V5.1.4").replace("v5_1_3", "v5_1_4")
    probe = probe.replace("/tmp/g2b-mongo-v5-1-3", "/tmp/g2b-mongo-v5-1-4")
    probe = probe.replace(
        "SCRUB_PY_SRC=/tmp/g2b_mongo_ro_scrub_v5_1_3.py",
        "SCRUB_PY_SRC=/tmp/g2b_mongo_ro_scrub_v5_1_4.py",
    )
    if "V5_1_3_PATH_REJECT" not in probe:
        probe = probe.replace(
            '  /tmp/g2b-mongo-v5-1-2|/tmp/g2b-mongo-v5-1-2/*)\n'
            '    die "V5_1_2_PATH_REJECT"\n'
            '    ;;\n'
            'esac',
            '  /tmp/g2b-mongo-v5-1-2|/tmp/g2b-mongo-v5-1-2/*)\n'
            '    die "V5_1_2_PATH_REJECT"\n'
            '    ;;\n'
            '  /tmp/g2b-mongo-v5-1-3|/tmp/g2b-mongo-v5-1-3/*)\n'
            '    die "V5_1_3_PATH_REJECT"\n'
            '    ;;\n'
            'esac',
        )
    probe = probe.replace(
        "mongosh --nodb --quiet --file \"$PROBE_JS\"",
        "env NO_COLOR=1 TERM=dumb FORCE_COLOR=0 mongosh --nodb --quiet --file \"$PROBE_JS\"",
    )
    probe = probe.replace(
        "printf 'load(\"%s\")\\n' \"$PROBE_JS\" | mongosh --nodb --quiet",
        "printf 'load(\"%s\")\\n' \"$PROBE_JS\" | env NO_COLOR=1 TERM=dumb FORCE_COLOR=0 mongosh --nodb --quiet",
    )
    print("probe", write_lf(S / "probe_debug_v5_1_4.sh", probe))
    print("scrub", h_scrub)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
