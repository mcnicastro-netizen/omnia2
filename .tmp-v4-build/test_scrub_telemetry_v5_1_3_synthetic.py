#!/usr/bin/env python3
"""G2B-06 adversarial + regression suite for V5.1.3 (offline, no mongosh)."""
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
V513_SCRUB = HERE / "g2b_mongo_ro_scrub_v5_1_3.py"
V513_META = HERE / "g2b_mongo_ro_meta_io_v5_1_3.py"
V513_TELE = HERE / "g2b_mongo_ro_load_telemetry_v5_1_3.py"
V513_PROBE = HERE / "probe_debug_v5_1_3.sh"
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


def assert_redacted(test: unittest.TestCase, mod, raw: bytes) -> None:
    out = scrub_bytes(mod, raw)
    test.assertEqual(out, b"[REDACTED_LINE]\n")
    test.assertNotIn(MARKER.encode(), out)
    test.assertNotIn(SECRET.encode(), out)


class ImmutableArtifactsTests(unittest.TestCase):
    def test_v512_unchanged(self) -> None:
        for name, expected in V512_IMMUTABLE.items():
            self.assertEqual(sha256(HERE / name), expected, name)

    def test_fail_report_unchanged(self) -> None:
        self.assertEqual(sha256(FAIL_REPORT), FAIL_REPORT_SHA)

    def test_v513_package_present_lf(self) -> None:
        for p in (V513_SCRUB, V513_META, V513_TELE, V513_PROBE):
            data = p.read_bytes()
            self.assertFalse(p.is_symlink())
            self.assertNotIn(13, data, p.name)
            self.assertGreater(len(data), 100)


