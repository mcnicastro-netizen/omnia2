#!/usr/bin/env python3
"""Create-only installer for V5.1.4. NOT executed in G2B-10."""
from __future__ import annotations

import hashlib
import os
import stat
import sys

BASE = "/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build"
OUT_DIR = "/tmp/g2b-mongo-v5-1-4"
ITEMS = [
    (BASE + "/g2b_mongo_ro_scrub_v5_1_4.py", "/tmp/g2b_mongo_ro_scrub_v5_1_4.py", 0o600, "ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced"),
    (BASE + "/g2b_mongo_ro_meta_io_v5_1_4.py", "/tmp/g2b_mongo_ro_meta_io_v5_1_4.py", 0o600, "dbb56219e21b41065539f90f2a7147c820a462122c9a4d08f12a04fed4d8b64f"),
    (BASE + "/g2b_mongo_ro_load_telemetry_v5_1_4.py", "/tmp/g2b_mongo_ro_load_telemetry_v5_1_4.py", 0o600, "4ecc9d7d6dd3f0586dc48b61fa3e6f16b9882939ba3d82457bb14cee2af9485f"),
    (BASE + "/probe_debug_v5_1_4.sh", "/tmp/probe_debug_v5_1_4.sh", 0o700, "60b89bbc03373d10d949e24f69c4e250b19220817ea0cad178ebb922881c6bd3"),
    (BASE + "/g2b_mongo_ro_stdin_probe_v5_1_4.js", "/tmp/g2b_mongo_ro_stdin_probe_v5_1_4.js", 0o600, "2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d"),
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
    if b"\r" in data:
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
