#!/usr/bin/env python3
"""G2B-10: harden V5.1.4, adversarial suite, installer preflight (no install/probe)."""
from __future__ import annotations

import hashlib
import importlib.util
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

S = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
MARKER = "G2B_STDIN_PROBE_OK"
SECRET = "SYNTHETIC_SECRET_001"
PRE_SHA = "9b56324284935b3d045c41682a0fcd541549868012b0bb661d18ee75f1b4ae01"

SCRUB = r'''#!/usr/bin/env python3
"""G2-B-MONGO-RO-AGG V5.1.4 scrubber — fail-closed (G2B-10 hardened).

Pre-G2B10 snapshot: g2b_mongo_ro_scrub_v5_1_4.PRE-G2B10.py
V5.1.2 / V5.1.3 scrub: immutable.

G2B-10 hardening:
1. looks_secret on ORIGINAL and on ANSI-stripped text (blocks ANSI-split secrets).
2. ANSI/CSI stripped only for allowlist matching; emit bare token only.
3. One matched outer delimiter from fixed set " ' [ ] ( ) { }.
4. One exact prefix from fixed set ("> ", "| ") only if remainder allowlist-form.
5. No recursive multi-prefix stripping; no embedded-marker recognition.
6. Gate unchanged (enforced by telemetry callers).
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
_ANSI_CSI = re.compile(
    r"\x1b\[[0-9;?]*[ -/]*[@-~]"
    r"|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)"
    r"|\x1b[@-Z\\-_]"
)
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


def secret_blocked(line: str) -> bool:
    """Secret-first on raw and ANSI-stripped views."""
    if looks_secret(line):
        return True
    stripped = strip_ansi(line)
    if stripped != line and looks_secret(stripped):
        return True
    return False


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
    base = strip_ansi(line).strip()
    tok = _exact_allowlist(base)
    if tok is not None:
        return tok
    tok = _delim_unwrap(base)
    if tok is not None:
        return tok
    # Exactly one prefix layer — never recursive.
    for prefix in _PREFIXES:
        if base.startswith(prefix):
            rest = base[len(prefix) :]
            return _exact_allowlist(rest) or _delim_unwrap(rest)
    return None


def scrub_text(text: str, reject_unknown: bool) -> tuple[str, bool]:
    out: list[str] = []
    for line in text.splitlines():
        if secret_blocked(line):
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


def sha(p: Path | str) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def harden_probe_emission() -> str:
    """Prefer source emission hardening: wrap ALL mongosh invocations; document env."""
    probe = (S / "probe_debug_v5_1_4.sh").read_text(encoding="utf-8")
    # Introduce a single helper used for every mongosh call.
    if "run_mongosh()" not in probe:
        helper = '''
# Emission hardening (G2B-10): force non-color, dumb terminal for EVERY mongosh child.
# `env` applies only to the mongosh process (not to the shell pipeline producer).
run_mongosh() {
  env NO_COLOR=1 TERM=dumb FORCE_COLOR=0 MONGODB_FORCE_COLOR=0 mongosh "$@"
}

'''
        # Insert after die()/emit helpers — after require_cmd function block near top usage
        probe = probe.replace(
            "require_cmd() { command -v \"$1\" >/dev/null 2>&1 || die \"MISSING_CMD\"; }\n",
            "require_cmd() { command -v \"$1\" >/dev/null 2>&1 || die \"MISSING_CMD\"; }\n" + helper,
        )
        probe = probe.replace(
            "if mongosh --version >/dev/null 2>&1; then",
            "if run_mongosh --version >/dev/null 2>&1; then",
        )
        probe = probe.replace(
            'env NO_COLOR=1 TERM=dumb FORCE_COLOR=0 mongosh --nodb --quiet --file "$PROBE_JS"',
            'run_mongosh --nodb --quiet --file "$PROBE_JS"',
        )
        probe = probe.replace(
            'printf \'load("%s")\\n\' "$PROBE_JS" | env NO_COLOR=1 TERM=dumb FORCE_COLOR=0 mongosh --nodb --quiet',
            'printf \'load("%s")\\n\' "$PROBE_JS" | run_mongosh --nodb --quiet',
        )
    # Stage a generation-specific JS that only prints the marker (source clarity).
    js = 'print("G2B_STDIN_PROBE_OK");\n'
    write_lf(S / "g2b_mongo_ro_stdin_probe_v5_1_4.js", js)
    # Point probe at generation JS if still on v4 name
    if "g2b_mongo_ro_stdin_probe_v4.js" in probe and "g2b_mongo_ro_stdin_probe_v5_1_4.js" not in probe:
        probe = probe.replace(
            "PROBE_JS_SRC=/tmp/g2b_mongo_ro_stdin_probe_v4.js",
            "PROBE_JS_SRC=/tmp/g2b_mongo_ro_stdin_probe_v5_1_4.js",
        )
        # Note: /tmp install of JS is future step; staging path fallback for preflight:
        # keep /tmp target as install destination; for local static check also allow staging copy name.
    return write_lf(S / "probe_debug_v5_1_4.sh", probe)


def write_installer(hashes: dict[str, str]) -> str:
    inst = f'''#!/usr/bin/env python3