class ScrubV513UnitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = load_mod(V513_SCRUB, "_scrub_v513")
        cls.mod_v4 = load_mod(Path("/tmp/g2b_mongo_ro_scrub_v4.py"), "_scrub_v4_tmp")

    def test_bare_marker(self) -> None:
        self.assertEqual(scrub_bytes(self.mod, f"{MARKER}\n".encode()), f"{MARKER}\n".encode())

    def test_double_quoted_marker_preserved(self) -> None:
        self.assertEqual(scrub_bytes(self.mod, f'"{MARKER}"\n'.encode()), f"{MARKER}\n".encode())

    def test_single_quoted_marker_preserved(self) -> None:
        self.assertEqual(scrub_bytes(self.mod, f"'{MARKER}'\n".encode()), f"{MARKER}\n".encode())

    def test_quoted_with_outer_spaces(self) -> None:
        self.assertEqual(scrub_bytes(self.mod, f'  "{MARKER}"  \n'.encode()), f"{MARKER}\n".encode())

    def test_prefix_still_redacted(self) -> None:
        assert_redacted(self, self.mod, f"> {MARKER}\n".encode())

    def test_ansi_still_redacted(self) -> None:
        assert_redacted(self, self.mod, f"\x1b[0m{MARKER}\n".encode())

    def test_embedding_still_redacted(self) -> None:
        assert_redacted(self, self.mod, f"xx{MARKER}yy\n".encode())

    def test_same_line_secret_no_leak_no_marker(self) -> None:
        assert_redacted(self, self.mod, f"{MARKER} password={SECRET}\n".encode())

    def test_quoted_marker_with_secret_no_leak(self) -> None:
        assert_redacted(self, self.mod, f'"{MARKER}" password={SECRET}\n'.encode())

    def test_secret_before_quoted_marker(self) -> None:
        assert_redacted(self, self.mod, f'password={SECRET} "{MARKER}"\n'.encode())

    def test_nested_double_quotes_redacted(self) -> None:
        assert_redacted(self, self.mod, f'""{MARKER}""\n'.encode())

    def test_nested_mixed_quotes_redacted(self) -> None:
        assert_redacted(self, self.mod, f'"\'{MARKER}\'"\n'.encode())
        assert_redacted(self, self.mod, f"'\"{MARKER}\"'\n".encode())

    def test_mismatched_quotes_redacted(self) -> None:
        assert_redacted(self, self.mod, f'"{MARKER}\'\n'.encode())
        assert_redacted(self, self.mod, f"'{MARKER}\"\n".encode())

    def test_backslash_escape_redacted(self) -> None:
        assert_redacted(self, self.mod, f'"\\{MARKER}"\n'.encode())
        assert_redacted(self, self.mod, f'"{MARKER}\\n"\n'.encode())

    def test_unicode_smart_quotes_redacted(self) -> None:
        assert_redacted(self, self.mod, f"\u201c{MARKER}\u201d\n".encode())
        assert_redacted(self, self.mod, f"\u2018{MARKER}\u2019\n".encode())
        assert_redacted(self, self.mod, f"\uff02{MARKER}\uff02\n".encode())

    def test_inner_spaces_redacted(self) -> None:
        assert_redacted(self, self.mod, f'" {MARKER} "\n'.encode())
        assert_redacted(self, self.mod, f'"{MARKER} "\n'.encode())

    def test_zero_width_and_bom_redacted(self) -> None:
        assert_redacted(self, self.mod, f'"{MARKER}\u200b"\n'.encode())
        assert_redacted(self, self.mod, f"\ufeff{MARKER}\n".encode())
        assert_redacted(self, self.mod, f'"\ufeff{MARKER}"\n'.encode())

    def test_uri_secret_redacted(self) -> None:
        # URI alone redacted
        assert_redacted(self, self.mod, b"mongodb://u:p@host/db\n")
        # marker on separate line still kept; URI line redacted
        out = scrub_bytes(self.mod, f"mongodb://u:p@host/db\n{MARKER}\n".encode())
        self.assertEqual(out, b"[REDACTED_LINE]\n" + f"{MARKER}\n".encode())
        self.assertNotIn(b"mongodb://", out)
        # same-line URI + marker: redact all, no leak
        assert_redacted(self, self.mod, f"mongodb://u:p@host/db {MARKER}\n".encode())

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
        out_v4 = scrub_bytes(self.mod_v4, raw)
        self.assertNotIn(MARKER.encode(), out_v4)
        self.assertEqual(out_v4, b"[REDACTED_LINE]\n[REDACTED_LINE]\n[REDACTED_LINE]\n")

    def test_crlf_spaces_tabs(self) -> None:
        self.assertEqual(scrub_bytes(self.mod, f"{MARKER}\r\n".encode()), f"{MARKER}\n".encode())
        self.assertEqual(
            scrub_bytes(self.mod, f'"{MARKER}"\r\n'.encode()), f"{MARKER}\n".encode()
        )
        self.assertEqual(scrub_bytes(self.mod, f"  \t{MARKER}\t  \n".encode()), f"{MARKER}\n".encode())

    def test_newline_injection_splitlines(self) -> None:
        # Embedded LF creates separate lines; marker alone may pass, noise redacts.
        raw = f'pre\n"{MARKER}"\npassword={SECRET}\n'.encode()
        out = scrub_bytes(self.mod, raw)
        self.assertIn(MARKER.encode(), out)
        self.assertNotIn(SECRET.encode(), out)

    def test_absent_empty_dup(self) -> None:
        self.assertNotIn(MARKER.encode(), scrub_bytes(self.mod, b"other\n"))
        self.assertEqual(scrub_bytes(self.mod, b""), b"")
        self.assertEqual(
            scrub_bytes(self.mod, f"{MARKER}\n{MARKER}\n".encode()),
            f"{MARKER}\n{MARKER}\n".encode(),
        )

    def test_reject_unknown_mode_still_reject_noise(self) -> None:
        scrubbed, ok = self.mod.scrub_text("not-allowlisted\n", reject_unknown=True)
        self.assertFalse(ok)
        self.assertEqual(scrubbed, "")


