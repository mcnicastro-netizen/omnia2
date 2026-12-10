#!/usr/bin/env python3
from __future__ import annotations

import os
import stat
from pathlib import Path

STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
FILES = {
    "g2b_mongo_ro_run_v5_1_6.sh": 0o700,
    "g2b_mongo_ro_live_exec_lib_v5_1_6.py": 0o600,
    "g2b_mongo_ro_validate_g2b16.py": 0o700,
}


def install(name: str, mode: int) -> None:
    src = STAGING / name
    dst = Path("/tmp") / name
    data = src.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    src.write_bytes(data)
    if dst.exists():
        os.chmod(dst, 0o700)
        dst.write_bytes(data)
        os.chmod(dst, mode)
        print(f"REPLACE_OK {dst}")
        return
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(str(dst), flags, mode)
    try:
        os.write(fd, data)
        os.fchmod(fd, mode)
    finally:
        os.close(fd)
    print(f"INSTALL_OK {dst}")


def main() -> int:
    for n, m in FILES.items():
        install(n, m)
    for dep in (
        "/tmp/g2b_mongo_ro_run_v5_1_5.sh",
        "/tmp/g2b_mongo_ro_operational_lib_v5_1_5.py",
        "/tmp/g2b_mongo_ro_scrub_v5_1_4.py",
        "/tmp/g2b_mongo_ro_agg_v5_1_4.js",
        "/tmp/g2b_mongo_ro_identity_assert_v4.py",
        "/tmp/g2b_mongo_ro_agg_static_check_v5_1_4.py",
    ):
        if not Path(dep).is_file():
            raise SystemExit(f"MISSING_DEP:{dep}")
        print(f"DEP_OK {dep}")
    print("G2B16_INSTALL_DONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