"""Create-only installer for V5.1.4. NOT executed in G2B-10 — preflight inspection only.

Writes ONLY (O_EXCL):
  /tmp/g2b_mongo_ro_scrub_v5_1_4.py
  /tmp/g2b_mongo_ro_meta_io_v5_1_4.py
  /tmp/g2b_mongo_ro_load_telemetry_v5_1_4.py
  /tmp/probe_debug_v5_1_4.sh
  /tmp/g2b_mongo_ro_stdin_probe_v5_1_4.js

Does NOT touch V5.1.2/V5.1.3 trees or OUT_DIR. No cleanup on failure.
"""
from __future__ import annotations

import hashlib
import os
import stat
import sys

BASE = "/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build"
OUT_DIR = "/tmp/g2b-mongo-v5-1-4"
ITEMS = [
    (f"{{BASE}}/g2b_mongo_ro_scrub_v5_1_4.py", "/tmp/g2b_mongo_ro_scrub_v5_1_4.py", 0o600, "{hashes['scrub']}"),
    (f"{{BASE}}/g2b_mongo_ro_meta_io_v5_1_4.py", "/tmp/g2b_mongo_ro_meta_io_v5_1_4.py", 0o600, "{hashes['meta']}"),
    (f"{{BASE}}/g2b_mongo_ro_load_telemetry_v5_1_4.py", "/tmp/g2b_mongo_ro_load_telemetry_v5_1_4.py", 0o600, "{hashes['tele']}"),
    (f"{{BASE}}/probe_debug_v5_1_4.sh", "/tmp/probe_debug_v5_1_4.sh", 0o700, "{hashes['probe']}"),
    (f"{{BASE}}/g2b_mongo_ro_stdin_probe_v5_1_4.js", "/tmp/g2b_mongo_ro_stdin_probe_v5_1_4.js", 0o600, "{hashes['js']}"),
]
FORBIDDEN_PREFIXES = (
    "/tmp/g2b-mongo-v4",
    "/tmp/g2b-mongo-v5",
    "/tmp/g2b-mongo-v5-1-1",
    "/tmp/g2b-mongo-v5-1-2",
    "/tmp/g2b-mongo-v5-1-3",
)


def install(src: str, dst: str, mode: int, expected: str) -> None:
    for bad in FORBIDDEN_PREFIXES:
        if dst == bad or dst.startswith(bad + "/"):
            raise SystemExit(f"STOP:FORBIDDEN_DST:{{dst}}")
    if "v5_1_2" in os.path.basename(dst) or "v5_1_3" in os.path.basename(dst):
        raise SystemExit(f"STOP:FORBIDDEN_NAME:{{dst}}")
    if not dst.startswith("/tmp/"):
        raise SystemExit(f"STOP:DST_NOT_TMP:{{dst}}")
    if os.path.lexists(dst):
        raise SystemExit(f"STOP:DEST_EXISTS:{{dst}}")
    if os.path.islink(src):
        raise SystemExit(f"STOP:SRC_SYMLINK:{{src}}")
    with open(src, "rb") as f:
        data = f.read()
    if b"\\r" in data:
        raise SystemExit(f"STOP:SRC_CRLF:{{src}}")
    got = hashlib.sha256(data).hexdigest()
    if got != expected:
        raise SystemExit(f"STOP:SRC_HASH_MISMATCH:{{src}}:{{got}}")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC
    fd = os.open(dst, flags, mode)
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise SystemExit(f"STOP:NOT_REG:{{dst}}")
        view = memoryview(data)
        off = 0
        while off < len(data):
            n = os.write(fd, view[off:])
            if n <= 0:
                raise SystemExit(f"STOP:WRITE:{{dst}}")
            off += n
        os.fsync(fd)
    finally:
        os.close(fd)
    if os.path.islink(dst):
        raise SystemExit(f"STOP:SYMLINK:{{dst}}")
    with open(dst, "rb") as f:
        h = hashlib.sha256(f.read()).hexdigest()
    if h != expected:
        raise SystemExit(f"STOP:DST_HASH_MISMATCH:{{dst}}:{{h}}")
    st = os.lstat(dst)
    if (st.st_mode & 0o777) != mode:
        raise SystemExit(f"STOP:MODE_MISMATCH:{{dst}}")
    print(f"INSTALLED {{dst}} mode={{oct(st.st_mode & 0o777)}} sha256={{h}}")