class GateInvariantTests(unittest.TestCase):
    """Gate must remain: rc==0 AND marker in scrubbed stdout."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.tel = load_mod(V512_TELE, "_tel_gate_v512")
        cls.tel513 = load_mod(V513_TELE, "_tel_gate_v513")
        cls.scrub = load_mod(V513_SCRUB, "_scrub_gate")

    def _eval(self, tel_mod, raw_out: bytes, rc: int = 0):
        td = tempfile.TemporaryDirectory(prefix="g2b-gate-")
        self.addCleanup(td.cleanup)
        out = Path(td.name) / "out"
        out.mkdir(mode=0o700)
        meta = out / "probe_debug_meta.txt"
        meta.write_bytes(b"")
        tel_mod.ALLOWED_OUT_DIR = str(out)
        tel_mod.ALLOWED_META = str(meta)

        def scrub_fn(raw: bytes) -> bytes:
            return scrub_bytes(self.scrub, raw)

        return tel_mod.evaluate_load_streams(
            rc=rc,
            raw_stdout=raw_out,
            raw_stderr=b"",
            scrub_fn=scrub_fn,
            out_dir=str(out),
            meta_path=str(meta),
            persist_scrubbed=True,
        ), out

    def test_quoted_pass_gate_rc0(self) -> None:
        for tel in (self.tel, self.tel513):
            r, out = self._eval(tel, f'true\n"{MARKER}"\n!\n'.encode(), rc=0)
            self.assertEqual(r.verdict, "PASS_GATE")
            self.assertEqual(r.root_cause_class, "OK")
            self.assertIn(MARKER, (out / "load_stdout.scrub").read_text(encoding="utf-8"))

    def test_rc_nonzero_fail_even_with_marker(self) -> None:
        r, _ = self._eval(self.tel513, f'"{MARKER}"\n'.encode(), rc=1)
        self.assertEqual(r.verdict, "FAIL_LOAD_RC")

    def test_secret_line_fail_no_leak(self) -> None:
        r, out = self._eval(self.tel513, f'"{MARKER}" password={SECRET}\n'.encode())
        data = (out / "load_stdout.scrub").read_bytes()
        self.assertEqual(r.verdict, "FAIL_LOAD_MARKER")
        self.assertEqual(r.root_cause_class, "B")
        self.assertNotIn(SECRET.encode(), data)
        self.assertNotIn(MARKER.encode(), data)

    def test_prefix_fail(self) -> None:
        r, _ = self._eval(self.tel513, f"> {MARKER}\n".encode())
        self.assertEqual(r.verdict, "FAIL_LOAD_MARKER")
        self.assertEqual(r.root_cause_class, "B")


class PathLockV513Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.meta = load_mod(V513_META, "_meta_v513")
        cls.tel = load_mod(V513_TELE, "_tel_v513_lock")

    def test_allowed_paths(self) -> None:
        self.assertEqual(self.meta.ALLOWED_OUT_DIR, "/tmp/g2b-mongo-v5-1-3")
        self.assertEqual(self.tel.ALLOWED_OUT_DIR, "/tmp/g2b-mongo-v5-1-3")
        self.assertEqual(self.meta.ALLOWED_META_PATH, "/tmp/g2b-mongo-v5-1-3/probe_debug_meta.txt")
        self.assertEqual(self.tel.ALLOWED_META, "/tmp/g2b-mongo-v5-1-3/probe_debug_meta.txt")

    def test_reject_previous_generation_paths(self) -> None:
        with self.assertRaises(SystemExit):
            self.meta.reject_forbidden_targets("/tmp/g2b-mongo-v5-1-2")
        with self.assertRaises(self.tel.TelemetryError):
            self.tel.reject_v4_paths("/tmp/g2b-mongo-v5-1-2/x")

    def test_probe_script_path_lock(self) -> None:
        text = V513_PROBE.read_text(encoding="utf-8")
        self.assertIn("OUT_DIR=/tmp/g2b-mongo-v5-1-3", text)
        self.assertIn("SCRUB_PY_SRC=/tmp/g2b_mongo_ro_scrub_v5_1_3.py", text)
        self.assertIn("g2b_mongo_ro_meta_io_v5_1_3.py", text)
        self.assertIn("g2b_mongo_ro_load_telemetry_v5_1_3.py", text)
        self.assertNotIn("OUT_DIR=/tmp/g2b-mongo-v5-1-2", text)
        self.assertIn("V5_1_2_PATH_REJECT", text)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)
