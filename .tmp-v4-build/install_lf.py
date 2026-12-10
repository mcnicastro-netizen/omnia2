#!/usr/bin/env python3
"""V4 LF installer — fail-closed, no blind overwrite.

Policy:
- Verify ALL sources exist BEFORE any write.
- Open sources with O_RDONLY|O_NOFOLLOW; fstat regular; read via fd;
  re-fstat device/inode/size for stability.
- Reject symlinks (sources and destinations, including dangling).
- Record SHA-256 of source bytes and LF-normalized bytes.
- If destination exists as a regular file and matches: skip.
- If destination exists and differs, or is a symlink/dir: STOP.
- Writes use O_CREAT|O_EXCL|O_NOFOLLOW; full write loop on residual bytes.
- Only explicit /tmp allowlist names; never V2/V3/git/docs/.env.
"""
from __future__ import annotations

import errno
import hashlib
import os
import stat
import sys
from pathlib import Path

SRC_DIR = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
DST_DIR = Path("/tmp")

ALLOWED_NAMES = (
    "run_v4_suite.sh",
    "g2b_mongo_ro_local_tests_v4.sh",
    "g2b_mongo_ro_run_v4.sh",
    "g2b_mongo_ro_scrub_v4.py",
    "g2b_mongo_ro_identity_assert_v4.py",
    "g2b_mongo_ro_agg_static_check_v4.py",
    "g2b_v4_make_fixtures.py",
    "g2b_mongo_ro_agg_v4.js",
    "g2b_mongo_ro_stdin_probe_v4.js",
    "g2b_mongo_ro_meta_io_v4.py",
    "probe_debug.sh",
    "debug_v4.py",
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def normalize_lf(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def die(code: str) -> None:
    print(f"STOP:{code}", file=sys.stderr)
    print(f"STOP:{code}")
    raise SystemExit(1)


def lstat_or_none(path: Path):
    try:
        return os.lstat(path)
    except FileNotFoundError:
        return None
    except OSError:
        die("LSTAT_FAILED")


def assert_under_dir(path: Path, parent: Path, code: str) -> None:
    try:
        path_parent = path.resolve(strict=False).parent
        parent_res = parent.resolve(strict=True)
    except OSError:
        die(code)
    if path_parent != parent_res:
        die(code)
    if path.name not in ALLOWED_NAMES and code.startswith("DST"):
        die("ALLOWLIST_VIOLATION")


def read_source_secure(path: Path) -> bytes:
    """Open without following symlinks; fstat regular; read via fd; re-fstat identity."""
    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    if path.is_symlink():
        die("SRC_SYMLINK")
    try:
        fd = os.open(str(path), flags)
    except OSError as e:
        if e.errno in (getattr(errno, "ELOOP", -1), errno.ENOENT):
            die("SRC_OPEN_FAILED")
        die("SRC_OPEN_FAILED")
    try:
        st1 = os.fstat(fd)
        if not stat.S_ISREG(st1.st_mode):
            die("SRC_NOT_REGULAR")
        chunks: list[bytes] = []
        remaining = st1.st_size
        # Read until EOF; do not trust a single read
        while True:
            block = os.read(fd, 1024 * 1024)
            if block == b"":
                break
            chunks.append(block)
            if remaining >= 0 and sum(len(c) for c in chunks) > st1.st_size + 1024 * 1024:
                # sanity: runaway growth vs initial size
                die("SRC_READ_SIZE_ANOMALY")
        data = b"".join(chunks)
        st2 = os.fstat(fd)
        if not stat.S_ISREG(st2.st_mode):
            die("SRC_NOT_REGULAR")
        if (st1.st_dev, st1.st_ino) != (st2.st_dev, st2.st_ino):
            die("SRC_IDENTITY_CHANGED")
        if st1.st_size != st2.st_size or len(data) != st2.st_size:
            die("SRC_SIZE_CHANGED")
        return data
    finally:
        os.close(fd)


def write_all(fd: int, data: bytes) -> None:
    """Write every byte; fail on zero-progress or OSError. Never claim success early."""
    view = memoryview(data)
    total = len(data)
    offset = 0
    while offset < total:
        try:
            n = os.write(fd, view[offset:])
        except OSError:
            die("TARGET_WRITE_FAILED")
        if n == 0:
            die("TARGET_WRITE_SHORT")
        if n < 0:
            die("TARGET_WRITE_FAILED")
        offset += n
    if offset != total:
        die("TARGET_WRITE_INCOMPLETE")


def open_excl_write(path: Path, data: bytes) -> None:
    """Create-only write; refuse if exists or is symlink (O_EXCL|O_NOFOLLOW)."""
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        fd = os.open(str(path), flags, 0o600)
    except FileExistsError:
        die("TARGET_RACE_OR_EXISTS")
    except OSError as e:
        if e.errno in (errno.EEXIST, getattr(errno, "ELOOP", -1)):
            die("TARGET_RACE_OR_EXISTS")
        die("TARGET_OPEN_FAILED")
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            die("TARGET_NOT_REGULAR")
        write_all(fd, data)
        os.fsync(fd)
    finally:
        os.close(fd)


def main() -> int:
    src_root = SRC_DIR
    dst_root = DST_DIR
    if src_root.is_symlink() or dst_root.is_symlink():
        die("ROOT_SYMLINK")

    # --- Phase 1: validate allowlist & sources (no writes) ---
    planned: list[tuple[str, Path, Path, bytes, bytes, str, str]] = []
    for name in ALLOWED_NAMES:
        if "/" in name or "\\" in name or name.startswith(".") or ".." in name:
            die("INVALID_NAME")
        if name not in ALLOWED_NAMES:
            die("ALLOWLIST_VIOLATION")
        src = src_root / name
        dst = dst_root / name
        if src.name != name or dst.name != name:
            die("ALLOWLIST_VIOLATION")
        assert_under_dir(src, src_root, "SRC_PATH_ESCAPE")
        assert_under_dir(dst, dst_root, "DST_PATH_ESCAPE")
        raw = read_source_secure(src)
        norm = normalize_lf(raw)
        planned.append((name, src, dst, raw, norm, sha256(raw), sha256(norm)))

    print("PRECHECK_SOURCES_OK", len(planned))
    for name, src, dst, raw, norm, h_raw, h_norm in planned:
        print(f"SRC\t{name}\tbytes={len(raw)}\tlf_bytes={len(norm)}\tsha_raw={h_raw}\tsha_lf={h_norm}")

    # --- Phase 2: destination conflict checks (no writes) ---
    to_write: list[tuple[str, Path, bytes, str]] = []
    for name, src, dst, raw, norm, h_raw, h_norm in planned:
        assert_under_dir(dst, dst_root, "DST_PATH_ESCAPE")
        if dst.is_symlink():
            die("DST_SYMLINK")
        st = lstat_or_none(dst)
        if st is None:
            to_write.append((name, dst, norm, h_norm))
            continue
        if not stat.S_ISREG(st.st_mode):
            die("DST_NOT_REGULAR")
        # Read destination via secure fd for comparison
        existing = read_source_secure(dst)
        if existing == norm:
            print(f"ALREADY_INSTALLED\t{name}\tsha_lf={h_norm}")
            continue
        print(
            f"CONFLICT\t{name}\tdst_sha={sha256(existing)}\texpected_lf_sha={h_norm}",
            file=sys.stderr,
        )
        die("TARGET_CONFLICT")

    # --- Phase 3: exclusive create writes ---
    written: list[tuple[str, Path, str]] = []
    for name, dst, norm, h_norm in to_write:
        if name not in ALLOWED_NAMES or dst.name != name:
            die("ALLOWLIST_VIOLATION")
        assert_under_dir(dst, dst_root, "DST_PATH_ESCAPE")
        if dst.is_symlink():
            die("DST_SYMLINK")
        if lstat_or_none(dst) is not None:
            die("TARGET_RACE_OR_EXISTS")
        open_excl_write(dst, norm)
        written.append((name, dst, h_norm))
        print(f"WROTE\t{name}\tbytes={len(norm)}\tsha_lf={h_norm}")

    # --- Phase 4: verify destination hashes ---
    for name, dst, h_norm in written:
        got_data = read_source_secure(dst)
        got = sha256(got_data)
        if got != h_norm:
            die(f"POSTCHECK_HASH_MISMATCH:{name}")
        print(f"VERIFIED\t{name}\tsha_lf={got}")

    for name, src, dst, raw, norm, h_raw, h_norm in planned:
        if name in {w[0] for w in written}:
            continue
        if lstat_or_none(dst) is None:
            continue
        got_data = read_source_secure(dst)
        got = sha256(got_data)
        if got != h_norm:
            die(f"POSTCHECK_DRIFT:{name}")
        print(f"VERIFIED_EXISTING\t{name}\tsha_lf={got}")

    print("INSTALL_LF_OK", f"wrote={len(written)}", f"skipped={len(planned) - len(written)}")
    print("NOTE_PARTIAL_WRITE_RISK", "crash_during_phase3_may_leave_subset_written")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        print("STOP:INTERNAL_ERROR")
        raise SystemExit(1)
