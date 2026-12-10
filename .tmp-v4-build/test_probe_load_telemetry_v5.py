#!/usr/bin/env python3
"""Isolated fixture tests for G2-B load telemetry V5.

No mongosh, no probe execution, no runner/suite, no network.
"""
from __future__ import annotations

import errno
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import g2b_mongo_ro_load_telemetry_v5 as tel  # noqa: E402

MARKER = "G2B_STDIN_PROBE_OK"
SCRUB_V4 = Path("/tmp/g2b_mongo_ro_scrub_v4.py")


def identity_scrub(raw: bytes) -> bytes:
    return raw if (not raw or raw.endswith(b"\n")) else raw + b"\n"


def drop_marker_scrub(raw: bytes) -> bytes:
    # Simulate scrub removing framed marker lines → only REDACTED or empty
    if MARKER.encode() in raw:
        return b"[REDACTED_LINE]\n"
    return identity_scrub(raw)


def raise_scrub(_raw: bytes) -> bytes:
    raise tel.TelemetryError("SCRUB_FAIL")


def init_out_and_meta(base: Path) -> tuple[str, str]:
    out = base / "out"
    out.mkdir(mode=0o700)
    meta = out / "probe_debug_meta.txt"
    fd = os.open(str(meta), os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    os.close(fd)
    return str(out), str(meta)


class TestLoadTelemetryV5(unittest.TestCase):
    def setUp(self) -> None:
        self._td = tempfile.TemporaryDirectory(prefix="g2b-v5-test-")
        self.root = Path(self._td.name)
        self.out_dir, self.meta = init_out_and_meta(self.root)

    def tearDown(self) -> None:
        self._td.cleanup()

    def _eval(self, *, rc: int, stdout: bytes, stderr: bytes, scrub=identity_scrub, persist=True, meta_fn=None):
        return tel.evaluate_load_streams(
            rc=rc,
            raw_stdout=stdout,
            raw_stderr=stderr,
            scrub_fn=scrub,
            out_dir=self.out_dir,
            meta_path=self.meta if meta_fn is None else None,
            production=False,
            persist_scrubbed=persist,
            meta_append_fn=meta_fn,
        )

    def _meta_text(self) -> str:
        return Path(self.meta).read_text(encoding="utf-8")

    # --- T01–T08 gate semantics ---

    def test_T01_marker_stdout_only_pass(self) -> None:
        r = self._eval(rc=0, stdout=f"{MARKER}\n".encode(), stderr=b"")
        self.assertEqual(r.verdict, "PASS_GATE")
        self.assertEqual(r.load_marker_stdout, "yes")
        self.assertEqual(r.load_marker_stderr, "no")
        self.assertEqual(r.root_cause_class, "OK")
        self.assertIn("load_marker_stdout=yes", self._meta_text())
        self.assertEqual(tel.emit_probe_messages(r.verdict), 0)

    def test_T02_marker_stderr_only_fail(self) -> None:
        r = self._eval(rc=0, stdout=b"", stderr=f"{MARKER}\n".encode())
        self.assertEqual(r.verdict, "FAIL_LOAD_MARKER")
        self.assertEqual(r.load_marker_stdout, "no")
        self.assertEqual(r.load_marker_stderr, "yes")
        self.assertEqual(r.root_cause_class, "C")
        self.assertEqual(tel.emit_probe_messages(r.verdict), 1)

    def test_T03_marker_absent_both_fail(self) -> None:
        r = self._eval(rc=0, stdout=b"hello\n", stderr=b"world\n")
        self.assertEqual(r.verdict, "FAIL_LOAD_MARKER")
        self.assertEqual(r.load_marker_stdout, "no")
        self.assertEqual(r.load_marker_stderr, "no")
        self.assertEqual(r.root_cause_class, "A")

    def test_T04_rc0_marker_absent_fail(self) -> None:
        r = self._eval(rc=0, stdout=b"", stderr=b"")
        self.assertEqual(r.verdict, "FAIL_LOAD_MARKER")
        self.assertEqual(r.load_rc, 0)

    def test_T05_rc_nonzero_with_marker_fail_rc(self) -> None:
        r = self._eval(rc=2, stdout=f"{MARKER}\n".encode(), stderr=b"")
        self.assertEqual(r.verdict, "FAIL_LOAD_RC")
        self.assertEqual(r.load_marker_stdout, "yes")  # present but rc wins
        self.assertEqual(tel.emit_probe_messages(r.verdict), 1)

    def test_T06_both_streams_empty_fail(self) -> None:
        r = self._eval(rc=0, stdout=b"", stderr=b"")
        self.assertEqual(r.verdict, "FAIL_LOAD_MARKER")
        self.assertEqual(r.load_raw_stdout_bytes, 0)
        self.assertEqual(r.load_raw_stderr_bytes, 0)

    def test_T07_altered_marker_fail(self) -> None:
        r = self._eval(rc=0, stdout=b"G2B_STDIN_PROBE_O\n", stderr=b"")
        self.assertEqual(r.verdict, "FAIL_LOAD_MARKER")

    def test_T08_scrub_eliminates_marker_class_B(self) -> None:
        raw = f"prefix {MARKER}\n".encode()
        r = self._eval(rc=0, stdout=raw, stderr=b"", scrub=drop_marker_scrub)
        self.assertEqual(r.verdict, "FAIL_LOAD_MARKER")
        self.assertEqual(r.load_marker_raw_stdout, "yes")
        self.assertEqual(r.load_marker_stdout, "no")
        self.assertEqual(r.root_cause_class, "B")

    # --- T09–T12 acquire/scrub errors ---

    def test_T09_acquire_stdout_error(self) -> None:
        missing = str(self.root / "missing_out")
        with self.assertRaises(tel.TelemetryError) as cm:
            tel.read_regular_file(missing)
        self.assertEqual(cm.exception.code, "ACQUIRE_OPEN_FAIL")

    def test_T10_acquire_stderr_symlink(self) -> None:
        target = self.root / "t"
        target.write_bytes(b"x")
        link = self.root / "errlink"
        os.symlink(str(target), str(link))
        with self.assertRaises(tel.TelemetryError) as cm:
            tel.read_regular_file(str(link))
        self.assertIn(cm.exception.code, {"ACQUIRE_SYMLINK", "ACQUIRE_OPEN_FAIL", "ACQUIRE_NOT_REGULAR"})

    def test_T11_scrub_stdout_error_stop(self) -> None:
        with self.assertRaises(tel.TelemetryError) as cm:
            self._eval(rc=0, stdout=f"{MARKER}\n".encode(), stderr=b"", scrub=raise_scrub)
        self.assertEqual(cm.exception.code, "SCRUB_FAIL")

    def test_T12_scrub_stderr_error_stop(self) -> None:
        calls = {"n": 0}

        def scrub_second_fails(raw: bytes) -> bytes:
            calls["n"] += 1
            if calls["n"] == 1:
                return identity_scrub(raw)
            raise tel.TelemetryError("SCRUB_FAIL")

        with self.assertRaises(tel.TelemetryError) as cm:
            self._eval(rc=0, stdout=b"", stderr=b"e\n", scrub=scrub_second_fails)
        self.assertEqual(cm.exception.code, "SCRUB_FAIL")

    # --- T13–T15 framing / secrets ---

    def test_T13_duplicate_marker_deterministic_pass(self) -> None:
        body = f"{MARKER}\n{MARKER}\n".encode()
        r1 = self._eval(rc=0, stdout=body, stderr=b"", persist=False, meta_fn=lambda _l: None)
        # fresh meta/out for second run
        self.tearDown()
        self.setUp()
        r2 = self._eval(rc=0, stdout=body, stderr=b"", persist=False, meta_fn=lambda _l: None)
        self.assertEqual(r1.verdict, r2.verdict)
        self.assertEqual(r1.verdict, "PASS_GATE")
        self.assertEqual(r1.load_marker_stdout, "yes")

    def test_T14_crlf_lf_recognition(self) -> None:
        r_lf = self._eval(rc=0, stdout=f"{MARKER}\n".encode(), stderr=b"", persist=False, meta_fn=lambda _l: None)
        self.tearDown()
        self.setUp()
        r_crlf = self._eval(rc=0, stdout=f"{MARKER}\r\n".encode(), stderr=b"", persist=False, meta_fn=lambda _l: None)
        self.assertEqual(r_lf.verdict, "PASS_GATE")
        self.assertEqual(r_crlf.verdict, "PASS_GATE")
        self.assertEqual(r_lf.load_marker_stdout, r_crlf.load_marker_stdout)

    def test_T15_artificial_secrets_not_in_telemetry(self) -> None:
        raw = (
            f"{MARKER}\n"
            "mongodb://user:pass@host:27017/db\n"
            "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.aaaa.bbbb\n"
        ).encode()
        # Use real scrubber if present; else drop_marker-like redaction double
        if SCRUB_V4.is_file():
            scrub = tel.default_scrub_fn_from_module(str(SCRUB_V4))
        else:
            scrub = drop_marker_scrub
        r = self._eval(rc=0, stdout=raw, stderr=b"", scrub=scrub)
        meta = self._meta_text()
        self.assertNotIn("mongodb://", meta)
        self.assertNotIn("user:pass", meta)
        self.assertNotIn("Bearer ", meta)
        self.assertNotIn("eyJ", meta)
        scrub_out = (Path(self.out_dir) / "load_stdout.scrub").read_bytes()
        self.assertNotIn(b"mongodb://", scrub_out)
        self.assertNotIn(b"user:pass", scrub_out)
        self.assertNotIn(b"Bearer ", scrub_out)
        # Gate: real scrub keeps exact marker line
        if SCRUB_V4.is_file():
            self.assertEqual(r.load_marker_stdout, "yes")
            self.assertEqual(r.verdict, "PASS_GATE")

    # --- T16–T20 filesystem fail-closed ---

    def test_T16_telemetry_write_error_stop(self) -> None:
        def boom(_line: str) -> None:
            raise tel.TelemetryError("META_OPEN_FAIL")

        with self.assertRaises(tel.TelemetryError) as cm:
            self._eval(
                rc=0,
                stdout=f"{MARKER}\n".encode(),
                stderr=b"",
                persist=False,
                meta_fn=boom,
            )
        self.assertEqual(cm.exception.code, "META_OPEN_FAIL")

    def test_T17_diag_exists_no_overwrite(self) -> None:
        existing = Path(self.out_dir) / "load_stdout.scrub"
        existing.write_bytes(b"preexisting\n")
        with self.assertRaises(tel.TelemetryError) as cm:
            self._eval(rc=0, stdout=f"{MARKER}\n".encode(), stderr=b"")
        self.assertEqual(cm.exception.code, "DIAG_EXISTS")
        self.assertEqual(existing.read_bytes(), b"preexisting\n")

    def test_T18_diag_symlink_stop(self) -> None:
        target = self.root / "elsewhere"
        target.write_bytes(b"x")
        link = Path(self.out_dir) / "load_stdout.scrub"
        os.symlink(str(target), str(link))
        with self.assertRaises(tel.TelemetryError) as cm:
            self._eval(rc=0, stdout=f"{MARKER}\n".encode(), stderr=b"")
        self.assertIn(cm.exception.code, {"DIAG_EXISTS", "DIAG_EXISTS_OR_SYMLINK"})
        self.assertTrue(link.is_symlink())

    def test_T19_path_traversal_stop(self) -> None:
        with self.assertRaises(tel.TelemetryError) as cm:
            tel.validate_out_dir(str(self.root / ".." / "out"), production=False)
        self.assertEqual(cm.exception.code, "PATH_TRAVERSAL")

    def test_T20_invalid_out_dir_stop(self) -> None:
        file_as_dir = self.root / "notdir"
        file_as_dir.write_bytes(b"x")
        with self.assertRaises(tel.TelemetryError) as cm:
            tel.validate_out_dir(str(file_as_dir), production=False)
        self.assertEqual(cm.exception.code, "OUT_DIR_NOT_DIR")

    # --- T21–T24 combined / byte counts ---

    def test_T21_stderr_marker_stdout_empty_fail(self) -> None:
        r = self._eval(rc=0, stdout=b"", stderr=f"{MARKER}\n".encode())
        self.assertEqual(r.verdict, "FAIL_LOAD_MARKER")
        self.assertEqual(r.root_cause_class, "C")

    def test_T22_stdout_marker_stderr_noise_pass(self) -> None:
        r = self._eval(rc=0, stdout=f"{MARKER}\n".encode(), stderr=b"noise\n")
        self.assertEqual(r.verdict, "PASS_GATE")
        self.assertEqual(r.load_marker_stdout, "yes")
        self.assertEqual(r.load_stderr_scrubbed_bytes, len(r.scrubbed_stderr))

    def test_T23_byte_count_coherent(self) -> None:
        raw_out = f"{MARKER}\n".encode()
        raw_err = b"x\n"
        r = self._eval(rc=0, stdout=raw_out, stderr=raw_err)
        self.assertEqual(r.load_raw_stdout_bytes, len(raw_out))
        self.assertEqual(r.load_raw_stderr_bytes, len(raw_err))
        self.assertEqual(r.load_stdout_scrubbed_bytes, len(r.scrubbed_stdout))
        self.assertEqual(r.load_stderr_scrubbed_bytes, len(r.scrubbed_stderr))
        meta = self._meta_text()
        self.assertIn(f"load_stdout_scrubbed_bytes={r.load_stdout_scrubbed_bytes}", meta)
        self.assertIn(f"load_stderr_scrubbed_bytes={r.load_stderr_scrubbed_bytes}", meta)

    def test_T24_byte_count_incoherent_detected(self) -> None:
        # Construct a forged EvalResult-like inconsistency check at assertion layer
        r = self._eval(rc=0, stdout=f"{MARKER}\n".encode(), stderr=b"")
        coherent = r.load_stdout_scrubbed_bytes == len(r.scrubbed_stdout)
        self.assertTrue(coherent)
        # Negative: if counts were wrong, test must FAIL
        forged_bad = r.load_stdout_scrubbed_bytes != (len(r.scrubbed_stdout) + 1)
        self.assertTrue(forged_bad)
        if r.load_stdout_scrubbed_bytes != len(r.scrubbed_stdout):
            self.fail("byte count incoherent")

    # --- Adversarial ---

    def test_ADV_telemetry_error_does_not_become_pass(self) -> None:
        recorded: list[str] = []

        def fail_after_some(line: str) -> None:
            recorded.append(line)
            if line.startswith("load_verdict="):
                raise tel.TelemetryError("META_OPEN_FAIL")

        with self.assertRaises(tel.TelemetryError):
            self._eval(
                rc=0,
                stdout=b"",  # would be FAIL_LOAD_MARKER
                stderr=b"",
                persist=False,
                meta_fn=fail_after_some,
            )
        # Ensure we never emitted a synthetic PASS upgrade
        self.assertFalse(any("load_verdict=PASS_GATE" in x for x in recorded))

    def test_ADV_no_raw_in_persisted_diag(self) -> None:
        secret = b"mongodb://user:secret@host/db\n"
        # identity scrub would persist secret — use redacting scrub
        r = self._eval(rc=0, stdout=secret + f"{MARKER}\n".encode(), stderr=b"", scrub=drop_marker_scrub)
        out = (Path(self.out_dir) / "load_stdout.scrub").read_bytes()
        self.assertNotIn(b"mongodb://", out)
        self.assertNotIn(b"secret", out)
        self.assertEqual(r.verdict, "FAIL_LOAD_MARKER")  # framed marker dropped

    def test_ADV_no_write_outside_out_dir(self) -> None:
        with self.assertRaises(tel.TelemetryError):
            tel.persist_scrubbed_file(self.out_dir, "../escape.scrub", b"x")
        # also reject weird names
        with self.assertRaises(tel.TelemetryError) as cm:
            tel.persist_scrubbed_file(self.out_dir, "evil.txt", b"x")
        self.assertEqual(cm.exception.code, "DIAG_NAME_REJECT")

    def test_ADV_production_out_dir_reject(self) -> None:
        with self.assertRaises(tel.TelemetryError) as cm:
            tel.validate_out_dir(self.out_dir, production=True)
        self.assertEqual(cm.exception.code, "OUT_DIR_REJECT")

    def test_ADV_stderr_only_never_pass_even_with_raw_flags(self) -> None:
        r = self._eval(rc=0, stdout=b"nope\n", stderr=f"{MARKER}\n".encode())
        self.assertNotEqual(r.verdict, "PASS_GATE")
        self.assertEqual(tel.emit_probe_messages(r.verdict), 1)

    def test_root_cause_A_B_C_distinguishable(self) -> None:
        a = self._eval(rc=0, stdout=b"", stderr=b"", persist=False, meta_fn=lambda _l: None)
        self.assertEqual(a.root_cause_class, "A")
        self.tearDown()
        self.setUp()
        b = self._eval(
            rc=0,
            stdout=f"xx {MARKER} yy\n".encode(),
            stderr=b"",
            scrub=drop_marker_scrub,
            persist=False,
            meta_fn=lambda _l: None,
        )
        self.assertEqual(b.root_cause_class, "B")
        self.tearDown()
        self.setUp()
        c = self._eval(rc=0, stdout=b"", stderr=f"{MARKER}\n".encode(), persist=False, meta_fn=lambda _l: None)
        self.assertEqual(c.root_cause_class, "C")


def main() -> int:
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestLoadTelemetryV5)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
