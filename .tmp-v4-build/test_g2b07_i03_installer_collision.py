#!/usr/bin/env python3
"""G2B-07: structural I03 resolution, installer adversarial tests, collision checks.

Does NOT modify V5.1.2 artifacts. Does NOT delete /tmp/g2b-mongo-v5-1-2.
No mongosh / probe execution.
"""
from __future__ import annotations

import hashlib
import importlib.util
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
V512_OUT = "/tmp/g2b-mongo-v5-1-2"
V513_OUT = "/tmp/g2b-mongo-v5-1-3"
INSTALLER = HERE / "_install_v5_1_3_exclusive.py"
V512_TEST = HERE / "test_probe_load_telemetry_v5_1_2.py"
V513_SUITE = HERE / "test_scrub_telemetry_v5_1_3_synthetic.py"

V512_IMMUTABLE = {
    "g2b_mongo_ro_meta_io_v5_1_2.py": "a3553aa561f6ffff1171f0df1cac287d82804340e2b331543a3c0df46faa65a7",
    "g2b_mongo_ro_load_telemetry_v5_1_2.py": "6f652c9241caf5a0ef635947406725e7c7193aa21a6b2c39fe0e9d709317fdad",
    "probe_debug_v5_1_2.sh": "8eeaf556a8c3cd3779c5da9ff41291b0797f6e253fc54b5d4d10f8067d4d504e",
    "test_probe_load_telemetry_v5_1_2.py": "8f953392d207eeb46da287128fa8928b69c7de7eec98f8ced44260276eb35206",
}
FAIL_SHA = "b342a83dc233a81f8cc7a1ed13d5bedee0f76b3dff7c38382e860ba900feab2e"

INSTALL_TARGETS = [
    "/tmp/g2b_mongo_ro_scrub_v5_1_3.py",
    "/tmp/g2b_mongo_ro_meta_io_v5_1_3.py",
    "/tmp/g2b_mongo_ro_load_telemetry_v5_1_3.py",
    "/tmp/probe_debug_v5_1_3.sh",
]


def sha256(path: Path | str) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def fingerprint_tree(root: str) -> dict[str, tuple[int, int, int, str]]:
    """Map relative path -> (mode, size, mtime_ns, sha_or_DIR)."""
    out: dict[str, tuple[int, int, int, str]] = {}
    if not os.path.lexists(root):
        return out
    st = os.lstat(root)
    out[""] = (st.st_mode, st.st_size, getattr(st, "st_mtime_ns", int(st.st_mtime * 1e9)), "DIR")
    for dirpath, dirnames, filenames in os.walk(root):
        # skip pycache noise variability by including it deterministically
        for name in sorted(dirnames) + sorted(filenames):
            p = os.path.join(dirpath, name)
            rel = os.path.relpath(p, root)
            st = os.lstat(p)
            if stat.S_ISLNK(st.st_mode):
                digest = "LINK:" + os.readlink(p)
            elif stat.S_ISREG(st.st_mode):
                digest = sha256(p)
            elif stat.S_ISDIR(st.st_mode):
                digest = "DIR"
            else:
                digest = f"SPECIAL:{st.st_mode}"
            out[rel] = (
                st.st_mode,
                st.st_size,
                getattr(st, "st_mtime_ns", int(st.st_mtime * 1e9)),
                digest,
            )
    return out


def content_fingerprint(fp: dict[str, tuple[int, int, int, str]]) -> dict[str, str]:
    """Ignore mtime; keep mode/size/digest for stability check."""
    return {k: f"{v[0]}:{v[1]}:{v[3]}" for k, v in fp.items()}


class ImmutablePreservation(unittest.TestCase):
    def test_v512_and_fail_unchanged(self) -> None:
        for name, exp in V512_IMMUTABLE.items():
            self.assertEqual(sha256(HERE / name), exp, name)
        self.assertEqual(sha256(HERE / "REPORT-G2B-V5-1-2-SINGLE-PROBE-EXECUTION.md"), FAIL_SHA)

    def test_historical_outdir_must_exist_and_not_be_deleted_by_us(self) -> None:
        # G2B-07 requirement: evidence preserved. Suite must tolerate presence.
        self.assertTrue(os.path.lexists(V512_OUT), "historical V5.1.2 OUT_DIR missing unexpectedly")
        self.assertFalse(os.path.islink(V512_OUT))


