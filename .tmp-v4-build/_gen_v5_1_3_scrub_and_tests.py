#!/usr/bin/env python3
"""Generate V5.1.3 scrubber + synthetic/regression tests (LF only). No install."""
from __future__ import annotations

from pathlib import Path

STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")

SCRUB = r'''#!/usr/bin/env python3
"""G2-B-MONGO-RO-AGG V5.1.3 scrubber — fail-closed sanitizer.

Derived from V4 scrub used by the V5.1.2 probe (immutable).

V5.1.3 delta (minimal, privacy-preserving):
- Exact allowlisted diagnostic tokens still pass unchanged.
- A single matching quote pair around an allowlisted token
  (e.g. "G2B_STDIN_PROBE_OK") is unwrapped ONLY when the original
  line does not look secret; the emitted line is the bare token.
- Lines that mix allowlisted tokens with other content, prefixes,
  ANSI, or secrets remain REDACTED_LINE (fail-closed).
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


def looks_secret(line: str) -> bool:
    if any(p.search(line) for p in DENY):
        return True
    if re.search(r"[^\s:@/]+:[^\s:@/]+@[^\s]+", line):
        return True
    return False


def allowlisted_emit(line: str) -> str | None:
    """Return the safe token to emit, or None if line is not an allowlisted form."""
    s = line.strip()
    if ALLOWLIST_LINE.match(s):
        return s
    # Single matching quote pair around an allowlisted token only.
    if len(s) >= 2 and s[0] == s[-1] and s[0] in "\"'":
        inner = s[1:-1]
        if ALLOWLIST_LINE.match(inner):
            return inner
    return None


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
'''