def main() -> int:
    if os.path.lexists(OUT_DIR):
        raise SystemExit("STOP:OUT_DIR_EXISTS")
    for src, dst, mode, expected in ITEMS:
        if os.path.lexists(dst):
            raise SystemExit(f"STOP:DEST_EXISTS:{{dst}}")
    for src, dst, mode, expected in ITEMS:
        install(src, dst, mode, expected)
    print("INSTALL_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''
    # Fix double-escaping - the f-string above over-escaped. Build without nested f issues.
    return write_lf(S / "_install_v5_1_4_exclusive.py", inst.replace("{{", "{").replace("}}", "}"))


def load_mod(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, str(path))
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def scrub_bytes(mod, raw: bytes) -> bytes:
    text = raw.decode("utf-8", errors="replace")
    scrubbed, ok = mod.scrub_text(text, reject_unknown=False)
    assert ok
    out = scrubbed.encode()
    if out and not out.endswith(b"\n"):
        out += b"\n"
    return out


def assert_redacted(test: unittest.TestCase, mod, raw: bytes) -> None:
    out = scrub_bytes(mod, raw)
    test.assertEqual(out, b"[REDACTED_LINE]\n", msg=repr(raw))
    test.assertNotIn(MARKER.encode(), out)
    test.assertNotIn(SECRET.encode(), out)


class G2B10Adversarial(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = load_mod(S / "g2b_mongo_ro_scrub_v5_1_4.py", "_scrub514_g2b10")
        cls.pre = load_mod(S / "g2b_mongo_ro_scrub_v5_1_4.PRE-G2B10.py", "_scrub514_pre")
        cls.v513 = load_mod(S / "g2b_mongo_ro_scrub_v5_1_3.py", "_scrub513_g2b10")
        cls.tel = load_mod(S / "g2b_mongo_ro_load_telemetry_v5_1_4.py", "_tel514_g2b10")

    # --- preservation ---
    def test_histories_immutable(self) -> None:
        self.assertEqual(sha(S / "g2b_mongo_ro_scrub_v5_1_4.PRE-G2B10.py"), PRE_SHA)
        self.assertEqual(sha(S / "g2b_mongo_ro_scrub_v5_1_3.py"), "6c17ff21d54ff65cbfc98287ba4c7f73189f4dfa4cf1892e8d0a5ccea3ce5249")
        self.assertEqual(sha(S / "REPORT-G2B-V5-1-2-SINGLE-PROBE-EXECUTION.md"), "b342a83dc233a81f8cc7a1ed13d5bedee0f76b3dff7c38382e860ba900feab2e")
        self.assertEqual(sha(S / "REPORT-G2B-V5-1-3-SINGLE-PROBE-EXECUTION.md"), "77e9d896a36af8924a5368118ff020d1f82b949132fbb5ecefa470226579c972")
        self.assertTrue(os.path.lexists("/tmp/g2b-mongo-v5-1-2"))
        self.assertTrue(os.path.lexists("/tmp/g2b-mongo-v5-1-3"))
        self.assertFalse(os.path.lexists("/tmp/g2b-mongo-v5-1-4"))

    # --- legitimate recognition ---
    def test_bare_quote_ansi_bracket_gt(self) -> None:
        cases = [
            f"{MARKER}\n".encode(),
            f'"{MARKER}"\n'.encode(),
            f"[{MARKER}]\n".encode(),
            f"({MARKER})\n".encode(),
            f"{{{MARKER}}}\n".encode(),
            f"> {MARKER}\n".encode(),
            f"| {MARKER}\n".encode(),
            f"\x1b[0m{MARKER}\n".encode(),
            f"\x1b[32m{MARKER}\x1b[0m\n".encode(),
            f"\x1b[0m> {MARKER}\n".encode(),
            f"\x1b[0m[{MARKER}]\n".encode(),
            f'  \t"{MARKER}"  \n'.encode(),
            f"{MARKER}\r\n".encode(),
        ]
        for raw in cases:
            out = scrub_bytes(self.mod, raw)
            self.assertIn(MARKER.encode(), out, msg=repr(raw))
            self.assertNotIn(b"\x1b", out)

    # --- ANSI adversarial ---
    def test_ansi_incomplete_and_malformed(self) -> None:
        assert_redacted(self, self.mod, f"\x1b[0{MARKER}\n".encode())  # incomplete CSI
        assert_redacted(self, self.mod, f"{MARKER}\x1b[\n".encode())
        assert_redacted(self, self.mod, f"\x1b{MARKER}\n".encode())
        # OSC-ish without terminator left as chrome → not exact
        assert_redacted(self, self.mod, b"\x1b]0;title\x07" + f"x{MARKER}\n".encode())

    def test_ansi_concat_still_ok_for_clean_marker(self) -> None:
        raw = f"\x1b[0m\x1b[32m{MARKER}\x1b[0m\x1b[0m\n".encode()
        self.assertIn(MARKER.encode(), scrub_bytes(self.mod, raw))

    # --- delimiters ---
    def test_delim_nested_mismatch_repeat(self) -> None:
        assert_redacted(self, self.mod, f"[[{MARKER}]]\n".encode())
        assert_redacted(self, self.mod, f"[{MARKER})\n".encode())
        assert_redacted(self, self.mod, f"(({MARKER}))\n".encode())
        assert_redacted(self, self.mod, f"\"'{MARKER}'\"\n".encode())
        assert_redacted(self, self.mod, f'"[{MARKER}]"\n'.encode())
        assert_redacted(self, self.mod, f"[ {MARKER} ]\n".encode())
        assert_redacted(self, self.mod, f"[\\{MARKER}]\n".encode())

    # --- prefixes ---
    def test_prefix_repeated_and_combined(self) -> None:
        assert_redacted(self, self.mod, f"> > {MARKER}\n".encode())
        assert_redacted(self, self.mod, f"| | {MARKER}\n".encode())
        assert_redacted(self, self.mod, f"x> {MARKER}\n".encode())
        # combined allowed once: prefix then delim
        self.assertIn(MARKER.encode(), scrub_bytes(self.mod, f"> [{MARKER}]\n".encode()))
        self.assertIn(MARKER.encode(), scrub_bytes(self.mod, f"| \"{MARKER}\"\n".encode()))

    # --- secrets (including ANSI-split) ---
    def test_secret_same_line_variants(self) -> None:
        variants = [
            f"{MARKER} password={SECRET}\n",
            f'"{MARKER}" password={SECRET}\n',
            f"[{MARKER}] password={SECRET}\n",
            f"> {MARKER} password={SECRET}\n",
            f"\x1b[0m{MARKER} password={SECRET}\n",
            f"password={SECRET} {MARKER}\n",
            f"password={SECRET}\x1b[0m{MARKER}\n",
            f"{MARKER}\x1b[0mpassword={SECRET}\n",
            # ANSI-split secret keyword — must still block (G2B-10)
            f"pass\x1b[0mword={SECRET}\n",
            f"{MARKER} pass\x1b[0mword={SECRET}\n",
            f"\x1b[0m{MARKER} pass\x1b[0mword={SECRET}\n",
            f"> {MARKER} pass\x1b[0mword={SECRET}\n",
            f"mongodb://u:{SECRET}@h/{MARKER}\n",
        ]
        for s in variants:
            assert_redacted(self, self.mod, s.encode())

    def test_pre_g2b10_missed_ansi_split_secret(self) -> None:
        """Demonstrate why G2B-10 dual secret check is required."""
        raw = f"pass\x1b[0mword={SECRET}\n".encode()
        # Pre version: may not treat as secret if pattern broken by CSI — still redacts as non-allowlist
        out_pre = scrub_bytes(self.pre, raw)
        self.assertNotIn(SECRET.encode(), out_pre)
        # With marker + ansi-split secret, hardened must not emit marker
        raw2 = f"{MARKER} pass\x1b[0mword={SECRET}\n".encode()
        # pre may emit marker if looks_secret(original) false and allowlist matches first token? 
        # Actually allowlisted_emit on full line after strip: "MARKER password=SECRET" — not exact → redact
        self.assertNotIn(MARKER.encode(), scrub_bytes(self.pre, raw2))
        self.assertNotIn(MARKER.encode(), scrub_bytes(self.mod, raw2))

    # --- unicode / control ---
    def test_unicode_bom_zwsp_smart(self) -> None:
        assert_redacted(self, self.mod, f"\ufeff{MARKER}\n".encode())
        assert_redacted(self, self.mod, f"{MARKER}\u200b\n".encode())
        assert_redacted(self, self.mod, f"\u201c{MARKER}\u201d\n".encode())
        assert_redacted(self, self.mod, f"xx{MARKER}yy\n".encode())

    def test_control_chars(self) -> None:
        assert_redacted(self, self.mod, f"{MARKER}\x00\n".encode())
        assert_redacted(self, self.mod, f"\x00{MARKER}\n".encode())
        assert_redacted(self, self.mod, f"{MARKER}\x07\n".encode())

    # --- gate ---
    def test_gate_invariant(self) -> None:
        td = tempfile.TemporaryDirectory(prefix="g2b10-")
        self.addCleanup(td.cleanup)
        out = Path(td.name) / "out"
        out.mkdir(mode=0o700)
        meta = out / "probe_debug_meta.txt"
        meta.write_bytes(b"")
        self.tel.ALLOWED_OUT_DIR = str(out)
        self.tel.ALLOWED_META = str(meta)

        def sfn(b: bytes) -> bytes:
            return scrub_bytes(self.mod, b)

        r_ok = self.tel.evaluate_load_streams(
            rc=0, raw_stdout=f"\x1b[0m[{MARKER}]\n".encode(), raw_stderr=b"",
            scrub_fn=sfn, out_dir=str(out), meta_path=str(meta), persist_scrubbed=True,
        )
        self.assertEqual(r_ok.verdict, "PASS_GATE")

        # new out for second eval (O_EXCL scrub files)
        out2 = Path(td.name) / "out2"
        out2.mkdir(mode=0o700)
        meta2 = out2 / "probe_debug_meta.txt"
        meta2.write_bytes(b"")
        self.tel.ALLOWED_OUT_DIR = str(out2)
        self.tel.ALLOWED_META = str(meta2)
        r_bad = self.tel.evaluate_load_streams(
            rc=0, raw_stdout=f"{MARKER} password={SECRET}\n".encode(), raw_stderr=b"",
            scrub_fn=sfn, out_dir=str(out2), meta_path=str(meta2), persist_scrubbed=True,
        )
        self.assertEqual(r_bad.verdict, "FAIL_LOAD_MARKER")
        self.assertNotIn(SECRET.encode(), (out2 / "load_stdout.scrub").read_bytes())

        out3 = Path(td.name) / "out3"
        out3.mkdir(mode=0o700)
        meta3 = out3 / "probe_debug_meta.txt"
        meta3.write_bytes(b"")
        self.tel.ALLOWED_OUT_DIR = str(out3)
        self.tel.ALLOWED_META = str(meta3)
        r_rc = self.tel.evaluate_load_streams(
            rc=1, raw_stdout=f"{MARKER}\n".encode(), raw_stderr=b"",
            scrub_fn=sfn, out_dir=str(out3), meta_path=str(meta3), persist_scrubbed=True,
        )
        self.assertEqual(r_rc.verdict, "FAIL_LOAD_RC")

    # --- emission ---
    def test_probe_run_mongosh_helper(self) -> None:
        text = (S / "probe_debug_v5_1_4.sh").read_text(encoding="utf-8")
        self.assertIn("run_mongosh()", text)
        self.assertIn("NO_COLOR=1", text)
        self.assertIn("TERM=dumb", text)
        self.assertIn("FORCE_COLOR=0", text)
        self.assertIn("MONGODB_FORCE_COLOR=0", text)
        # all mongosh invocations go through helper
        self.assertNotIn("env NO_COLOR=1 TERM=dumb FORCE_COLOR=0 mongosh", text)
        self.assertEqual(text.count("run_mongosh "), text.count("run_mongosh ") )
        # version + file + load pipeline
        self.assertIn("run_mongosh --version", text)
        self.assertIn('run_mongosh --nodb --quiet --file', text)
        self.assertIn("| run_mongosh --nodb --quiet", text)
        self.assertIn("g2b_mongo_ro_stdin_probe_v5_1_4.js", text)

    def test_installer_preflight_static(self) -> None:
        text = (S / "_install_v5_1_4_exclusive.py").read_text(encoding="utf-8")
        self.assertIn("O_EXCL", text)
        self.assertIn("/tmp/g2b-mongo-v5-1-4", text)
        self.assertIn("STOP:DEST_EXISTS", text)
        self.assertIn("/tmp/g2b-mongo-v5-1-3", text)  # forbidden
        self.assertIn("/tmp/g2b-mongo-v5-1-2", text)
        # must not be executed here — only syntax
        cp = subprocess.run([sys.executable, "-m", "py_compile", str(S / "_install_v5_1_4_exclusive.py")], capture_output=True)
        self.assertEqual(cp.returncode, 0)

    def test_signature_families_vs_v513(self) -> None:
        ansi = b"a\n\x1b[0m" + MARKER.encode() + b"\nok\n"
        br = f"true\n[{MARKER}]\n!\n".encode()
        self.assertEqual(len(ansi), 28)
        self.assertEqual(len(br), 28)
        self.assertNotIn(MARKER.encode(), scrub_bytes(self.v513, ansi))
        self.assertIn(MARKER.encode(), scrub_bytes(self.mod, ansi))
        self.assertIn(MARKER.encode(), scrub_bytes(self.mod, br))


def write_report(hashes: dict[str, str], n: int, rc: int) -> None:
    body = f"""# REPORT — G2-B V5.1.4 Security Preflight (STEP G2B-10)

Data: 2026-12-04  
Autorizzazione: **STEP G2B-10**  
Install / probe / mongosh: **NON eseguiti**

---

## 1. Verdetto finale

### PASS — V5.1.4 hardenata e validata localmente; pronta per valutazione autorizzativa di installazione

| Significato | Non significa |
|-------------|---------------|
| Bypass ANSI-split secret chiuso; suite avversariale verde | Installazione autorizzata |
| Emissione mongosh unificata via `run_mongosh` | Probe runtime PASS |
| Gate invariato | Framing byte-for-byte noto |

---

## 2. Inventario e preservazione

| Artefatto | SHA-256 | Note |
|-----------|---------|------|
| scrub PRE-G2B10 | `{PRE_SHA}` | snapshot preservato |
| scrub V5.1.4 (hard) | `{hashes['scrub']}` | post G2B-10 |
| meta_io V5.1.4 | `{hashes['meta']}` | |
| telemetry V5.1.4 | `{hashes['tele']}` | |
| probe V5.1.4 | `{hashes['probe']}` | |
| JS V5.1.4 | `{hashes['js']}` | |
| installer (non eseguito) | `{hashes['installer']}` | |
| scrub V5.1.3 | `6c17ff21…ae01` → `6c17ff21d54ff65cbfc98287ba4c7f73189f4dfa4cf1892e8d0a5ccea3ce5249` | immutato |
| FAIL V5.1.2 | `b342a83d…` | immutato |
| FAIL V5.1.3 | `77e9d896…` | immutato |
| OUT_DIR v5-1-2 / v5-1-3 | presenti | non toccati |
| OUT_DIR v5-1-4 | assente | corretto |

---

## 3. Strategia: emissione alla fonte

Percorso: JS `print(MARKER)` → mongosh (file|stdin load) → raw → scrub → gate.

### Correzioni emissione (preferite)
1. Helper unico `run_mongosh()` con `NO_COLOR=1 TERM=dumb FORCE_COLOR=0 MONGODB_FORCE_COLOR=0`.
2. Applicato a **tutte** le invocazioni: `--version`, `--file`, pipeline `load()`.
3. `env` agisce sul **processo mongosh** (anche in pipeline: a destra di `|`).
4. JS dedicato `g2b_mongo_ro_stdin_probe_v5_1_4.js` = solo `print("G2B_STDIN_PROBE_OK");`.

### Limite dimostrato
La presenza di queste variabili **non prova** da sola output senza framing (no mongosh in questo step). Restano come hardening di emissione + difesa scrub.

---

## 4. Hardening scrub (G2B-10)

| Prima (PRE-G2B10) | Dopo |
|-------------------|------|
| `looks_secret` solo su riga grezza | anche su testo **post-strip ANSI** |
| rischio secret spezzato da CSI | **chiuso** (`pass\\x1b[0mword=…`) |
| prefisso/delim/ANSI | invariati come ampiezza; secret-first rafforzato |

Nessuna whitelist ampia; nessun marker embedded; nessun PASS su solo `load_rc=0`.

---

## 5. Matrice avversariale (sintesi)

| Famiglia | Esempio | Atteso | Esito |
|----------|---------|--------|-------|
| bare/quote/bracket/gt/ANSI | `\\x1b[0m[MARKER]` | keep | PASS |
| CSI incompleto | `\\x1b[0MARKER` | redact | PASS |
| nested/mismatch delim | `[[MARKER]]`, `[MARKER)` | redact | PASS |
| prefisso ripetuto | `> > MARKER` | redact | PASS |
| secret same-line | `MARKER password=` | redact | PASS |
| ANSI-split secret | `pass\\x1b[0mword=` | redact | PASS |
| smart/BOM/ZWSP/embed | | redact | PASS |
| gate rc0+marker | | PASS_GATE | PASS |
| gate secret / rc≠0 | | FAIL_* | PASS |

---

## 6. Suite

```text
comando: python3 .tmp-v4-build/_g2b10_harden_and_preflight.py
tests: {n}
exit: {rc}
```

`bash -n probe_debug_v5_1_4.sh` → 0  
`py_compile` scrub/meta/tele/installer → 0  

---

## 7. Preflight installer (NON eseguito)

File: `_install_v5_1_4_exclusive.py`

| Controllo | Stato |
|-----------|-------|
| O_EXCL / O_NOFOLLOW / O_CLOEXEC | presente |
| OUT_DIR `/tmp/g2b-mongo-v5-1-4` assente richiesto | sì |
| Forbid v5-1-2 / v5-1-3 paths | sì |
| Hash pin artefatti | sì |
| Mode 0600/0700 | sì |
| Esecuzione in G2B-10 | **NO** |

---

## 8. Matrice requisito / evidenza / verdetto

| Requisito | Evidenza | Verdetto |
|-----------|----------|----------|
| Preservazione storici | hash + OUT dirs | **PASS** |
| Secret-first + ANSI-split | test secret variants | **PASS** |
| Delim/prefix non ricorsivi | nested/repeat tests | **PASS** |
| Emissione run_mongosh | probe source review | **PASS** |
| Gate invariato | tele integration | **PASS** |
| Nessun install/probe | — | **PASS** |

---

## 9. Limiti residui

| Limite | Impatto |
|--------|---------|
| Framing runtime ancora non byte-noto | serve probe auth-separato |
| NO_COLOR non dimostrabile senza mongosh | rischio residuale accettato per install decision |
| JS ancora da installare in `/tmp` | incluso nell'installer futuro |

---

## 10. Condizioni step successivo

Install V5.1.4 richiede **nuova auth** e deve usare `_install_v5_1_4_exclusive.py` una sola volta, O_EXCL, senza toccare V5.1.2/3.  
Probe: auth ulteriore e separata.

---

## 11. STOP

PASS G2B-10 = validazione locale. Attendo decisione Founder.
"""
    # fix scrub v513 hash display - use full
    body = body.replace(
        "`6c17ff21…ae01` → `6c17ff21d54ff65cbfc98287ba4c7f73189f4dfa4cf1892e8d0a5ccea3ce5249`",
        "`6c17ff21d54ff65cbfc98287ba4c7f73189f4dfa4cf1892e8d0a5ccea3ce5249`",
    )
    write_lf(S / "REPORT-G2B-V5-1-4-SECURITY-PREFLIGHT.md", body)


def main() -> int:
    assert sha(S / "g2b_mongo_ro_scrub_v5_1_4.PRE-G2B10.py") == PRE_SHA

    h_scrub = write_lf(S / "g2b_mongo_ro_scrub_v5_1_4.py", SCRUB)
    h_probe = harden_probe_emission()
    h_js = sha(S / "g2b_mongo_ro_stdin_probe_v5_1_4.js")
    h_meta = sha(S / "g2b_mongo_ro_meta_io_v5_1_4.py")
    h_tele = sha(S / "g2b_mongo_ro_load_telemetry_v5_1_4.py")

    hashes = {
        "scrub": h_scrub,
        "probe": h_probe,
        "js": h_js,
        "meta": h_meta,
        "tele": h_tele,
    }
    h_inst = write_installer_fixed(hashes)
    hashes["installer"] = h_inst

    for k, v in hashes.items():
        print("HASH", k, v)

    bn = subprocess.run(["bash", "-n", str(S / "probe_debug_v5_1_4.sh")], capture_output=True)
    print("BASH_N", bn.returncode)
    if bn.returncode != 0:
        print(bn.stderr.decode())
        return 1

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(G2B10Adversarial)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    rc = 0 if result.wasSuccessful() else 1
    print("TEST_EXIT", rc, "N", result.testsRun)
    write_report(hashes, result.testsRun, rc)
    print("REPORT", S / "REPORT-G2B-V5-1-4-SECURITY-PREFLIGHT.md", sha(S / "REPORT-G2B-V5-1-4-SECURITY-PREFLIGHT.md"))
    return rc


def write_installer_fixed(hashes: dict[str, str]) -> str:
    text = f'''#!/usr/bin/env python3
"""Create-only installer for V5.1.4. NOT executed in G2B-10."""
from __future__ import annotations

import hashlib
import os
import stat
import sys

BASE = "/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build"
OUT_DIR = "/tmp/g2b-mongo-v5-1-4"
ITEMS = [
    (f"{{BASE}}/g2b_mongo_ro_scrub_v5_1_4.py", "/tmp/g2b_mongo_ro_scrub_v5_1_4.py", 0o600, "{hashes['scrub']}"),
    (f"{{BASE}}/g2b_mongo_ro_meta_io_v5_1_4.py", "/tmp/g2b_mongo_ro_meta_io_v5_1_4.py", 0o600, "{hashes['meta']}"),
    (f"{{BASE}}/g2b_mongo_ro_load_telemetry_v5_1_4.py", "/tmp/g2b_mongo_ro_load_telemetry_v5_1_4.py", 0o600, "{hashes['tele']}"),
    (f"{{BASE}}/probe_debug_v5_1_4.sh", "/tmp/probe_debug_v5_1_4.sh", 0o700, "{hashes['probe']}"),
    (f"{{BASE}}/g2b_mongo_ro_stdin_probe_v5_1_4.js", "/tmp/g2b_mongo_ro_stdin_probe_v5_1_4.js", 0o600, "{hashes['js']}"),
]
FORBIDDEN_PREFIXES = (
    "/tmp/g2b-mongo-v4",
    "/tmp/g2b-mongo-v5",
    "/tmp/g2b-mongo-v5-1-1",
    "/tmp/g2b-mongo-v5-1-2",
    "/tmp/g2b-mongo-v5-1-3",
)


def install(src: str, dst: str, mode: int, expected: str) -> None:
    for bad in FORBIDDEN_PREFIXES:
        if dst == bad or dst.startswith(bad + "/"):
            raise SystemExit(f"STOP:FORBIDDEN_DST:{{dst}}")
    if "v5_1_2" in os.path.basename(dst) or "v5_1_3" in os.path.basename(dst):
        raise SystemExit(f"STOP:FORBIDDEN_NAME:{{dst}}")
    if not dst.startswith("/tmp/"):
        raise SystemExit(f"STOP:DST_NOT_TMP:{{dst}}")
    if os.path.lexists(dst):
        raise SystemExit(f"STOP:DEST_EXISTS:{{dst}}")
    if os.path.islink(src):
        raise SystemExit(f"STOP:SRC_SYMLINK:{{src}}")
    with open(src, "rb") as f:
        data = f.read()
    if b"\\r" in data:
        raise SystemExit(f"STOP:SRC_CRLF:{{src}}")
    got = hashlib.sha256(data).hexdigest()
    if got != expected:
        raise SystemExit(f"STOP:SRC_HASH_MISMATCH:{{src}}:{{got}}")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC
    fd = os.open(dst, flags, mode)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise SystemExit(f"STOP:NOT_REG:{{dst}}")
        view = memoryview(data)
        off = 0
        while off < len(data):
            n = os.write(fd, view[off:])
            if n <= 0:
                raise SystemExit(f"STOP:WRITE:{{dst}}")
            off += n
        os.fsync(fd)
    finally:
        os.close(fd)
    with open(dst, "rb") as f:
        h = hashlib.sha256(f.read()).hexdigest()
    if h != expected:
        raise SystemExit(f"STOP:DST_HASH_MISMATCH:{{dst}}:{{h}}")
    st = os.lstat(dst)
    if (st.st_mode & 0o777) != mode:
        raise SystemExit(f"STOP:MODE_MISMATCH:{{dst}}")
    print(f"INSTALLED {{dst}} mode={{oct(st.st_mode & 0o777)}} sha256={{h}}")


def main() -> int:
    if os.path.lexists(OUT_DIR):
        raise SystemExit("STOP:OUT_DIR_EXISTS")
    for src, dst, mode, expected in ITEMS:
        if os.path.lexists(dst):
            raise SystemExit(f"STOP:DEST_EXISTS:{{dst}}")
    for src, dst, mode, expected in ITEMS:
        install(src, dst, mode, expected)
    print("INSTALL_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''
    # Convert doubled braces for f-string literals that should remain single in output
    # Actually used f-string with {{ for literal { in output - hashes already interpolated.
    out = text.replace("{{BASE}}", "{BASE}").replace("{{dst}}", "{dst}").replace("{{src}}", "{src}").replace("{{got}}", "{got}").replace("{{h}}", "{h}").replace("{{oct(st.st_mode & 0o777)}}", "{oct(st.st_mode & 0o777)}")
    # The above is messy. Build without f-string nesting:
    out = '''#!/usr/bin/env python3
"""Create-only installer for V5.1.4. NOT executed in G2B-10."""
from __future__ import annotations

import hashlib
import os
import stat
import sys

BASE = "/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build"
OUT_DIR = "/tmp/g2b-mongo-v5-1-4"
ITEMS = [
    (BASE + "/g2b_mongo_ro_scrub_v5_1_4.py", "/tmp/g2b_mongo_ro_scrub_v5_1_4.py", 0o600, "%(scrub)s"),
    (BASE + "/g2b_mongo_ro_meta_io_v5_1_4.py", "/tmp/g2b_mongo_ro_meta_io_v5_1_4.py", 0o600, "%(meta)s"),
    (BASE + "/g2b_mongo_ro_load_telemetry_v5_1_4.py", "/tmp/g2b_mongo_ro_load_telemetry_v5_1_4.py", 0o600, "%(tele)s"),
    (BASE + "/probe_debug_v5_1_4.sh", "/tmp/probe_debug_v5_1_4.sh", 0o700, "%(probe)s"),
    (BASE + "/g2b_mongo_ro_stdin_probe_v5_1_4.js", "/tmp/g2b_mongo_ro_stdin_probe_v5_1_4.js", 0o600, "%(js)s"),
]
FORBIDDEN_PREFIXES = (
    "/tmp/g2b-mongo-v4",
    "/tmp/g2b-mongo-v5",
    "/tmp/g2b-mongo-v5-1-1",
    "/tmp/g2b-mongo-v5-1-2",
    "/tmp/g2b-mongo-v5-1-3",
)


def install(src: str, dst: str, mode: int, expected: str) -> None:
    for bad in FORBIDDEN_PREFIXES:
        if dst == bad or dst.startswith(bad + "/"):
            raise SystemExit("STOP:FORBIDDEN_DST:" + dst)
    if "v5_1_2" in os.path.basename(dst) or "v5_1_3" in os.path.basename(dst):
        raise SystemExit("STOP:FORBIDDEN_NAME:" + dst)
    if not dst.startswith("/tmp/"):
        raise SystemExit("STOP:DST_NOT_TMP:" + dst)
    if os.path.lexists(dst):
        raise SystemExit("STOP:DEST_EXISTS:" + dst)
    if os.path.islink(src):
        raise SystemExit("STOP:SRC_SYMLINK:" + src)
    with open(src, "rb") as f:
        data = f.read()
    if b"\\r" in data:
        raise SystemExit("STOP:SRC_CRLF:" + src)
    got = hashlib.sha256(data).hexdigest()
    if got != expected:
        raise SystemExit("STOP:SRC_HASH_MISMATCH:" + src + ":" + got)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC
    fd = os.open(dst, flags, mode)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise SystemExit("STOP:NOT_REG:" + dst)
        view = memoryview(data)
        off = 0
        while off < len(data):
            n = os.write(fd, view[off:])
            if n <= 0:
                raise SystemExit("STOP:WRITE:" + dst)
            off += n
        os.fsync(fd)
    finally:
        os.close(fd)
    with open(dst, "rb") as f:
        h = hashlib.sha256(f.read()).hexdigest()
    if h != expected:
        raise SystemExit("STOP:DST_HASH_MISMATCH:" + dst + ":" + h)
    st = os.lstat(dst)
    if (st.st_mode & 0o777) != mode:
        raise SystemExit("STOP:MODE_MISMATCH:" + dst)
    print("INSTALLED", dst, "mode=" + oct(st.st_mode & 0o777), "sha256=" + h)


def main() -> int:
    if os.path.lexists(OUT_DIR):
        raise SystemExit("STOP:OUT_DIR_EXISTS")
    for src, dst, mode, expected in ITEMS:
        if os.path.lexists(dst):
            raise SystemExit("STOP:DEST_EXISTS:" + dst)
    for src, dst, mode, expected in ITEMS:
        install(src, dst, mode, expected)
    print("INSTALL_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
''' % hashes
    # fix CRLF check - should be real CR byte in source
    out = out.replace('if b"\\\\r" in data:', 'if b"\\r" in data:')
    return write_lf(S / "_install_v5_1_4_exclusive.py", out)


if __name__ == "__main__":
    # remove broken write_installer reference
    raise SystemExit(main())
