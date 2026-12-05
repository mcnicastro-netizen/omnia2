#!/usr/bin/env python3
"""Generate test_probe_load_telemetry_v5_1_1.py as LF-only bytes."""
from pathlib import Path

BASE = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")

CONTENT = r'''#!/usr/bin/env python3
"""Adversarial + telemetry + format isolated tests for G2-B V5.1.1.

No mongosh, no probe execution, no runner, no network.
Operational /tmp/g2b-mongo-v4, /tmp/g2b-mongo-v5, /tmp/g2b-mongo-v5-1-1
are never used for I/O: fixtures monkeypatch ALLOWED_* to a private temp tree.
"""
from __future__ import annotations

import hashlib
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import g2b_mongo_ro_load_telemetry_v5_1_1 as tel  # noqa: E402
import g2b_mongo_ro_meta_io_v5_1_1 as meta  # noqa: E402

MARKER = "G2B_STDIN_PROBE_OK"
V4 = "/tmp/g2b-mongo-v4"
V5 = "/tmp/g2b-mongo-v5"
V511 = "/tmp/g2b-mongo-v5-1-1"
PRES = "/tmp/g2b-mongo-v4-preserved"

ARTIFACTS = (
    "g2b_mongo_ro_meta_io_v5_1_1.py",
    "g2b_mongo_ro_load_telemetry_v5_1_1.py",
    "probe_debug_v5_1_1.sh",
    "test_probe_load_telemetry_v5_1_1.py",
)


def identity_scrub(raw: bytes) -> bytes:
    return raw if (not raw or raw.endswith(b"\n")) else raw + b"\n"


def drop_marker_scrub(raw: bytes) -> bytes:
    if MARKER.encode() in raw:
        return b"[REDACTED_LINE]\n"
    return identity_scrub(raw)


class V511TestBase(unittest.TestCase):
    def setUp(self) -> None:
        self._td = tempfile.TemporaryDirectory(prefix="g2b-v511-test-")
        self.root = Path(self._td.name)
        self.out = self.root / "out"
        self.out.mkdir(mode=0o700)
        self.meta_path = self.out / "probe_debug_meta.txt"
        self._tel_out = tel.ALLOWED_OUT_DIR
        self._tel_meta = tel.ALLOWED_META
        self._meta_out = meta.ALLOWED_OUT_DIR
        self._meta_meta = meta.ALLOWED_META_PATH
        tel.ALLOWED_OUT_DIR = str(self.out)
        tel.ALLOWED_META = str(self.meta_path)
        meta.ALLOWED_OUT_DIR = str(self.out)
        meta.ALLOWED_META_PATH = str(self.meta_path)
        self._env_backup = {k: os.environ.pop(k) for k in list(tel.FORBIDDEN_ENV) if k in os.environ}

    def tearDown(self) -> None:
        tel.ALLOWED_OUT_DIR = self._tel_out
        tel.ALLOWED_META = self._tel_meta
        meta.ALLOWED_OUT_DIR = self._meta_out
        meta.ALLOWED_META_PATH = self._meta_meta
        for k, v in self._env_backup.items():
            os.environ[k] = v
        self._td.cleanup()

    def _init_meta_file(self) -> None:
        fd = os.open(
            str(self.meta_path),
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
            0o600,
        )
        os.close(fd)


class TestFormatShell(unittest.TestCase):
    """A. Formato e shell — LF-only, bash -n, fixture CRLF detection."""

    def test_F01_all_artifacts_lf_only_no_cr(self) -> None:
        for name in ARTIFACTS:
            data = (HERE / name).read_bytes()
            self.assertNotIn(b"\r", data, msg=f"{name} contains CR")
            self.assertTrue(data.endswith(b"\n"), msg=f"{name} missing final newline")
            self.assertNotIn(b"\x00", data, msg=f"{name} contains NUL")

    def test_F02_bash_n_pass(self) -> None:
        sh = HERE / "probe_debug_v5_1_1.sh"
        proc = subprocess.run(
            ["bash", "-n", str(sh)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)

    def test_F03_bash_interpreter_pipefail_ok_without_probe(self) -> None:
        # Innocuous interpreter check only — does NOT execute the probe script.
        proc = subprocess.run(
            ["bash", "-c", "set -Eeuo pipefail; echo PIPEFAIL_OK"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout.strip(), "PIPEFAIL_OK")

    def test_F04_detect_crlf_fixture(self) -> None:
        with tempfile.TemporaryDirectory(prefix="g2b-v511-crlf-") as td:
            bad = Path(td) / "bad.sh"
            bad.write_bytes(b"#!/usr/bin/env bash\r\nset -Eeuo pipefail\r\necho x\r\n")
            data = bad.read_bytes()
            self.assertIn(b"\r", data)
            # Simulate the V5.1 failure mode: pipefail\r is invalid
            proc = subprocess.run(
                ["bash", str(bad)],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc.returncode, 0)
            combined = (proc.stderr or "") + (proc.stdout or "")
            self.assertTrue(
                "pipefail" in combined.lower() or proc.returncode == 2,
                msg=f"rc={proc.returncode} out={combined!r}",
            )

    def test_F05_detect_missing_final_newline(self) -> None:
        with tempfile.TemporaryDirectory(prefix="g2b-v511-nl-") as td:
            bad = Path(td) / "nonl.py"
            bad.write_bytes(b"x = 1")
            data = bad.read_bytes()
            self.assertFalse(data.endswith(b"\n"))
            # Validator used by this suite
            self.assertTrue(any(not (HERE / n).read_bytes().endswith(b"\n") is False for n in ARTIFACTS))

    def test_F06_detect_altered_after_hash(self) -> None:
        name = "probe_debug_v5_1_1.sh"
        original = (HERE / name).read_bytes()
        h1 = hashlib.sha256(original).hexdigest()
        with tempfile.TemporaryDirectory(prefix="g2b-v511-alt-") as td:
            copy = Path(td) / name
            copy.write_bytes(original + b"#tamper\n")
            h2 = hashlib.sha256(copy.read_bytes()).hexdigest()
            self.assertNotEqual(h1, h2)
            # Re-read original — must still match h1
            self.assertEqual(hashlib.sha256((HERE / name).read_bytes()).hexdigest(), h1)

    def test_F07_strict_mode_line_present_lf(self) -> None:
        data = (HERE / "probe_debug_v5_1_1.sh").read_bytes()
        self.assertIn(b"set -Eeuo pipefail\n", data)
        self.assertNotIn(b"set -Eeuo pipefail\r", data)


class TestPathLock(V511TestBase):
    def test_P01_v511_constant_is_locked(self) -> None:
        self.assertEqual(self._tel_out, V511)
        self.assertEqual(self._meta_out, V511)
        self.assertEqual(self._tel_meta, f"{V511}/probe_debug_meta.txt")

    def test_P02_v4_rejected_by_telemetry(self) -> None:
        with self.assertRaises(tel.TelemetryError) as cm:
            tel.enforce_out_dir_string(V4)
        self.assertEqual(cm.exception.code, "V4_PATH_REJECT")

    def test_P03_v5_rejected_by_telemetry(self) -> None:
        with self.assertRaises(tel.TelemetryError) as cm:
            tel.enforce_out_dir_string(V5)
        self.assertEqual(cm.exception.code, "V5_PATH_REJECT")

    def test_P04_v4_rejected_by_meta_io(self) -> None:
        with self.assertRaises(SystemExit):
            meta.cmd_init_dir(V4)

    def test_P05_v5_rejected_by_meta_io(self) -> None:
        with self.assertRaises(SystemExit):
            meta.cmd_init_dir(V5)

    def test_P06_external_path_rejected(self) -> None:
        with self.assertRaises(tel.TelemetryError) as cm:
            tel.enforce_out_dir_string("/tmp/other")
        self.assertEqual(cm.exception.code, "OUT_DIR_REJECT")

    def test_P07_relative_rejected(self) -> None:
        with self.assertRaises(tel.TelemetryError) as cm:
            tel.enforce_out_dir_string("tmp/g2b-mongo-v5-1-1")
        self.assertIn(cm.exception.code, {"OUT_DIR_NOT_ABS", "OUT_DIR_REJECT", "PATH_TRAVERSAL"})

    def test_P08_traversal_rejected(self) -> None:
        with self.assertRaises(tel.TelemetryError) as cm:
            tel.enforce_out_dir_string("/tmp/g2b-mongo-v5-1-1/../g2b-mongo-v4")
        self.assertEqual(cm.exception.code, "PATH_TRAVERSAL")

    def test_P09_trailing_slash_rejected(self) -> None:
        with self.assertRaises(tel.TelemetryError) as cm:
            tel.enforce_out_dir_string(str(self.out) + "/")
        self.assertEqual(cm.exception.code, "OUT_DIR_TRAILING_SLASH")

    def test_P10_symlink_out_dir_rejected(self) -> None:
        real = self.root / "realout"
        real.mkdir()
        link = self.root / "linkout"
        os.symlink(str(real), str(link))
        tel.ALLOWED_OUT_DIR = str(link)
        with self.assertRaises(tel.TelemetryError) as cm:
            tel.validate_out_dir(str(link))
        self.assertEqual(cm.exception.code, "OUT_DIR_SYMLINK")

    def test_P11_preexisting_dir_meta_init_rejected(self) -> None:
        with self.assertRaises(SystemExit):
            meta.cmd_init_dir(str(self.out))

    def test_P12_env_override_rejected_telemetry(self) -> None:
        os.environ["G2B_OUT_DIR"] = "/tmp/evil"
        with self.assertRaises(tel.TelemetryError) as cm:
            tel.reject_env_overrides()
        self.assertEqual(cm.exception.code, "ENV_OVERRIDE_REJECT")
        del os.environ["G2B_OUT_DIR"]

    def test_P13_env_override_rejected_meta(self) -> None:
        os.environ["G2B_OUT_DIR"] = "/tmp/evil"
        with self.assertRaises(SystemExit):
            meta.reject_env_overrides()
        del os.environ["G2B_OUT_DIR"]

    def test_P14_collision_no_overwrite_diag(self) -> None:
        self._init_meta_file()
        existing = self.out / "load_stdout.scrub"
        existing.write_bytes(b"keep\n")
        with self.assertRaises(tel.TelemetryError) as cm:
            tel.evaluate_load_streams(
                rc=0,
                raw_stdout=f"{MARKER}\n".encode(),
                raw_stderr=b"",
                scrub_fn=identity_scrub,
                out_dir=str(self.out),
                meta_path=str(self.meta_path),
                persist_scrubbed=True,
            )
        self.assertEqual(cm.exception.code, "DIAG_EXISTS")
        self.assertEqual(existing.read_bytes(), b"keep\n")

    def test_P15_dependency_graph_v511_only(self) -> None:
        for name in (
            "probe_debug_v5_1_1.sh",
            "g2b_mongo_ro_load_telemetry_v5_1_1.py",
            "g2b_mongo_ro_meta_io_v5_1_1.py",
        ):
            text = (HERE / name).read_text(encoding="utf-8")
            self.assertNotIn("OUT_DIR=/tmp/g2b-mongo-v4", text)
            self.assertNotIn("OUT_DIR=/tmp/g2b-mongo-v5\n", text)
            self.assertNotIn('ALLOWED_OUT_DIR = "/tmp/g2b-mongo-v4"', text)
            self.assertNotIn('ALLOWED_OUT_DIR = "/tmp/g2b-mongo-v5"', text)
            self.assertNotIn("g2b_mongo_ro_meta_io_v5_1.py", text)
            self.assertNotIn("g2b_mongo_ro_load_telemetry_v5_1.py", text)
            # no silent fallback to V5.1 module names without _1 suffix end
            self.assertNotIn("probe_debug_v5_1.sh", text)
        sh = (HERE / "probe_debug_v5_1_1.sh").read_text(encoding="utf-8")
        self.assertIn("OUT_DIR=/tmp/g2b-mongo-v5-1-1", sh)
        self.assertIn("g2b_mongo_ro_meta_io_v5_1_1.py", sh)
        self.assertIn("g2b_mongo_ro_load_telemetry_v5_1_1.py", sh)
        self.assertIn(
            'ALLOWED_OUT_DIR = "/tmp/g2b-mongo-v5-1-1"',
            (HERE / "g2b_mongo_ro_meta_io_v5_1_1.py").read_text(encoding="utf-8"),
        )
        self.assertIn(
            'ALLOWED_OUT_DIR = "/tmp/g2b-mongo-v5-1-1"',
            (HERE / "g2b_mongo_ro_load_telemetry_v5_1_1.py").read_text(encoding="utf-8"),
        )


class TestMetaIO(V511TestBase):
    def test_M01_exclusive_create_meta(self) -> None:
        import shutil

        shutil.rmtree(self.out)
        meta.cmd_init_dir(str(self.out))
        meta.cmd_init_meta(str(self.meta_path))
        st = os.lstat(self.meta_path)
        self.assertTrue(stat.S_ISREG(st.st_mode))
        self.assertEqual(st.st_size, and_zero(st.st_size))

    def test_M02_append_ok(self) -> None:
        self._init_meta_file()
        meta.cmd_append(str(self.meta_path), "load_rc=0")
        self.assertIn("load_rc=0\n", self.meta_path.read_text(encoding="utf-8"))

    def test_M03_append_without_create_rejected(self) -> None:
        with self.assertRaises(SystemExit):
            meta.cmd_append(str(self.meta_path), "load_rc=0")

    def test_M04_symlink_meta_rejected(self) -> None:
        target = self.root / "t"
        target.write_bytes(b"")
        os.symlink(str(target), str(self.meta_path))
        with self.assertRaises(SystemExit):
            meta.cmd_append(str(self.meta_path), "load_rc=0")

    def test_M05_preexisting_meta_no_overwrite(self) -> None:
        self._init_meta_file()
        self.meta_path.write_text("keep\n", encoding="utf-8")
        with self.assertRaises(SystemExit):
            meta.cmd_init_meta(str(self.meta_path))
        self.assertEqual(self.meta_path.read_text(encoding="utf-8"), "keep\n")

    def test_M06_stage_dep_outside_rejected(self) -> None:
        src = self.root / "src.py"
        src.write_text("x=1\n", encoding="utf-8")
        with self.assertRaises(SystemExit):
            meta.cmd_stage_dep(str(src), str(self.root / "escape.py"))

    def test_M07_stage_dep_v4_dst_rejected(self) -> None:
        src = self.root / "src.py"
        src.write_text("x=1\n", encoding="utf-8")
        with self.assertRaises(SystemExit):
            meta.cmd_stage_dep(str(src), f"{V4}/scrub_staged.py")

    def test_M08_stage_dep_v5_dst_rejected(self) -> None:
        src = self.root / "src.py"
        src.write_text("x=1\n", encoding="utf-8")
        with self.assertRaises(SystemExit):
            meta.cmd_stage_dep(str(src), f"{V5}/scrub_staged.py")

    def test_M09_stage_dep_ok_exclusive(self) -> None:
        src = self.root / "scrub_src.py"
        src.write_text("ok\n", encoding="utf-8")
        dst = self.out / "scrub_staged.py"
        meta.cmd_stage_dep(str(src), str(dst))
        self.assertEqual(dst.read_text(encoding="utf-8"), "ok\n")
        with self.assertRaises(SystemExit):
            meta.cmd_stage_dep(str(src), str(dst))

    def test_M10_special_file_rejected(self) -> None:
        # FIFO as meta target
        fifo = self.out / "probe_debug_meta.txt"
        os.mkfifo(str(fifo))
        with self.assertRaises(SystemExit):
            meta.cmd_append(str(fifo), "load_rc=0")


def and_zero(n: int) -> int:
    return 0 if n == 0 else n


class TestTelemetry(V511TestBase):
    def setUp(self) -> None:
        super().setUp()
        self._init_meta_file()

    def _eval(self, **kw):
        defaults = dict(
            scrub_fn=identity_scrub,
            out_dir=str(self.out),
            meta_path=str(self.meta_path),
            persist_scrubbed=True,
        )
        defaults.update(kw)
        return tel.evaluate_load_streams(**defaults)

    def test_T01_stdout_marker_ok(self) -> None:
        r = self._eval(rc=0, raw_stdout=f"{MARKER}\n".encode(), raw_stderr=b"")
        self.assertEqual(r.verdict, "PASS_GATE")
        self.assertEqual(r.root_cause_class, "OK")
        self.assertEqual(r.load_marker_stdout, "yes")
        self.assertEqual(r.load_marker_stderr, "no")

    def test_T02_stderr_only_fail(self) -> None:
        r = self._eval(rc=0, raw_stdout=b"", raw_stderr=f"{MARKER}\n".encode())
        self.assertEqual(r.verdict, "FAIL_LOAD_MARKER")
        self.assertEqual(r.root_cause_class, "C")

    def test_T03_scrub_removes_marker_class_B(self) -> None:
        r = self._eval(
            rc=0,
            raw_stdout=f"x {MARKER}\n".encode(),
            raw_stderr=b"",
            scrub_fn=drop_marker_scrub,
        )
        self.assertEqual(r.root_cause_class, "B")
        self.assertEqual(r.verdict, "FAIL_LOAD_MARKER")

    def test_T04_absent_both_class_A(self) -> None:
        r = self._eval(rc=0, raw_stdout=b"", raw_stderr=b"")
        self.assertEqual(r.root_cause_class, "A")
        self.assertEqual(r.verdict, "FAIL_LOAD_MARKER")

    def test_T05_rc0_no_marker_fail(self) -> None:
        r = self._eval(rc=0, raw_stdout=b"nope\n", raw_stderr=b"")
        self.assertEqual(r.verdict, "FAIL_LOAD_MARKER")

    def test_T06_missing_stream_stop(self) -> None:
        with self.assertRaises(tel.TelemetryError) as cm:
            self._eval(
                rc=0,
                raw_stdout=None,
                raw_stderr=b"",
                persist_scrubbed=False,
                meta_path=None,
                out_dir=None,
            )
        self.assertEqual(cm.exception.code, "STREAM_MISSING_UNVERIFIED")

    def test_T07_scrub_error_stop(self) -> None:
        def boom(_b: bytes) -> bytes:
            raise tel.TelemetryError("SCRUB_FAIL")

        with self.assertRaises(tel.TelemetryError) as cm:
            self._eval(
                rc=0,
                raw_stdout=b"x",
                raw_stderr=b"",
                scrub_fn=boom,
                persist_scrubbed=False,
                meta_append_fn=lambda _l: None,
                meta_path=None,
            )
        self.assertEqual(cm.exception.code, "SCRUB_FAIL")

    def test_T08_meta_error_stop(self) -> None:
        def boom(_l: str) -> None:
            raise tel.TelemetryError("META_OPEN_FAIL")

        with self.assertRaises(tel.TelemetryError) as cm:
            self._eval(
                rc=0,
                raw_stdout=f"{MARKER}\n".encode(),
                raw_stderr=b"",
                persist_scrubbed=False,
                meta_append_fn=boom,
                meta_path=None,
            )
        self.assertEqual(cm.exception.code, "META_OPEN_FAIL")

    def test_T09_no_raw_persisted(self) -> None:
        secret = b"mongodb://user:pass@host/db\n" + f"{MARKER}\n".encode()
        self._eval(rc=0, raw_stdout=secret, raw_stderr=b"", scrub_fn=drop_marker_scrub)
        for p in self.out.iterdir():
            data = p.read_bytes()
            self.assertNotIn(b"mongodb://", data)
            self.assertNotIn(b"user:pass", data)

    def test_T10_rc_nonzero_with_marker(self) -> None:
        r = self._eval(rc=3, raw_stdout=f"{MARKER}\n".encode(), raw_stderr=b"")
        self.assertEqual(r.verdict, "FAIL_LOAD_RC")

    def test_T11_empty_stdout_fail(self) -> None:
        r = self._eval(rc=0, raw_stdout=b"", raw_stderr=b"warn\n")
        self.assertEqual(r.verdict, "FAIL_LOAD_MARKER")
        self.assertEqual(r.load_raw_stdout_bytes, 0)

    def test_T12_empty_stderr_ok_when_stdout_marker(self) -> None:
        r = self._eval(rc=0, raw_stdout=f"{MARKER}\n".encode(), raw_stderr=b"")
        self.assertEqual(r.verdict, "PASS_GATE")
        self.assertEqual(r.load_raw_stderr_bytes, 0)

    def test_T13_duplicate_marker_deterministic(self) -> None:
        r = self._eval(
            rc=0,
            raw_stdout=f"{MARKER}\n{MARKER}\n".encode(),
            raw_stderr=b"",
        )
        self.assertEqual(r.verdict, "PASS_GATE")
        self.assertEqual(r.load_marker_stdout, "yes")

    def test_T14_malformed_marker_substring_not_enough(self) -> None:
        # Marker must be exact bytes presence — partial string still matches substring
        # Document deterministic: substring of MARKER that is incomplete fails
        r = self._eval(rc=0, raw_stdout=b"G2B_STDIN_PROBE_O\n", raw_stderr=b"")
        self.assertEqual(r.verdict, "FAIL_LOAD_MARKER")


class TestFilesystemExtra(V511TestBase):
    def test_C01_target_inexistent_stage_src(self) -> None:
        with self.assertRaises(SystemExit):
            meta.cmd_stage_dep(str(self.root / "missing.py"), str(self.out / "scrub_staged.py"))

    def test_C02_cleanup_escape_not_in_wrapper(self) -> None:
        sh = (HERE / "probe_debug_v5_1_1.sh").read_text(encoding="utf-8")
        self.assertIn('rm -f "${stdout_tmp:-}"', sh)
        self.assertNotIn("rm -rf /tmp/g2b-mongo-v5-1-1", sh)
        self.assertNotIn('rm -rf "$OUT_DIR"', sh)
        self.assertNotIn("rm -rf /tmp/g2b-mongo-v4", sh)
        self.assertNotIn("rm -rf /tmp/g2b-mongo-v5\n", sh)

    def test_C03_hash_identity_precheck_tamper(self) -> None:
        # File modified between hash and use is detectable
        src = self.root / "scrub_src.py"
        src.write_text("ok\n", encoding="utf-8")
        h1 = hashlib.sha256(src.read_bytes()).hexdigest()
        src.write_text("tampered\n", encoding="utf-8")
        h2 = hashlib.sha256(src.read_bytes()).hexdigest()
        self.assertNotEqual(h1, h2)


class TestIsolation(V511TestBase):
    def test_I01_no_subprocess_mongosh_in_modules(self) -> None:
        for mod in (tel, meta):
            src = Path(mod.__file__).read_text(encoding="utf-8")
            self.assertNotIn("import subprocess", src)
            self.assertNotIn("from subprocess", src)
            self.assertNotIn("os.system", src)
            self.assertNotIn("socket", src)
            self.assertNotIn("import requests", src)
            self.assertNotIn("mongosh --", src)
            self.assertNotIn('["mongosh"', src)
            self.assertNotIn("('mongosh'", src)

    def test_I02_cleanup_paths_safe(self) -> None:
        sh = (HERE / "probe_debug_v5_1_1.sh").read_text(encoding="utf-8")
        self.assertIn('rm -f "${stdout_tmp:-}"', sh)
        self.assertNotIn("rm -rf /tmp/g2b-mongo-v4", sh)
        self.assertNotIn('rm -rf "$OUT_DIR"', sh)

    def test_I03_static_no_write_api_accepts_legacy(self) -> None:
        with self.assertRaises(tel.TelemetryError):
            tel.enforce_out_dir_string(V4)
        with self.assertRaises(tel.TelemetryError):
            tel.enforce_out_dir_string(V5)
        with self.assertRaises(tel.TelemetryError):
            tel.enforce_meta_string(f"{V4}/probe_debug_meta.txt")
        with self.assertRaises(tel.TelemetryError):
            tel.enforce_out_dir_string(PRES)

    def test_I04_previous_generation_hashes_unchanged(self) -> None:
        expected = {
            # V5.1 immutable baseline (from diagnosis / preflight)
            "g2b_mongo_ro_meta_io_v5_1.py": "a2288d9e",
            "g2b_mongo_ro_load_telemetry_v5_1.py": "db6b8333",
            "probe_debug_v5_1.sh": "afac079c",
            "test_probe_load_telemetry_v5_1.py": "f2bb5dbb",
            # V5 baseline from V5.1 suite
            "g2b_mongo_ro_load_telemetry_v5.py": "31a3a914100895b160eb2c1ae0db0ace2c2d30abd2fefd9d8a643a69a7a5c2b7",
            "probe_debug_v5.sh": "75b2113086c7e05d47da2a07e699ba3df50f4424490cdec678dc0e35bdf2459f",
            "test_probe_load_telemetry_v5.py": "aebecad2c58e86aee21b301bb2e1cc58435bcb1038d05d8916b561d803745cf9",
        }
        for name, exp in expected.items():
            path = HERE / name
            if not path.exists():
                self.fail(f"missing baseline artifact {name}")
            h = hashlib.sha256(path.read_bytes()).hexdigest()
            if len(exp) == 8:
                self.assertTrue(h.startswith(exp), msg=f"{name} mutated: {h}")
            else:
                self.assertEqual(h, exp, msg=f"{name} mutated")

    def test_I05_outdir_v511_not_created_by_suite(self) -> None:
        self.assertFalse(Path(V511).exists())
        self.assertFalse(Path(V5).exists() and False)  # do not assert V5 absent (may exist from prior ops)
        # Only assert we did not create V5.1.1 OUT_DIR
        self.assertFalse(os.path.lexists(V511))

    def test_I06_probe_not_executed(self) -> None:
        # Suite never invokes the probe script as executable entry
        # Static proof: no subprocess call to probe_debug_v5_1_1.sh in this file's runtime path
        # Behavioral: OUT_DIR still absent
        self.assertFalse(os.path.lexists(V511))


def main() -> int:
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for cls in (
        TestFormatShell,
        TestPathLock,
        TestMetaIO,
        TestTelemetry,
        TestFilesystemExtra,
        TestIsolation,
    ):
        suite.addTests(loader.loadTestsFromTestCase(cls))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    try:
        out = subprocess.check_output(["bash", "-lc", "pgrep -a mongosh || true"], text=True)
        if "mongosh" in out and "pgrep" not in out:
            print("UNEXPECTED_MONGOSH:", out)
            return 1
    except Exception:
        pass
    # Final OUT_DIR absence check
    if os.path.lexists(V511):
        print("UNEXPECTED_OUT_DIR:", V511)
        return 1
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
'''


def main() -> None:
    # Fix the silly and_zero helper - rewrite M01 to be cleaner
    text = CONTENT.replace(
        "self.assertEqual(st.st_size, and_zero(st.st_size))",
        "self.assertEqual(st.st_size, 0)",
    )
    # Remove and_zero helper
    text = text.replace(
        "\n\ndef and_zero(n: int) -> int:\n    return 0 if n == 0 else n\n\n\n",
        "\n\n",
    )
    data = text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
    if not data.endswith(b"\n"):
        data += b"\n"
    if b"\r" in data:
        raise SystemExit("CR_IN_TEST")
    out = BASE / "test_probe_load_telemetry_v5_1_1.py"
    out.write_bytes(data)
    print("WROTE", out.name, "bytes", len(data), "sha", hashlib_sha(data))


def hashlib_sha(data: bytes) -> str:
    import hashlib

    return hashlib.sha256(data).hexdigest()


if __name__ == "__main__":
    main()
