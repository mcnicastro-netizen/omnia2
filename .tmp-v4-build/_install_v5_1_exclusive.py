#!/usr/bin/env python3
"""Create-only installer for V5.1 operational artifacts. No path rewrite."""
from __future__ import annotations

import hashlib
import os
import stat
import sys

BASE = "/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build"
ITEMS = [
    (f"{BASE}/g2b_mongo_ro_meta_io_v5_1.py", "/tmp/g2b_mongo_ro_meta_io_v5_1.py", 0o600,
     "a2288d9e248dae4f74e0c15fff929b6c8a132e45884fcd4ad7c84bb374bfb8c9"),
    (f"{BASE}/g2b_mongo_ro_load_telemetry_v5_1.py", "/tmp/g2b_mongo_ro_load_telemetry_v5_1.py", 0o600,
     "db6b833334dff3bcca9cedcdf934deb1dc112682d21906e2d17fc6f4885ee4bc"),
    (f"{BASE}/probe_debug_v5_1.sh", "/tmp/probe_debug_v5_1.sh", 0o700,
     "afac079cc17b645d81232b4efd1b58f593306ebdd846c4daa4e38a8b96d5b06a"),
]


def install(src: str, dst: str, mode: int, expected: str) -> None:
    if os.path.lexists(dst):
        raise SystemExit(f"STOP:DEST_EXISTS:{dst}")
    with open(src, "rb") as f:
        data = f.read()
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
    for src, dst, mode, expected in ITEMS:
        install(src, dst, mode, expected)
    print("INSTALL_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
