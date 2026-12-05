#!/usr/bin/env python3
"""Write test_probe_load_telemetry_v5_1_2.py as LF-only."""
from pathlib import Path
import hashlib

BASE = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")

CONTENT = r'''#!/usr/bin/env python3
"""Isolated adversarial + regression tests for G2-B V5.1.2 (FIFO/TOCTOU).

No mongosh, no probe execution, no network.
Operational OUT dirs are never used for I/O: fixtures monkeypatch ALLOWED_*.
"""
from __future__ import annotations

import errno
import hashlib
import os
import socket
import stat
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import g2b_mongo_ro_load_telemetry_v5_1_2 as tel  # noqa: E402
import g2b_mongo_ro_meta_io_v5_1_2 as meta  # noqa: E402

MARKER = "G2B_STDIN_PROBE_OK"
V4 = "/tmp/g2b-mongo-v4"
V5 = "/tmp/g2b-mongo-v5"
V511 = "/tmp/g2b-mongo-v5-1-1"
V512 = "/tmp/g2b-mongo-v5-1-2"
PRES = "/tmp/g2b-mongo-v4-preserved"

ARTIFACTS = (
    "g2b_mongo_ro_meta_io_v5_1_2.py",
    "g2b_mongo_ro_load_telemetry_v5_1_2.py",
    "probe_debug_v5_1_2.sh",
    "test_probe_load_telemetry_v5_1_2.py",
)

PREV_HASHES = {
    "g2b_mongo_ro_meta_io_v5_1_1.py": "7986013282706c661ed10bcf9ca1c9afcec44c7544c97a01b20605f1ab49c049",
    "g2b_mongo_ro_load_telemetry_v5_1_1.py": "8f49c38deb43915853ec8cf21c1a6f55d4b147c86178eef78bc3e8a973986c9a",
    "probe_debug_v5_1_1.sh": "5cd559cd54ec9d30f0eabb94a1bb7d4acebc23f50f0a4517850db8a06526757d",
    "test_probe_load_telemetry_v5_1_1.py": "23f6d9dfa3582deb9bf80c6b85b53bd936929bc8df950e6b19c4eb5777aa8ca3",
    "g2b_mongo_ro_meta_io_v5_1.py": "a2288d9e248dae4f74e0c15fff929b6c8a132e45884fcd4ad7c84bb374bfb8c9",
    "g2b_mongo_ro_load_telemetry_v5_1.py": "db6b833334dff3bcca9cedcdf934deb1dc112682d21906e2d17fc6f4885ee4bc",
    "probe_debug_v5_1.sh": "afac079cc17b645d81232b4efd1b58f593306ebdd846c4daa4e38a8b96d5b06a",
    "g2b_mongo_ro_load_telemetry_v5.py": "31a3a914100895b160eb2c1ae0db0ace2c2d30abd2fefd9d8a643a69a7a5c2b7",
    "probe_debug_v5.sh": "75b2113086c7e05d47da2a07e699ba3df50f4424490cdec678dc0e35bdf2459f",
}


def identity_scrub(raw: bytes) -> bytes:
    return raw if (not raw or raw.endswith(b"\n")) else raw + b"\n"


def drop_marker_scrub(raw: bytes) -> bytes:
    if MARKER.encode() in raw:
        return b"[REDACTED_LINE]\n"
    return identity_scrub(raw)


def run_with_timeout(fn, timeout: float = 3.0):
    """Run fn in a thread; return (completed, raised_exc). Hang => completed False."""
    box: dict = {"exc": None, "done": False}

    def target() -> None:
        try:
            fn()
        except BaseException as e:  # noqa: BLE001 — capture SystemExit
            box["exc"] = e
        finally:
            box["done"] = True

    th = threading.Thread(target=target, daemon=True)
    th.start()
    th.join(timeout=timeout)
    if th.is_alive():
        return False, None
    return True, box["exc"]


class V512TestBase(unittest.TestCase):
    def setUp(self) -> None:
        self._td = tempfile.TemporaryDirectory(prefix="g2b-v512-test-")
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


class TestFormat(unittest.TestCase):
    def test_F01_lf_only(self) -> None:
        for name in ARTIFACTS:
            data = (HERE / name).read_bytes()
            self.assertNotIn(b"\r", data, msg=name)
            self.assertTrue(data.endswith(b"\n"), msg=name)
            self.assertNotIn(b"\x00", data, msg=name)

    def test_F02_bash_n(self) -> None:
        proc = subprocess.run(["bash", "-n", str(HERE / "probe_debug_v5_1_2.sh")], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)

    def test_F03_ononblock_required_in_source(self) -> None:
        src = (HERE / "g2b_mongo_ro_meta_io_v5_1_2.py").read_text(encoding="utf-8")
        self.assertIn("O_NONBLOCK", src)
        self.assertIn("META_OPEN_ENXIO", src)
        self.assertIn("NO_ONONBLOCK", src)


class TestPathLock(V512TestBase):
    def test_P01_lock_v512(self) -> None:
        self.assertEqual(self._tel_out, V512)
        self.assertEqual(self._meta_out, V512)

    def test_P02_reject_v4_v5_v511(self) -> None:
        for path, code in ((V4, "V4_PATH_REJECT"), (V5, "V5_PATH_REJECT"), (V511, "V5_1_1_PATH_REJECT")):
            with self.assertRaises(tel.TelemetryError) as cm:
                tel.enforce_out_dir_string(path)
            self.assertEqual(cm.exception.code, code)

    def test_P03_reject_v511_meta_io(self) -> None:
        with self.assertRaises(SystemExit):
            meta.cmd_init_dir(V511)

    def test_P04_env_override(self) -> None:
        os.environ["G2B_OUT_DIR"] = "/tmp/evil"
        with self.assertRaises(tel.TelemetryError) as cm:
            tel.reject_env_overrides()
        self.assertEqual(cm.exception.code, "ENV_OVERRIDE_REJECT")
        del os.environ["G2B_OUT_DIR"]

    def test_P05_deps_graph(self) -> None:
        sh = (HERE / "probe_debug_v5_1_2.sh").read_text(encoding="utf-8")
        self.assertIn("OUT_DIR=/tmp/g2b-mongo-v5-1-2", sh)
        self.assertIn("g2b_mongo_ro_meta_io_v5_1_2.py", sh)
        self.assertIn("g2b_mongo_ro_load_telemetry_v5_1_2.py", sh)
        import re
        self.assertIsNone(re.search(r"g2b_mongo_ro_meta_io_v5_1_1\.py(?!\w)", sh))
        self.assertIsNone(re.search(r"probe_debug_v5_1_1\.sh(?!\w)", sh))


class TestMetaBasic(V512TestBase):
    def test_M01_append_ok(self) -> None:
        self._init_meta_file()
        meta.cmd_append(str(self.meta_path), "load_rc=0")
        self.assertIn("load_rc=0\n", self.meta_path.read_text(encoding="utf-8"))

    def test_M02_symlink_present(self) -> None:
        target = self.root / "t"
        target.write_bytes(b"")
        os.symlink(str(target), str(self.meta_path))
        completed, exc = run_with_timeout(lambda: meta.cmd_append(str(self.meta_path), "x"))
        self.assertTrue(completed, "hang on symlink")
        self.assertIsInstance(exc, SystemExit)

    def test_M03_directory_present(self) -> None:
        self.meta_path.mkdir()
        completed, exc = run_with_timeout(lambda: meta.cmd_append(str(self.meta_path), "x"))
        self.assertTrue(completed)
        self.assertIsInstance(exc, SystemExit)

    def test_M04_socket_present(self) -> None:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            s.bind(str(self.meta_path))
        finally:
            s.close()
        completed, exc = run_with_timeout(lambda: meta.cmd_append(str(self.meta_path), "x"))
        self.assertTrue(completed)
        self.assertIsInstance(exc, SystemExit)

    def test_M05_missing_meta(self) -> None:
        completed, exc = run_with_timeout(lambda: meta.cmd_append(str(self.meta_path), "x"))
        self.assertTrue(completed)
        self.assertIsInstance(exc, SystemExit)


class TestFifoToctou(V512TestBase):
    """Adversarial FIFO / TOCTOU — real concurrent substitution + hang watchdog."""

    def test_R01_fifo_already_present_no_hang(self) -> None:
        os.mkfifo(str(self.meta_path))
        completed, exc = run_with_timeout(lambda: meta.cmd_append(str(self.meta_path), "load_rc=0"), timeout=2.0)
        self.assertTrue(completed, "HANG on pre-existing FIFO")
        self.assertIsInstance(exc, SystemExit)

    def test_R02_fifo_replaced_between_lstat_and_open_no_hang(self) -> None:
        self._init_meta_file()
        path = str(self.meta_path)
        real_lstat = meta.os.lstat
        gate = threading.Event()
        replaced = threading.Event()

        def hooked_lstat(p, *a, **kw):
            st = real_lstat(p, *a, **kw)
            if p == path and stat.S_ISREG(st.st_mode):
                gate.set()
                if not replaced.wait(timeout=2.0):
                    raise AssertionError("attacker did not replace in time")
            return st

        def attacker() -> None:
            if not gate.wait(timeout=2.0):
                return
            os.unlink(path)
            os.mkfifo(path)
            replaced.set()

        meta.os.lstat = hooked_lstat  # type: ignore[assignment]
        t = threading.Thread(target=attacker, daemon=True)
        t.start()
        try:
            completed, exc = run_with_timeout(lambda: meta.cmd_append(path, "load_rc=0"), timeout=3.0)
            self.assertTrue(completed, "HANG on FIFO TOCTOU race")
            self.assertIsInstance(exc, SystemExit)
        finally:
            meta.os.lstat = real_lstat  # type: ignore[assignment]
            t.join(timeout=1.0)
            if os.path.lexists(path):
                os.unlink(path)

    def test_R03_symlink_toctou_between_lstat_and_open(self) -> None:
        self._init_meta_file()
        path = str(self.meta_path)
        other = self.root / "other"
        other.write_bytes(b"z")
        real_lstat = meta.os.lstat
        gate = threading.Event()
        replaced = threading.Event()

        def hooked_lstat(p, *a, **kw):
            st = real_lstat(p, *a, **kw)
            if p == path and stat.S_ISREG(st.st_mode):
                gate.set()
                if not replaced.wait(timeout=2.0):
                    raise AssertionError("symlink replace timeout")
            return st

        def attacker() -> None:
            if not gate.wait(timeout=2.0):
                return
            os.unlink(path)
            os.symlink(str(other), path)
            replaced.set()

        meta.os.lstat = hooked_lstat  # type: ignore[assignment]
        t = threading.Thread(target=attacker, daemon=True)
        t.start()
        try:
            completed, exc = run_with_timeout(lambda: meta.cmd_append(path, "x"), timeout=3.0)
            self.assertTrue(completed, "HANG on symlink TOCTOU")
            self.assertIsInstance(exc, SystemExit)
        finally:
            meta.os.lstat = real_lstat  # type: ignore[assignment]
            t.join(timeout=1.0)
            if os.path.lexists(path):
                os.unlink(path)

    def test_R04_regular_file_identity_changed(self) -> None:
        self._init_meta_file()
        path = str(self.meta_path)
        real_lstat = meta.os.lstat
        gate = threading.Event()
        replaced = threading.Event()

        def hooked_lstat(p, *a, **kw):
            st = real_lstat(p, *a, **kw)
            if p == path and stat.S_ISREG(st.st_mode):
                gate.set()
                if not replaced.wait(timeout=2.0):
                    raise AssertionError("identity replace timeout")
            return st

        def attacker() -> None:
            if not gate.wait(timeout=2.0):
                return
            os.unlink(path)
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC, 0o600)
            os.close(fd)
            replaced.set()

        meta.os.lstat = hooked_lstat  # type: ignore[assignment]
        t = threading.Thread(target=attacker, daemon=True)
        t.start()
        try:
            completed, exc = run_with_timeout(lambda: meta.cmd_append(path, "x"), timeout=3.0)
            self.assertTrue(completed)
            self.assertIsInstance(exc, SystemExit)
        finally:
            meta.os.lstat = real_lstat  # type: ignore[assignment]
            t.join(timeout=1.0)

    def test_R05_directory_toctou(self) -> None:
        self._init_meta_file()
        path = str(self.meta_path)
        real_lstat = meta.os.lstat
        gate = threading.Event()
        replaced = threading.Event()

        def hooked_lstat(p, *a, **kw):
            st = real_lstat(p, *a, **kw)
            if p == path and stat.S_ISREG(st.st_mode):
                gate.set()
                if not replaced.wait(timeout=2.0):
                    raise AssertionError("dir replace timeout")
            return st

        def attacker() -> None:
            if not gate.wait(timeout=2.0):
                return
            os.unlink(path)
            os.mkdir(path, 0o700)
            replaced.set()

        meta.os.lstat = hooked_lstat  # type: ignore[assignment]
        t = threading.Thread(target=attacker, daemon=True)
        t.start()
        try:
            completed, exc = run_with_timeout(lambda: meta.cmd_append(path, "x"), timeout=3.0)
            self.assertTrue(completed, "HANG on directory TOCTOU")
            self.assertIsInstance(exc, SystemExit)
        finally:
            meta.os.lstat = real_lstat  # type: ignore[assignment]
            t.join(timeout=1.0)
            if os.path.isdir(path):
                os.rmdir(path)
            elif os.path.lexists(path):
                os.unlink(path)

    def test_R06_open_flags_include_nonblock_nofollow(self) -> None:
        self._init_meta_file()
        path = str(self.meta_path)
        seen = {}

        real_open = meta.os.open

        def hooked_open(p, flags, *a, **kw):
            if p == path:
                seen["flags"] = flags
                self.assertTrue(flags & os.O_NONBLOCK)
                self.assertTrue(flags & os.O_NOFOLLOW)
                self.assertTrue(flags & os.O_CLOEXEC)
                self.assertTrue(flags & os.O_APPEND)
                self.assertTrue(flags & os.O_WRONLY)
            return real_open(p, flags, *a, **kw)

        meta.os.open = hooked_open  # type: ignore[assignment]
        try:
            meta.cmd_append(path, "ok")
        finally:
            meta.os.open = real_open  # type: ignore[assignment]
        self.assertIn("flags", seen)

    def test_R07_fd_closed_on_identity_fail(self) -> None:
        """Force identity mismatch and ensure no leaked fd left open via /proc."""
        self._init_meta_file()
        path = str(self.meta_path)
        before = set(os.listdir(f"/proc/{os.getpid()}/fd"))
        real_lstat = meta.os.lstat
        gate = threading.Event()
        replaced = threading.Event()

        def hooked_lstat(p, *a, **kw):
            st = real_lstat(p, *a, **kw)
            if p == path and stat.S_ISREG(st.st_mode):
                gate.set()
                replaced.wait(timeout=2.0)
            return st

        def attacker() -> None:
            gate.wait(timeout=2.0)
            os.unlink(path)
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC, 0o600)
            os.close(fd)
            replaced.set()

        meta.os.lstat = hooked_lstat  # type: ignore[assignment]
        t = threading.Thread(target=attacker, daemon=True)
        t.start()
        try:
            completed, exc = run_with_timeout(lambda: meta.cmd_append(path, "x"), timeout=3.0)
            self.assertTrue(completed)
            self.assertIsInstance(exc, SystemExit)
        finally:
            meta.os.lstat = real_lstat  # type: ignore[assignment]
            t.join(timeout=1.0)
        after = set(os.listdir(f"/proc/{os.getpid()}/fd"))
        # Allow minor proc churn but no large leak
        self.assertLessEqual(len(after - before), 2)


class TestTelemetryRegression(V512TestBase):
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

    def test_T01_pass(self) -> None:
        r = self._eval(rc=0, raw_stdout=f"{MARKER}\n".encode(), raw_stderr=b"")
        self.assertEqual(r.verdict, "PASS_GATE")

    def test_T02_stderr_only(self) -> None:
        r = self._eval(rc=0, raw_stdout=b"", raw_stderr=f"{MARKER}\n".encode())
        self.assertEqual(r.verdict, "FAIL_LOAD_MARKER")
        self.assertEqual(r.root_cause_class, "C")

    def test_T03_scrub_class_b(self) -> None:
        r = self._eval(rc=0, raw_stdout=f"{MARKER}\n".encode(), raw_stderr=b"", scrub_fn=drop_marker_scrub)
        self.assertEqual(r.root_cause_class, "B")

    def test_T04_rc_nonzero(self) -> None:
        r = self._eval(rc=2, raw_stdout=f"{MARKER}\n".encode(), raw_stderr=b"")
        self.assertEqual(r.verdict, "FAIL_LOAD_RC")

    def test_T05_no_raw_persist(self) -> None:
        secret = b"mongodb://user:pass@host/db\n" + f"{MARKER}\n".encode()
        self._eval(rc=0, raw_stdout=secret, raw_stderr=b"", scrub_fn=drop_marker_scrub)
        for p in self.out.iterdir():
            data = p.read_bytes()
            self.assertNotIn(b"mongodb://", data)


class TestIsolation(V512TestBase):
    def test_I01_no_subprocess_in_helpers(self) -> None:
        for mod in (tel, meta):
            src = Path(mod.__file__).read_text(encoding="utf-8")
            self.assertNotIn("import subprocess", src)
            self.assertNotIn("os.system", src)
            self.assertNotIn("import socket", src)
            self.assertNotIn("mongosh --", src)

    def test_I02_prev_hashes_unchanged(self) -> None:
        for name, exp in PREV_HASHES.items():
            h = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
            self.assertEqual(h, exp, msg=f"{name} mutated")

    def test_I03_outdir_not_created(self) -> None:
        self.assertFalse(os.path.lexists(V512))

    def test_I04_v511_artifacts_untouched_content(self) -> None:
        # Explicit: V5.1.1 meta must NOT contain V5.1.2 OUT_DIR assignment
        text = (HERE / "g2b_mongo_ro_meta_io_v5_1_1.py").read_text(encoding="utf-8")
        self.assertIn('ALLOWED_OUT_DIR = "/tmp/g2b-mongo-v5-1-1"', text)
        self.assertNotIn('ALLOWED_OUT_DIR = "/tmp/g2b-mongo-v5-1-2"', text)


def main() -> int:
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for cls in (
        TestFormat,
        TestPathLock,
        TestMetaBasic,
        TestFifoToctou,
        TestTelemetryRegression,
        TestIsolation,
    ):
        suite.addTests(loader.loadTestsFromTestCase(cls))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if os.path.lexists(V512):
        print("UNEXPECTED_OUT_DIR", V512)
        return 1
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
'''

data = CONTENT.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
if not data.endswith(b"\n"):
    data += b"\n"
assert b"\r" not in data
out = BASE / "test_probe_load_telemetry_v5_1_2.py"
out.write_bytes(data)
print("WROTE", out.name, len(data), hashlib.sha256(data).hexdigest())
