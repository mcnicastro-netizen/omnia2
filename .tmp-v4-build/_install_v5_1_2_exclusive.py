#!/usr/bin/env python3
"""Create-only installer for V5.1.2 operational artifacts. No path rewrite.

Writes ONLY these destinations (O_EXCL, fail if exists):
  /tmp/g2b_mongo_ro_meta_io_v5_1_2.py
  /tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py
  /tmp/probe_debug_v5_1_2.sh

Does NOT:
  - modify staging sources
  - touch V4/V5/V5.1/V5.1.1 artifacts
  - create OUT_DIR /tmp/g2b-mongo-v5-1-2
  - overwrite, unlink, or rename existing files
  - rewrite probe internal paths (staging-bound META_IO/TELEMETRY remain)
"""
from __future__ import annotations

import hashlib
import os
import stat
import sys

BASE = "/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build"
ITEMS = [
    (
        f"{BASE}/g2b_mongo_ro_meta_io_v5_1_2.py",
        "/tmp/g2b_mongo_ro_meta_io_v5_1_2.py",
        0o600,
        "a3553aa561f6ffff1171f0df1cac287d82804340e2b331543a3c0df46faa65a7",
    ),
    (
        f"{BASE}/g2b_mongo_ro_load_telemetry_v5_1_2.py",
        "/tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py",
        0o600,
        "6f652c9241caf5a0ef635947406725e7c7193aa21a6b2c39fe0e9d709317fdad",
    ),
    (
        f"{BASE}/probe_debug_v5_1_2.sh",
        "/tmp/probe_debug_v5_1_2.sh",
        0o700,
        "8eeaf556a8c3cd3779c5da9ff41291b0797f6e253fc54b5d4d10f8067d4d504e",
    ),
]

FORBIDDEN_PREFIXES = (
    "/tmp/g2b-mongo-v4",
    "/tmp/g2b-mongo-v5",
    "/tmp/g2b-mongo-v5-1-1",
    "/tmp/probe_debug_v5_1.sh",
    "/tmp/probe_debug_v5.sh",
    "/tmp/g2b_mongo_ro_meta_io_v5_1.py",
    "/tmp/g2b_mongo_ro_meta_io_v5_1_1.py",
    "/tmp/g2b_mongo_ro_load_telemetry_v5_1.py",
    "/tmp/g2b_mongo_ro_load_telemetry_v5_1_1.py",
)


def install(src: str, dst: str, mode: int, expected: str) -> None:
    for bad in FORBIDDEN_PREFIXES:
        if dst == bad or dst.startswith(bad + "/"):
            raise SystemExit(f"STOP:FORBIDDEN_DST:{dst}")
    if not dst.startswith("/tmp/"):
        raise SystemExit(f"STOP:DST_NOT_TMP:{dst}")
    if os.path.lexists(dst):
        raise SystemExit(f"STOP:DEST_EXISTS:{dst}")
    if os.path.islink(src):
        raise SystemExit(f"STOP:SRC_SYMLINK:{src}")
    with open(src, "rb") as f:
        data = f.read()
    if b"\r" in data and dst.endswith(".sh"):
        raise SystemExit(f"STOP:SRC_CRLF:{src}")
    got = hashlib.sha256(data).hexdigest()
    if got != expected:
        raise SystemExit(f"STOP:SRC_HASH_MISMATCH:{src}:{got}")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC
    fd = os.open(dst, flags, mode)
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
    if os.path.islink(dst):
        raise SystemExit(f"STOP:SYMLINK:{dst}")
    with open(dst, "rb") as f:
        h = hashlib.sha256(f.read()).hexdigest()
    if h != expected:
        raise SystemExit(f"STOP:DST_HASH_MISMATCH:{dst}:{h}")
    st = os.lstat(dst)
    print(f"INSTALLED {dst} mode={oct(st.st_mode & 0o777)} sha256={h}")


def main() -> int:
    # Refuse if OUT_DIR already exists (probe must create exclusively)
    if os.path.lexists("/tmp/g2b-mongo-v5-1-2"):
        raise SystemExit("STOP:OUT_DIR_EXISTS")
    for src, dst, mode, expected in ITEMS:
        install(src, dst, mode, expected)
    print("INSTALL_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
