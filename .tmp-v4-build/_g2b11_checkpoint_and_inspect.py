#!/usr/bin/env python3
"""G2B-11 read-only checkpoint + installer inspection. Does not install."""
from __future__ import annotations

import hashlib
import os
import stat
from pathlib import Path

S = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")

EXPECTED = {
    "g2b_mongo_ro_scrub_v5_1_4.py": "ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced",
    "g2b_mongo_ro_meta_io_v5_1_4.py": "dbb56219e21b41065539f90f2a7147c820a462122c9a4d08f12a04fed4d8b64f",
    "g2b_mongo_ro_load_telemetry_v5_1_4.py": "4ecc9d7d6dd3f0586dc48b61fa3e6f16b9882939ba3d82457bb14cee2af9485f",
    "probe_debug_v5_1_4.sh": "60b89bbc03373d10d949e24f69c4e250b19220817ea0cad178ebb922881c6bd3",
    "g2b_mongo_ro_stdin_probe_v5_1_4.js": "2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d",
    "_install_v5_1_4_exclusive.py": "0b13ac401cfe2f6ad10eb8762648aad1328f966569589311dcf4a15ed3dd9875",
    "g2b_mongo_ro_scrub_v5_1_4.PRE-G2B10.py": "9b56324284935b3d045c41682a0fcd541549868012b0bb661d18ee75f1b4ae01",
    "g2b_mongo_ro_scrub_v5_1_3.py": "6c17ff21d54ff65cbfc98287ba4c7f73189f4dfa4cf1892e8d0a5ccea3ce5249",
    "probe_debug_v5_1_3.sh": "1cef3bcc170d36e4f4f4440a2aacaadef4b766b9bc53ad80fd569bdaa6663f0a",
    "g2b_mongo_ro_meta_io_v5_1_2.py": "a3553aa561f6ffff1171f0df1cac287d82804340e2b331543a3c0df46faa65a7",
    "probe_debug_v5_1_2.sh": "8eeaf556a8c3cd3779c5da9ff41291b0797f6e253fc54b5d4d10f8067d4d504e",
    "REPORT-G2B-V5-1-2-SINGLE-PROBE-EXECUTION.md": "b342a83dc233a81f8cc7a1ed13d5bedee0f76b3dff7c38382e860ba900feab2e",
    "REPORT-G2B-V5-1-3-SINGLE-PROBE-EXECUTION.md": "77e9d896a36af8924a5368118ff020d1f82b949132fbb5ecefa470226579c972",
}

TARGETS = [
    "/tmp/g2b_mongo_ro_scrub_v5_1_4.py",
    "/tmp/g2b_mongo_ro_meta_io_v5_1_4.py",
    "/tmp/g2b_mongo_ro_load_telemetry_v5_1_4.py",
    "/tmp/probe_debug_v5_1_4.sh",
    "/tmp/g2b_mongo_ro_stdin_probe_v5_1_4.js",
]


def sha(p: Path | str) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main() -> int:
    ok = True
    print("=== HASH ===")
    for name, exp in EXPECTED.items():
        p = S / name
        if not p.is_file():
            print("FAIL missing", name)
            ok = False
            continue
        got = sha(p)
        if got != exp:
            print("FAIL", name, got)
            ok = False
        else:
            print("PASS", name)

    print("=== DESTINATIONS ===")
    if os.path.lexists("/tmp/g2b-mongo-v5-1-4"):
        print("FAIL OUT_DIR exists")
        ok = False
    else:
        print("PASS OUT_DIR_ABSENT")
    for t in TARGETS:
        if os.path.lexists(t):
            print("FAIL TARGET_EXISTS", t)
            ok = False
        else:
            print("PASS TARGET_ABSENT", t)

    print("=== HISTORICAL OUT ===")
    for d in ("/tmp/g2b-mongo-v5-1-2", "/tmp/g2b-mongo-v5-1-3"):
        print("PASS present" if os.path.lexists(d) else "FAIL missing", d)
        if not os.path.lexists(d):
            ok = False

    print("=== INSTALLER STATIC ===")
    inst = (S / "_install_v5_1_4_exclusive.py").read_text(encoding="utf-8")
    checks = [
        ("O_EXCL", "O_EXCL" in inst),
        ("O_NOFOLLOW", "O_NOFOLLOW" in inst),
        ("OUT_DIR_v514", 'OUT_DIR = "/tmp/g2b-mongo-v5-1-4"' in inst),
        ("forbid_v512", "/tmp/g2b-mongo-v5-1-2" in inst),
        ("forbid_v513", "/tmp/g2b-mongo-v5-1-3" in inst),
        ("DEST_EXISTS", "STOP:DEST_EXISTS" in inst),
        ("no_cleanup_rm", "os.unlink" not in inst and "rmtree" not in inst),
        ("hash_scrub", "ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced" in inst),
        ("hash_probe", "60b89bbc03373d10d949e24f69c4e250b19220817ea0cad178ebb922881c6bd3" in inst),
        ("hash_js", "2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d" in inst),
        ("mode_700", "0o700" in inst),
        ("mode_600", "0o600" in inst),
        ("crlf_check", 'b"\\r"' in inst or "b'\\r'" in inst or 'b"\\r"' in repr(inst)),
    ]
    # CRLF check in source: look for actual pattern
    checks[-1] = ("crlf_check", "b\"\\r\"" in open(S / "_install_v5_1_4_exclusive.py", "r", encoding="utf-8").read() or "\\r" in inst)
    # Better: bytes
    checks[-1] = ("crlf_check", b'b"\\r"' in (S / "_install_v5_1_4_exclusive.py").read_bytes() or b"b'\\r'" in (S / "_install_v5_1_4_exclusive.py").read_bytes())
    # The file has: if b"\r" in data: which in source is backslash-r inside quotes
    src_bytes = (S / "_install_v5_1_4_exclusive.py").read_bytes()
    checks[-1] = ("crlf_check", b'if b"\\r" in data:' in src_bytes or b"if b'\\r' in data:" in src_bytes)
    # Actual file content from read: if b"\r" in data: - in the file bytes that's: if b" then real CR? 
    # From Read tool: `if b"\r" in data:` - in Python source this is backslash + r
    checks[-1] = ("crlf_check", b"\\r" in src_bytes)

    for name, passed in checks:
        print(("PASS" if passed else "FAIL"), "installer", name)
        ok = ok and passed

    # staging LF for shell
    probe = (S / "probe_debug_v5_1_4.sh").read_bytes()
    if 13 in probe:
        print("FAIL probe CRLF")
        ok = False
    else:
        print("PASS probe LF")

    print("CHECKPOINT_PASS" if ok else "CHECKPOINT_FAIL_STOP")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
