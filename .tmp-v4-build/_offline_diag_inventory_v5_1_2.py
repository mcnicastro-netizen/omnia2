#!/usr/bin/env python3
"""Offline inventory only — no mongosh, no probe."""
from __future__ import annotations

import hashlib
import os
import stat
import sys

STAGING = "/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build"
FILES = [
    f"{STAGING}/g2b_mongo_ro_meta_io_v5_1_2.py",
    f"{STAGING}/g2b_mongo_ro_load_telemetry_v5_1_2.py",
    f"{STAGING}/probe_debug_v5_1_2.sh",
    f"{STAGING}/test_probe_load_telemetry_v5_1_2.py",
    f"{STAGING}/g2b_mongo_ro_scrub_v4.py",
    f"{STAGING}/REPORT-G2B-V5-1-2-SINGLE-PROBE-EXECUTION.md",
    "/tmp/g2b_mongo_ro_meta_io_v5_1_2.py",
    "/tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py",
    "/tmp/probe_debug_v5_1_2.sh",
    "/tmp/g2b_mongo_ro_scrub_v4.py",
    "/tmp/g2b_mongo_ro_stdin_probe_v4.js",
]


def info(path: str) -> None:
    if not os.path.lexists(path):
        print(f"MISSING {path}")
        return
    st = os.lstat(path)
    is_link = stat.S_ISLNK(st.st_mode)
    is_reg = stat.S_ISREG(st.st_mode)
    sha = "-"
    if is_reg and not is_link:
        with open(path, "rb") as f:
            sha = hashlib.sha256(f.read()).hexdigest()
    mode = oct(st.st_mode & 0o777)
    print(
        f"sha={sha} mode={mode} reg={is_reg} link={is_link} size={st.st_size} path={path}"
    )


def dump_outdir() -> None:
    out = "/tmp/g2b-mongo-v5-1-2"
    print("=== OUT_DIR ===")
    if not os.path.lexists(out):
        print("OUT_DIR_ABSENT")
        return
    st = os.lstat(out)
    print(f"outdir mode={oct(st.st_mode & 0o777)} link={stat.S_ISLNK(st.st_mode)}")
    for name in sorted(os.listdir(out)):
        p = os.path.join(out, name)
        st = os.lstat(p)
        print(
            f"  name={name} size={st.st_size} link={stat.S_ISLNK(st.st_mode)} "
            f"mode={oct(st.st_mode & 0o777)}"
        )
        if stat.S_ISREG(st.st_mode) and not stat.S_ISLNK(st.st_mode) and st.st_size <= 4096:
            with open(p, "rb") as f:
                data = f.read()
            print(f"  sha={hashlib.sha256(data).hexdigest()}")
            print(f"  hex={data.hex()}")
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                text = data.decode("utf-8", errors="replace")
            print("  text<<<")
            sys.stdout.write(text)
            if not text.endswith("\n"):
                print()
            print("  >>>")


def main() -> int:
    print("=== INVENTORY ===")
    for p in FILES:
        info(p)
    dump_outdir()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
