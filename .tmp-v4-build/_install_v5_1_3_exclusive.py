#!/usr/bin/env python3
"""Create-only installer for V5.1.3 operational artifacts. No rewrite. No cleanup.

Writes ONLY these destinations (O_EXCL, fail if exists):
  /tmp/g2b_mongo_ro_scrub_v5_1_3.py
  /tmp/g2b_mongo_ro_meta_io_v5_1_3.py
  /tmp/g2b_mongo_ro_load_telemetry_v5_1_3.py
  /tmp/probe_debug_v5_1_3.sh

Does NOT:
  - touch V5.1.2 / V5.1.1 / V5 / V4 artifacts or OUT_DIR
  - create OUT_DIR /tmp/g2b-mongo-v5-1-3 (probe creates exclusively later)
  - overwrite, unlink, rename, or clean up on partial failure
  - rewrite probe internal staging-bound META_IO/TELEMETRY paths
"""
from __future__ import annotations

import hashlib
import os
import stat
import sys

BASE = "/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build"
OUT_DIR = "/tmp/g2b-mongo-v5-1-3"
ITEMS = [
    (
        f"{BASE}/g2b_mongo_ro_scrub_v5_1_3.py",
        "/tmp/g2b_mongo_ro_scrub_v5_1_3.py",
        0o600,
        "6c17ff21d54ff65cbfc98287ba4c7f73189f4dfa4cf1892e8d0a5ccea3ce5249",
    ),
    (
        f"{BASE}/g2b_mongo_ro_meta_io_v5_1_3.py",
        "/tmp/g2b_mongo_ro_meta_io_v5_1_3.py",
        0o600,
        "09b3f7ca4135feb3e032c9a49cb45e36bdaf1af7f3b6ad425c63c9a2e7c44182",
    ),
    (
        f"{BASE}/g2b_mongo_ro_load_telemetry_v5_1_3.py",
        "/tmp/g2b_mongo_ro_load_telemetry_v5_1_3.py",
        0o600,
        "8c1c94a90e1b17a1884e3819125fa90ed7792599aff986811d83032344bad6f6",
    ),
    (
        f"{BASE}/probe_debug_v5_1_3.sh",
        "/tmp/probe_debug_v5_1_3.sh",
        0o700,
        "1cef3bcc170d36e4f4f4440a2aacaadef4b766b9bc53ad80fd569bdaa6663f0a",
    ),
]

# Never write into previous-generation trees or their helper filenames.
FORBIDDEN_EXACT = frozenset(
    {
        "/tmp/g2b_mongo_ro_meta_io_v5_1_2.py",
        "/tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py",
        "/tmp/probe_debug_v5_1_2.sh",
        "/tmp/g2b_mongo_ro_meta_io_v5_1_1.py",
        "/tmp/g2b_mongo_ro_load_telemetry_v5_1_1.py",
        "/tmp/probe_debug_v5_1_1.sh",
        "/tmp/g2b_mongo_ro_meta_io_v5_1.py",
        "/tmp/g2b_mongo_ro_load_telemetry_v5_1.py",
        "/tmp/probe_debug_v5_1.sh",
        "/tmp/probe_debug_v5.sh",
        "/tmp/g2b_mongo_ro_scrub_v4.py",
    }
)
FORBIDDEN_PREFIXES = (
    "/tmp/g2b-mongo-v4",
    "/tmp/g2b-mongo-v5",
    "/tmp/g2b-mongo-v5-1-1",
    "/tmp/g2b-mongo-v5-1-2",
)


def install(src: str, dst: str, mode: int, expected: str) -> None:
    if dst in FORBIDDEN_EXACT:
        raise SystemExit(f"STOP:FORBIDDEN_DST:{dst}")
    for bad in FORBIDDEN_PREFIXES:
        if dst == bad or dst.startswith(bad + "/"):
            raise SystemExit(f"STOP:FORBIDDEN_DST:{dst}")
    if not dst.startswith("/tmp/"):
        raise SystemExit(f"STOP:DST_NOT_TMP:{dst}")
    if "v5_1_2" in os.path.basename(dst):
        raise SystemExit(f"STOP:FORBIDDEN_V512_NAME:{dst}")
    if os.path.lexists(dst):
        raise SystemExit(f"STOP:DEST_EXISTS:{dst}")
    if os.path.islink(src):
        raise SystemExit(f"STOP:SRC_SYMLINK:{src}")
    with open(src, "rb") as f:
        data = f.read()
    if b"\r" in data:
        raise SystemExit(f"STOP:SRC_CRLF:{src}")
    got = hashlib.sha256(data).hexdigest()
    if got != expected:
        raise SystemExit(f"STOP:SRC_HASH_MISMATCH:{src}:{got}")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC
    try:
        fd = os.open(dst, flags, mode)
    except FileExistsError:
        raise SystemExit(f"STOP:DEST_EXISTS:{dst}") from None
    except OSError as e:
        raise SystemExit(f"STOP:OPEN_FAIL:{dst}:{e.errno}") from e
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise SystemExit(f"STOP:NOT_REG:{dst}")
        view = memoryview(data)
        off = 0
        while off < len(data):
            n = os.write(fd, view[off:])
            if n <= 0:
                raise SystemExit(f"STOP:WRITE:{dst}")
            off += n
        os.fsync(fd)
    finally:
        os.close(fd)
    # No cleanup on later failures — leave partial installs for forensics.
    if os.path.islink(dst):
        raise SystemExit(f"STOP:SYMLINK:{dst}")
    with open(dst, "rb") as f:
        h = hashlib.sha256(f.read()).hexdigest()
    if h != expected:
        raise SystemExit(f"STOP:DST_HASH_MISMATCH:{dst}:{h}")
    st = os.lstat(dst)
    got_mode = st.st_mode & 0o777
    if got_mode != mode:
        raise SystemExit(f"STOP:MODE_MISMATCH:{dst}:{oct(got_mode)}")
    print(f"INSTALLED {dst} mode={oct(got_mode)} sha256={h}")


def main() -> int:
    # Refuse only *this* generation OUT_DIR. Historical V5.1.2 OUT_DIR must remain.
    if os.path.lexists(OUT_DIR):
        raise SystemExit("STOP:OUT_DIR_EXISTS")
    if os.path.islink(OUT_DIR) if os.path.lexists(OUT_DIR) else False:
        raise SystemExit("STOP:OUT_DIR_SYMLINK")
    # Preflight: all sources OK and all destinations free (fail before any write).
    for src, dst, mode, expected in ITEMS:
        if os.path.lexists(dst):
            raise SystemExit(f"STOP:DEST_EXISTS:{dst}")
        if os.path.islink(src):
            raise SystemExit(f"STOP:SRC_SYMLINK:{src}")
        with open(src, "rb") as f:
            data = f.read()
        if b"\r" in data:
            raise SystemExit(f"STOP:SRC_CRLF:{src}")
        if hashlib.sha256(data).hexdigest() != expected:
            raise SystemExit(f"STOP:SRC_HASH_MISMATCH:{src}")
    for src, dst, mode, expected in ITEMS:
        install(src, dst, mode, expected)
    print("INSTALL_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