TEST = r'''#!/usr/bin/env python3
"""Synthetic + regression tests for G2-B scrub V5.1.3 (offline, no mongosh)."""
from __future__ import annotations

import hashlib
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
MARKER = "G2B_STDIN_PROBE_OK"
SECRET = "SYNTHETIC_SECRET_001"
V512_TELE = HERE / "g2b_mongo_ro_load_telemetry_v5_1_2.py"
V512_SCRUB_STAGING = HERE / "g2b_mongo_ro_scrub_v4.py"
V513_SCRUB = HERE / "g2b_mongo_ro_scrub_v5_1_3.py"
FAIL_REPORT = HERE / "REPORT-G2B-V5-1-2-SINGLE-PROBE-EXECUTION.md"
FAIL_REPORT_SHA = "b342a83dc233a81f8cc7a1ed13d5bedee0f76b3dff7c38382e860ba900feab2e"

V512_IMMUTABLE = {
    "g2b_mongo_ro_meta_io_v5_1_2.py": "a3553aa561f6ffff1171f0df1cac287d82804340e2b331543a3c0df46faa65a7",
    "g2b_mongo_ro_load_telemetry_v5_1_2.py": "6f652c9241caf5a0ef635947406725e7c7193aa21a6b2c39fe0e9d709317fdad",
    "probe_debug_v5_1_2.sh": "8eeaf556a8c3cd3779c5da9ff41291b0797f6e253fc54b5d4d10f8067d4d504e",
    "test_probe_load_telemetry_v5_1_2.py": "8f953392d207eeb46da287128fa8928b69c7de7eec98f8ced44260276eb35206",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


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
    out = scrubbed.encode("utf-8")
    if out and not out.endswith(b"\n"):
        out += b"\n"
    return out


class ImmutableArtifactsTests(unittest.TestCase):
    def test_v512_unchanged(self) -> None:
        for name, expected in V512_IMMUTABLE.items():
            self.assertEqual(sha256(HERE / name), expected, name)

    def test_fail_report_unchanged(self) -> None:
        self.assertEqual(sha256(FAIL_REPORT), FAIL_REPORT_SHA)


class ScrubV513UnitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = load_mod(V513_SCRUB, "_scrub_v513")
        cls.mod_v4 = load_mod(Path("/tmp/g2b_mongo_ro_scrub_v4.py"), "_scrub_v4_tmp")

    def test_bare_marker(self) -> None:
        out = scrub_bytes(self.mod, f"{MARKER}\n".encode())
        self.assertEqual(out, f"{MARKER}\n".encode())

    def test_double_quoted_marker_preserved(self) -> None:
        out = scrub_bytes(self.mod, f'"{MARKER}"\n'.encode())
        self.assertEqual(out, f"{MARKER}\n".encode())

    def test_single_quoted_marker_preserved(self) -> None:
        out = scrub_bytes(self.mod, f"'{MARKER}'\n".encode())
        self.assertEqual(out, f"{MARKER}\n".encode())

    def test_prefix_still_redacted(self) -> None:
        out = scrub_bytes(self.mod, f"> {MARKER}\n".encode())
        self.assertEqual(out, b"[REDACTED_LINE]\n")
        self.assertNotIn(MARKER.encode(), out)

    def test_ansi_still_redacted(self) -> None:
        out = scrub_bytes(self.mod, f"\x1b[0m{MARKER}\n".encode())
        self.assertEqual(out, b"[REDACTED_LINE]\n")

    def test_same_line_secret_no_leak_no_marker(self) -> None:
        raw = f'{MARKER} password={SECRET}\n'.encode()
        out = scrub_bytes(self.mod, raw)
        self.assertEqual(out, b"[REDACTED_LINE]\n")
        self.assertNotIn(SECRET.encode(), out)
        self.assertNotIn(MARKER.encode(), out)

    def test_quoted_marker_with_secret_no_leak(self) -> None:
        raw = f'"{MARKER}" password={SECRET}\n'.encode()
        out = scrub_bytes(self.mod, raw)
        self.assertEqual(out, b"[REDACTED_LINE]\n")
        self.assertNotIn(SECRET.encode(), out)
        self.assertNotIn(MARKER.encode(), out)

    def test_adjacent_secret_lines_keep_marker(self) -> None:
        raw = f"{SECRET}\n{MARKER}\n{SECRET}\n".encode()
        out = scrub_bytes(self.mod, raw)
        self.assertEqual(
            out, b"[REDACTED_LINE]\n" + f"{MARKER}\n".encode() + b"[REDACTED_LINE]\n"
        )
        self.assertNotIn(SECRET.encode(), out)

    def test_signature_28_quoted_frame_now_keeps_marker(self) -> None:
        raw = f'true\n"{MARKER}"\n!\n'.encode()
        self.assertEqual(len(raw), 28)
        out = scrub_bytes(self.mod, raw)
        self.assertIn(MARKER.encode(), out)
        self.assertNotIn(b'"', out)
        # v4 would drop marker
        out_v4 = scrub_bytes(self.mod_v4, raw)
        self.assertNotIn(MARKER.encode(), out_v4)
        self.assertEqual(out_v4, b"[REDACTED_LINE]\n[REDACTED_LINE]\n[REDACTED_LINE]\n")

    def test_crlf_spaces_tabs(self) -> None:
        self.assertEqual(scrub_bytes(self.mod, f"{MARKER}\r\n".encode()), f"{MARKER}\n".encode())
        self.assertEqual(scrub_bytes(self.mod, f"  \t{MARKER}\t  \n".encode()), f"{MARKER}\n".encode())

    def test_absent_empty_dup_stderr_stream_semantics(self) -> None:
        self.assertNotIn(MARKER.encode(), scrub_bytes(self.mod, b"other\n"))
        self.assertEqual(scrub_bytes(self.mod, b""), b"")
        self.assertEqual(
            scrub_bytes(self.mod, f"{MARKER}\n{MARKER}\n".encode()),
            f"{MARKER}\n{MARKER}\n".encode(),
        )


class TelemetryIntegrationV513(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tel_mod = load_mod(V512_TELE, "_tel_v512_for_v513")
        cls.scrub = load_mod(V513_SCRUB, "_scrub_v513_tele")

    def setUp(self) -> None:
        self.tel = self.tel_mod
        self._td = tempfile.TemporaryDirectory(prefix="g2b-v513-")
        self.out = Path(self._td.name) / "out"
        self.out.mkdir(mode=0o700)
        self.meta = self.out / "probe_debug_meta.txt"
        self.meta.write_bytes(b"")
        self.tel.ALLOWED_OUT_DIR = str(self.out)
        self.tel.ALLOWED_META = str(self.meta)

        def scrub_fn(raw: bytes) -> bytes:
            return scrub_bytes(self.scrub, raw)

        self.scrub_fn = scrub_fn

    def tearDown(self) -> None:
        self._td.cleanup()

    def test_quoted_28_signature_pass_gate(self) -> None:
        raw = f'true\n"{MARKER}"\n!\n'.encode()
        r = self.tel.evaluate_load_streams(
            rc=0,
            raw_stdout=raw,
            raw_stderr=b"",
            scrub_fn=self.scrub_fn,
            out_dir=str(self.out),
            meta_path=str(self.meta),
            persist_scrubbed=True,
        )
        self.assertEqual(r.verdict, "PASS_GATE")
        self.assertEqual(r.root_cause_class, "OK")
        self.assertEqual(r.load_marker_raw_stdout, "yes")
        self.assertEqual(r.load_marker_stdout, "yes")
        self.assertIn(MARKER, (self.out / "load_stdout.scrub").read_text(encoding="utf-8"))

    def test_same_line_secret_still_fail_class_b(self) -> None:
        raw = f"{MARKER} password={SECRET}\n".encode()
        r = self.tel.evaluate_load_streams(
            rc=0,
            raw_stdout=raw,
            raw_stderr=b"",
            scrub_fn=self.scrub_fn,
            out_dir=str(self.out),
            meta_path=str(self.meta),
            persist_scrubbed=True,
        )
        data = (self.out / "load_stdout.scrub").read_bytes()
        self.assertEqual(r.verdict, "FAIL_LOAD_MARKER")
        self.assertEqual(r.root_cause_class, "B")
        self.assertNotIn(SECRET.encode(), data)
        self.assertNotIn(MARKER.encode(), data)

    def test_prefix_frame_still_fail(self) -> None:
        raw = f"> {MARKER}\n".encode()
        r = self.tel.evaluate_load_streams(
            rc=0,
            raw_stdout=raw,
            raw_stderr=b"",
            scrub_fn=self.scrub_fn,
            out_dir=str(self.out),
            meta_path=str(self.meta),
            persist_scrubbed=True,
        )
        self.assertEqual(r.verdict, "FAIL_LOAD_MARKER")
        self.assertEqual(r.root_cause_class, "B")


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)
'''


def write_lf(path: Path, text: str) -> None:
    data = text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
    path.write_bytes(data)
    print(path.name, hashlib_sha(data), len(data))


def hashlib_sha(data: bytes) -> str:
    import hashlib

    return hashlib.sha256(data).hexdigest()


def main() -> int:
    write_lf(STAGING / "g2b_mongo_ro_scrub_v5_1_3.py", SCRUB)
    write_lf(STAGING / "test_scrub_telemetry_v5_1_3_synthetic.py", TEST)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