class I03StructuralResolution(unittest.TestCase):
    """I03 original intent: unit suite must not create/mutate operational OUT_DIR.

    Absolute absence is the *pre-probe* form of that check. After an authorized
    probe, the structural equivalent is: fingerprint stability across the suite.
    V5.1.2 test file remains immutable; this runner supplies isolation.
    """

    def test_diagnose_i03_code_contract(self) -> None:
        src = V512_TEST.read_text(encoding="utf-8")
        self.assertIn("def test_I03_outdir_not_created", src)
        self.assertIn("self.assertFalse(os.path.lexists(V512))", src)
        self.assertIn('V512 = "/tmp/g2b-mongo-v5-1-2"', src)
        # main also fails closed if OUT exists — same conflation
        self.assertIn("UNEXPECTED_OUT_DIR", src)

    def test_v512_suite_does_not_mutate_historical_outdir(self) -> None:
        before = content_fingerprint(fingerprint_tree(V512_OUT))
        self.assertTrue(before, "expected historical OUT_DIR content")

        # Load and run V5.1.2 tests excluding absolute-absence I03 and using
        # TextTestRunner (not module main, which exits 1 solely because OUT exists).
        spec = importlib.util.spec_from_file_location("v512_suite_g2b07", V512_TEST)
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        sys.modules["v512_suite_g2b07"] = mod
        spec.loader.exec_module(mod)

        loader = unittest.TestLoader()
        suite = unittest.TestSuite()
        for cls_name in (
            "TestFormat",
            "TestPathLock",
            "TestMetaBasic",
            "TestFifoToctou",
            "TestTelemetryRegression",
            "TestIsolation",
        ):
            cls = getattr(mod, cls_name)
            for test in loader.loadTestsFromTestCase(cls):
                # Skip absolute-absence form; replaced by fingerprint check below.
                if test.id().endswith("test_I03_outdir_not_created"):
                    continue
                suite.addTest(test)

        result = unittest.TextTestRunner(verbosity=1, stream=open(os.devnull, "w")).run(suite)
        self.assertTrue(result.wasSuccessful(), f"V5.1.2 logical suite failed: {result.failures} {result.errors}")
        self.assertEqual(result.testsRun, 28)  # 29 - 1 skipped I03 absolute form

        after = content_fingerprint(fingerprint_tree(V512_OUT))
        self.assertEqual(before, after, "V5.1.2 suite mutated historical OUT_DIR evidence")

    def test_i03_replacement_stop_semantics_for_preexisting_dest(self) -> None:
        # Structural security expectation retained: pre-existing dest => STOP.
        # Exercised on installer against a temp collision path via subprocess env
        # is not available; use direct DEST_EXISTS by creating a decoy target name
        # under a disposable path is hard because installer uses fixed /tmp paths.
        # Instead verify installer source encodes STOP:DEST_EXISTS / OUT_DIR_EXISTS
        # and unit-test via importing after patching ITEMS is done in InstallerTests.
        text = INSTALLER.read_text(encoding="utf-8")
        self.assertIn("STOP:DEST_EXISTS", text)
        self.assertIn("STOP:OUT_DIR_EXISTS", text)
        self.assertIn('OUT_DIR = "/tmp/g2b-mongo-v5-1-3"', text)
        # Must NOT refuse install merely because historical V5.1.2 OUT exists
        self.assertNotIn('lexists("/tmp/g2b-mongo-v5-1-2")', text)


