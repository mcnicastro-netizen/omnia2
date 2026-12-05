#!/usr/bin/env python3
"""Install G2B-13 aggregation package into /tmp (O_EXCL for new files).

Does NOT overwrite V5.1.4 scrub/probe/meta/telemetry or historical reports.
Does NOT touch V4 runner/agg.
"""
from __future__ import annotations

import os
import stat
import sys
from pathlib import Path

STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")

# path -> mode
NEW_FILES = {
    "g2b_mongo_ro_agg_v5_1_4.js": 0o600,
    "g2b_mongo_ro_agg_static_check_v5_1_4.py": 0o600,
    "g2b_mongo_ro_run_v5_1_4.sh": 0o700,
    "g2b_mongo_ro_package_validate_g2b13.py": 0o700,
}

FORBIDDEN_OVERWRITE = {
    "/tmp/g2b_mongo_ro_scrub_v5_1_4.py",
    "/tmp/g2b_mongo_ro_meta_io_v5_1_4.py",
    "/tmp/g2b_mongo_ro_load_telemetry_v5_1_4.py",
    "/tmp/g2b_mongo_ro_stdin_probe_v5_1_4.js",
    "/tmp/probe_debug_v5_1_4.sh",
    "/tmp/g2b_mongo_ro_run_v4.sh",
    "/tmp/g2b_mongo_ro_agg_v4.js",
    "/tmp/g2b_mongo_ro_scrub_v4.py",
}


def install_one(name: str, mode: int) -> None:
    src = STAGING / name
    dst = Path("/tmp") / name
    if str(dst) in FORBIDDEN_OVERWRITE:
        raise SystemExit(f"REFUSE_OVERWRITE:{dst}")
    if not src.is_file():
        raise SystemExit(f"MISSING_SRC:{src}")
    data = src.read_bytes()
    # Normalize runner/scripts to LF
    if name.endswith((".sh", ".py", ".js")):
        data = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        fd = os.open(str(dst), flags, mode)
    except FileExistsError:
        # Allow replace ONLY for g2b13 package files themselves (re-run), not V5.1.4 helpers
        if name in NEW_FILES:
            os.chmod(dst, stat.S_IWRITE | stat.S_IREAD)
            dst.write_bytes(data)
            os.chmod(dst, mode)
            print(f"REPLACE_OK {dst} mode={oct(mode)}")
            return
        raise SystemExit(f"EXISTS:{dst}")
    try:
        os.write(fd, data)
        os.fchmod(fd, mode)
    finally:
        os.close(fd)
    print(f"INSTALL_OK {dst} mode={oct(mode)} bytes={len(data)}")


def main() -> int:
    for name, mode in NEW_FILES.items():
        install_one(name, mode)
    # Verify V5.1.4 helpers still present (not installed by this step)
    for p in (
        "/tmp/g2b_mongo_ro_scrub_v5_1_4.py",
        "/tmp/g2b_mongo_ro_stdin_probe_v5_1_4.js",
        "/tmp/g2b_mongo_ro_identity_assert_v4.py",
    ):
        if not Path(p).is_file():
            raise SystemExit(f"MISSING_DEP:{p}")
        print(f"DEP_OK {p}")
    print("G2B13_INSTALL_DONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