class InstallerAdversarial(unittest.TestCase):
    def setUp(self) -> None:
        self._created: list[str] = []

    def tearDown(self) -> None:
        # Only remove decoys we created for negative tests — never V512 OUT / helpers.
        for p in self._created:
            if p.startswith("/tmp/g2b-mongo-v5-1-2"):
                continue
            if "v5_1_2" in p:
                continue
            try:
                if os.path.isdir(p) and not os.path.islink(p):
                    shutil.rmtree(p)
                elif os.path.lexists(p):
                    os.unlink(p)
            except OSError:
                pass

    def _run_installer(self) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(INSTALLER)],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_installer_lf_and_hashes_in_source(self) -> None:
        data = INSTALLER.read_bytes()
        self.assertNotIn(13, data)
        text = data.decode()
        for h in (
            "6c17ff21d54ff65cbfc98287ba4c7f73189f4dfa4cf1892e8d0a5ccea3ce5249",
            "09b3f7ca4135feb3e032c9a49cb45e36bdaf1af7f3b6ad425c63c9a2e7c44182",
            "8c1c94a90e1b17a1884e3819125fa90ed7792599aff986811d83032344bad6f6",
            "1cef3bcc170d36e4f4f4440a2aacaadef4b766b9bc53ad80fd569bdaa6663f0a",
        ):
            self.assertIn(h, text)

    def test_stop_if_outdir_v513_preexists(self) -> None:
        if os.path.lexists(V513_OUT):
            self.skipTest("V5.1.3 OUT_DIR already present — abort suite before install phase")
        os.mkdir(V513_OUT, 0o700)
        self._created.append(V513_OUT)
        cp = self._run_installer()
        self.assertNotEqual(cp.returncode, 0)
        self.assertIn("STOP:OUT_DIR_EXISTS", cp.stderr + cp.stdout)
        # no targets installed
        for t in INSTALL_TARGETS:
            self.assertFalse(os.path.lexists(t), t)

    def test_stop_if_dest_preexists(self) -> None:
        if os.path.lexists(V513_OUT):
            self.skipTest("OUT present")
        decoy = "/tmp/g2b_mongo_ro_scrub_v5_1_3.py"
        if os.path.lexists(decoy):
            self.skipTest("target already installed")
        with open(decoy, "wb") as f:
            f.write(b"decoy")
        os.chmod(decoy, 0o600)
        self._created.append(decoy)
        cp = self._run_installer()
        self.assertNotEqual(cp.returncode, 0)
        self.assertIn("STOP:DEST_EXISTS", cp.stderr + cp.stdout)
        # other targets must remain absent (preflight before writes)
        for t in INSTALL_TARGETS:
            if t == decoy:
                continue
            self.assertFalse(os.path.lexists(t), t)

    def test_stop_symlink_dest(self) -> None:
        if any(os.path.lexists(t) for t in INSTALL_TARGETS) or os.path.lexists(V513_OUT):
            self.skipTest("environment not clean for symlink dest test")
        decoy = "/tmp/g2b_mongo_ro_meta_io_v5_1_3.py"
        os.symlink("/tmp/g2b_mongo_ro_meta_io_v5_1_2.py", decoy)
        self._created.append(decoy)
        cp = self._run_installer()
        self.assertNotEqual(cp.returncode, 0)
        self.assertIn("STOP:DEST_EXISTS", cp.stderr + cp.stdout)

    def test_collision_paths_forbidden_in_installer(self) -> None:
        text = INSTALLER.read_text(encoding="utf-8")
        self.assertIn("/tmp/g2b-mongo-v5-1-2", text)  # forbidden prefix list
        self.assertIn("FORBIDDEN", text)
        self.assertNotIn("/tmp/g2b_mongo_ro_meta_io_v5_1_2.py", [i for i in INSTALL_TARGETS])


class PathSeparation(unittest.TestCase):
    def test_v513_code_rejects_v512_outdir(self) -> None:
        meta = (HERE / "g2b_mongo_ro_meta_io_v5_1_3.py").read_text(encoding="utf-8")
        tele = (HERE / "g2b_mongo_ro_load_telemetry_v5_1_3.py").read_text(encoding="utf-8")
        probe = (HERE / "probe_debug_v5_1_3.sh").read_text(encoding="utf-8")
        self.assertIn('ALLOWED_OUT_DIR = "/tmp/g2b-mongo-v5-1-3"', meta)
        self.assertIn('ALLOWED_OUT_DIR = "/tmp/g2b-mongo-v5-1-3"', tele)
        self.assertIn("V5_1_2_PATH_REJECT", meta)
        self.assertIn("V5_1_2_PATH_REJECT", tele)
        self.assertIn("V5_1_2_PATH_REJECT", probe)
        self.assertIn("OUT_DIR=/tmp/g2b-mongo-v5-1-3", probe)
        self.assertNotIn("OUT_DIR=/tmp/g2b-mongo-v5-1-2", probe)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    # Ensure we never deleted historical OUT
    if not os.path.lexists(V512_OUT):
        print("STOP:HISTORICAL_OUT_DIR_MISSING")
        raise SystemExit(2)
    raise SystemExit(0 if result.wasSuccessful() else 1)
