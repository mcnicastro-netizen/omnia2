#!/usr/bin/env python3
"""G2-B preserve + controlled cleanup for /tmp/g2b-mongo-v4 inventory.

Operational paths are FIXED constants (CLI). Library functions accept paths
only for isolated unit tests — CLI never takes user paths.

Manifest: exactly the 12 regular files from REPORT-G2B-EXISTING-DIR-INVENTORY.md.

Does NOT run probe/runner/suite.
Does NOT delete the preserved destination directory.
"""
from __future__ import annotations

import argparse
import errno
import hashlib
import os
import stat
import sys
from dataclasses import dataclass
from typing import Iterable

# --- Fixed operational constants (CLI) ---
SRC_PATH = "/tmp/g2b-mongo-v4"
DST_PATH = "/tmp/g2b-mongo-v4-preserved"

# Exit codes
EXIT_PASS = 0
EXIT_INTEGRITY = 1
EXIT_PATH_CONFLICT = 2
EXIT_FS = 3
EXIT_INTERRUPT = 4
EXIT_PRECONDITION = 5
EXIT_USAGE = 6

# Immutable manifest from inventory report (name, size, sha256)
MANIFEST: tuple[tuple[str, int, str], ...] = (
    ("baseline_after.txt", 1585, "69a0e708c549957e82f701aa553ab5ebd9ce926a50f3b33794e94144b00e1a8f"),
    ("baseline_before.txt", 1585, "69a0e708c549957e82f701aa553ab5ebd9ce926a50f3b33794e94144b00e1a8f"),
    ("last_probe_meta.txt", 15, "7330f5332eac627899355c7fefccb3ed49e02096025db0a0a0dbea155036d301"),
    ("log_stderr.txt", 0, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
    ("log_stdout.txt", 77, "63b961d5eed93c705f5179b8e90acf8a932ad8b00dfc0f928ef3066f8da03fdb"),
    ("runner.log", 77, "63b961d5eed93c705f5179b8e90acf8a932ad8b00dfc0f928ef3066f8da03fdb"),
    ("sample_bad_agg.js", 147, "0598c8cdf68a61feee375a67c638042c82519432326275bd22fb5da099d99516"),
    ("scrub_selftest.txt", 202, "9bd203f7a3c4d0e135459300680efa202f2a5c08efde408dc7763bf7298b75ba"),
    ("scrub_unit.out", 186, "a6c9fee33e3d7a7a6bc9a377e97c71e4b9c72a2faa17e7d92e8152c487e04b86"),
    ("suite_results.tsv", 2960, "3b179054a22ceda68281303d5bf02c8f29a7710b82fcd54d6296168043dcee7a"),
    ("suite_summary.txt", 15, "af0095218cd85c276f6c910b772cb6c2ae8a1476aacef5220db819d73b43ed6f"),
    ("suite_transcript.txt", 18716, "10fdb223e9529873ac794a13a6bbcc47d4947d700a91e12850879a3b58b0031f"),
)

MANIFEST_NAMES: frozenset[str] = frozenset(n for n, _, _ in MANIFEST)
MANIFEST_BY_NAME: dict[str, tuple[int, str]] = {n: (sz, h) for n, sz, h in MANIFEST}


@dataclass
class FileIdentity:
    name: str
    size: int
    sha256: str
    st_dev: int
    st_ino: int


class ProcError(Exception):
    def __init__(self, code: int, msg: str) -> None:
        super().__init__(msg)
        self.code = code
        self.msg = msg


def _die(code: int, msg: str) -> None:
    raise ProcError(code, msg)


def _require_flags() -> None:
    if not hasattr(os, "O_NOFOLLOW"):
        _die(EXIT_FS, "STOP:NO_ONOFOLLOW")
    if not hasattr(os, "O_EXCL"):
        _die(EXIT_FS, "STOP:NO_OEXCL")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _write_all(fd: int, data: bytes) -> None:
    view = memoryview(data)
    off = 0
    total = len(data)
    while off < total:
        try:
            n = os.write(fd, view[off:])
        except OSError:
            _die(EXIT_FS, "STOP:WRITE_FAILED")
        if n <= 0:
            _die(EXIT_FS, "STOP:WRITE_SHORT")
        off += n
    if off != total:
        _die(EXIT_FS, "STOP:WRITE_INCOMPLETE")


def _open_flags_rdonly() -> int:
    flags = os.O_RDONLY
    flags |= os.O_NOFOLLOW
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    return flags


def _open_flags_excl_write() -> int:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    return flags


def read_regular_nofollow(path: str) -> tuple[bytes, os.stat_result]:
    """Read regular file without following symlinks; verify identity."""
    try:
        fd = os.open(path, _open_flags_rdonly())
    except FileNotFoundError:
        _die(EXIT_PRECONDITION, f"STOP:SRC_MISSING:{os.path.basename(path)}")
    except OSError as e:
        if e.errno in (getattr(errno, "ELOOP", -1),):
            _die(EXIT_INTEGRITY, f"STOP:SYMLINK:{os.path.basename(path)}")
        _die(EXIT_FS, f"STOP:OPEN_FAILED:{os.path.basename(path)}")
    try:
        st1 = os.fstat(fd)
        if not stat.S_ISREG(st1.st_mode):
            _die(EXIT_INTEGRITY, f"STOP:NOT_REGULAR:{os.path.basename(path)}")
        chunks: list[bytes] = []
        while True:
            block = os.read(fd, 1024 * 1024)
            if block == b"":
                break
            chunks.append(block)
            if sum(len(c) for c in chunks) > st1.st_size + 1024 * 1024:
                _die(EXIT_INTEGRITY, f"STOP:SIZE_ANOMALY:{os.path.basename(path)}")
        data = b"".join(chunks)
        st2 = os.fstat(fd)
        if (st1.st_dev, st1.st_ino) != (st2.st_dev, st2.st_ino):
            _die(EXIT_INTEGRITY, f"STOP:IDENTITY_CHANGED:{os.path.basename(path)}")
        if st1.st_size != st2.st_size or len(data) != st2.st_size:
            _die(EXIT_INTEGRITY, f"STOP:SIZE_CHANGED:{os.path.basename(path)}")
        return data, st2
    finally:
        os.close(fd)


def lstat_dir_exact(path: str, expected_abs: str | None = None) -> os.stat_result:
    ap = os.path.abspath(path)
    if expected_abs is not None and ap != os.path.abspath(expected_abs):
        _die(EXIT_PATH_CONFLICT, "STOP:PATH_NOT_AUTHORIZED")
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        _die(EXIT_PRECONDITION, "STOP:DIR_MISSING")
    except OSError:
        _die(EXIT_FS, "STOP:LSTAT_FAILED")
    if stat.S_ISLNK(st.st_mode):
        _die(EXIT_INTEGRITY, "STOP:DIR_IS_SYMLINK")
    if not stat.S_ISDIR(st.st_mode):
        _die(EXIT_INTEGRITY, "STOP:NOT_A_DIR")
    return st


def list_dir_names(path: str) -> set[str]:
    try:
        names = set(os.listdir(path))
    except OSError:
        _die(EXIT_FS, "STOP:LISTDIR_FAILED")
    return names


def assert_exact_manifest_listing(path: str) -> None:
    names = list_dir_names(path)
    if names != MANIFEST_NAMES:
        extra = sorted(names - MANIFEST_NAMES)
        missing = sorted(MANIFEST_NAMES - names)
        if extra:
            _die(EXIT_INTEGRITY, f"STOP:EXTRA_ENTRIES:{','.join(extra[:5])}")
        if missing:
            _die(EXIT_INTEGRITY, f"STOP:MISSING_ENTRIES:{','.join(missing[:5])}")
        _die(EXIT_INTEGRITY, "STOP:MANIFEST_MISMATCH")


def verify_file_against_manifest(dir_path: str, name: str) -> FileIdentity:
    if name not in MANIFEST_BY_NAME:
        _die(EXIT_INTEGRITY, f"STOP:UNEXPECTED_NAME:{name}")
    exp_size, exp_hash = MANIFEST_BY_NAME[name]
    fpath = os.path.join(dir_path, name)
    # Reject symlink via lstat before open
    try:
        lst = os.lstat(fpath)
    except FileNotFoundError:
        _die(EXIT_PRECONDITION, f"STOP:SRC_MISSING:{name}")
    except OSError:
        _die(EXIT_FS, f"STOP:LSTAT_FAILED:{name}")
    if stat.S_ISLNK(lst.st_mode):
        _die(EXIT_INTEGRITY, f"STOP:SYMLINK:{name}")
    if not stat.S_ISREG(lst.st_mode):
        _die(EXIT_INTEGRITY, f"STOP:SPECIAL_OR_DIR:{name}")
    data, st = read_regular_nofollow(fpath)
    if len(data) != exp_size or st.st_size != exp_size:
        _die(EXIT_INTEGRITY, f"STOP:SIZE_MISMATCH:{name}")
    got = _sha256(data)
    if got != exp_hash:
        _die(EXIT_INTEGRITY, f"STOP:HASH_MISMATCH:{name}")
    return FileIdentity(name, exp_size, got, st.st_dev, st.st_ino)


def verify_all_manifest(dir_path: str) -> list[FileIdentity]:
    assert_exact_manifest_listing(dir_path)
    out: list[FileIdentity] = []
    for name, _, _ in MANIFEST:
        out.append(verify_file_against_manifest(dir_path, name))
    return out


def copy_one_exclusive(src_dir: str, dst_dir: str, name: str) -> None:
    src = os.path.join(src_dir, name)
    dst = os.path.join(dst_dir, name)
    exp_size, exp_hash = MANIFEST_BY_NAME[name]
    data, st = read_regular_nofollow(src)
    if len(data) != exp_size or _sha256(data) != exp_hash:
        _die(EXIT_INTEGRITY, f"STOP:HASH_MISMATCH:{name}")
    try:
        fd = os.open(dst, _open_flags_excl_write(), 0o600)
    except FileExistsError:
        _die(EXIT_PATH_CONFLICT, f"STOP:DST_EXISTS:{name}")
    except OSError as e:
        if e.errno in (errno.EEXIST, getattr(errno, "ELOOP", -1)):
            _die(EXIT_PATH_CONFLICT, f"STOP:DST_EXISTS_OR_SYMLINK:{name}")
        _die(EXIT_FS, f"STOP:DST_OPEN_FAILED:{name}")
    try:
        stw = os.fstat(fd)
        if not stat.S_ISREG(stw.st_mode):
            _die(EXIT_INTEGRITY, f"STOP:DST_NOT_REGULAR:{name}")
        _write_all(fd, data)
        os.fsync(fd)
    finally:
        os.close(fd)
    # Verify destination
    data2, st2 = read_regular_nofollow(dst)
    if len(data2) != exp_size or _sha256(data2) != exp_hash:
        _die(EXIT_INTEGRITY, f"STOP:DST_VERIFY_FAIL:{name}")


def plan(src: str, dst: str, *, enforce_real_abs: bool) -> int:
    _require_flags()
    if src == dst:
        _die(EXIT_PATH_CONFLICT, "STOP:SRC_EQ_DST")
    if enforce_real_abs:
        lstat_dir_exact(src, SRC_PATH)
    else:
        lstat_dir_exact(src)
    verify_all_manifest(src)
    # Destination must not exist for a future preserve
    if os.path.lexists(dst):
        print("PLAN\tdst_exists=yes\tpreserve_would_conflict")
    else:
        print("PLAN\tdst_exists=no\tpreserve_ok_precondition")
    print(f"PLAN\tsrc={src}\tdst={dst}\tfiles={len(MANIFEST)}")
    for name, sz, h in MANIFEST:
        print(f"PLAN\tFILE\t{name}\tsize={sz}\tsha256={h}")
    print("PLAN_OK")
    return EXIT_PASS


def preserve(src: str, dst: str, *, enforce_real_abs: bool) -> int:
    _require_flags()
    if src == dst:
        _die(EXIT_PATH_CONFLICT, "STOP:SRC_EQ_DST")
    if enforce_real_abs:
        if os.path.abspath(src) != os.path.abspath(SRC_PATH):
            _die(EXIT_PATH_CONFLICT, "STOP:SRC_PATH_NOT_AUTHORIZED")
        if os.path.abspath(dst) != os.path.abspath(DST_PATH):
            _die(EXIT_PATH_CONFLICT, "STOP:DST_PATH_NOT_AUTHORIZED")
        lstat_dir_exact(src, SRC_PATH)
    else:
        lstat_dir_exact(src)

    # Destination must not exist (including dangling symlink)
    if os.path.lexists(dst):
        _die(EXIT_PATH_CONFLICT, "STOP:DST_EXISTS")

    # Pre-verify source fully
    verify_all_manifest(src)

    try:
        os.mkdir(dst, 0o700)
    except FileExistsError:
        _die(EXIT_PATH_CONFLICT, "STOP:DST_EXISTS")
    except OSError:
        _die(EXIT_FS, "STOP:DST_MKDIR_FAILED")

    # Confirm dst is a real dir, not symlink
    st = os.lstat(dst)
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
        _die(EXIT_INTEGRITY, "STOP:DST_NOT_DIR")

    copied: list[str] = []
    try:
        for name, _, _ in MANIFEST:
            copy_one_exclusive(src, dst, name)
            copied.append(name)
            print(f"PRESERVED\t{name}")
        # Final dual verify
        verify_all_manifest(src)
        verify_all_manifest(dst)
    except ProcError:
        # Leave partial dst for diagnosis; do NOT delete originals.
        print(f"STOP:PRESERVE_INCOMPLETE\tcopied={len(copied)}")
        raise

    print(f"PRESERVE_OK\tcount={len(copied)}")
    return EXIT_PASS


def cleanup(src: str, dst: str, *, enforce_real_abs: bool, confirm: bool) -> int:
    _require_flags()
    if not confirm:
        _die(EXIT_USAGE, "STOP:CLEANUP_CONFIRM_REQUIRED")
    if src == dst:
        _die(EXIT_PATH_CONFLICT, "STOP:SRC_EQ_DST")
    if enforce_real_abs:
        if os.path.abspath(src) != os.path.abspath(SRC_PATH):
            _die(EXIT_PATH_CONFLICT, "STOP:SRC_PATH_NOT_AUTHORIZED")
        if os.path.abspath(dst) != os.path.abspath(DST_PATH):
            _die(EXIT_PATH_CONFLICT, "STOP:DST_PATH_NOT_AUTHORIZED")
        lstat_dir_exact(src, SRC_PATH)
    else:
        lstat_dir_exact(src)

    # Preserved copy must exist and match manifest
    if not os.path.isdir(dst) or os.path.islink(dst):
        _die(EXIT_PRECONDITION, "STOP:PRESERVE_MISSING")
    lstat_dir_exact(dst)
    verify_all_manifest(dst)

    # Source must still match exactly (no drift since preserve)
    verify_all_manifest(src)

    # Cross-check: every file hash equal (already both match manifest)
    removed: list[str] = []
    remaining = list(MANIFEST_NAMES)
    try:
        for name, _, _ in MANIFEST:
            fpath = os.path.join(src, name)
            # Refuse symlink at last moment
            lst = os.lstat(fpath)
            if stat.S_ISLNK(lst.st_mode) or not stat.S_ISREG(lst.st_mode):
                _die(EXIT_INTEGRITY, f"STOP:CLEANUP_NOT_REGULAR:{name}")
            os.unlink(fpath)
            removed.append(name)
            remaining = [n for n in remaining if n != name]
            print(f"REMOVED\t{name}")
        # Directory must now be empty
        left = list_dir_names(src)
        if left:
            _die(EXIT_INTEGRITY, f"STOP:DIR_NOT_EMPTY:{','.join(sorted(left)[:5])}")
        os.rmdir(src)
    except ProcError:
        print(f"STOP:CLEANUP_PARTIAL\tremoved={len(removed)}\tremaining={len(remaining)}")
        # Never touch destination
        raise
    except OSError:
        print(f"STOP:CLEANUP_PARTIAL\tremoved={len(removed)}\tremaining={len(remaining)}")
        _die(EXIT_FS, "STOP:CLEANUP_FS_ERROR")

    # Verify preserve intact and src gone
    verify_all_manifest(dst)
    if os.path.lexists(src):
        _die(EXIT_FS, "STOP:SRC_STILL_EXISTS")
    print("CLEANUP_OK\tpreserved_intact=yes\tsrc_absent=yes")
    return EXIT_PASS


def preserve_and_cleanup(src: str, dst: str, *, enforce_real_abs: bool, confirm: bool) -> int:
    preserve(src, dst, enforce_real_abs=enforce_real_abs)
    return cleanup(src, dst, enforce_real_abs=enforce_real_abs, confirm=confirm)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="preserve_cleanup_g2b_v1.py",
        description="Preserve then optionally cleanup /tmp/g2b-mongo-v4 (fixed paths).",
    )
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--plan", action="store_true", help="Read-only plan against fixed SRC")
    g.add_argument("--preserve", action="store_true", help="Preserve only (no delete)")
    g.add_argument("--cleanup", action="store_true", help="Cleanup after verified preserve")
    g.add_argument(
        "--preserve-and-cleanup",
        action="store_true",
        help="Preserve then cleanup (requires confirm)",
    )
    p.add_argument(
        "--i-confirm-cleanup",
        action="store_true",
        help="Required explicit confirm for any cleanup mode",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    try:
        args = build_parser().parse_args(argv)
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else EXIT_USAGE
        return code if code else EXIT_USAGE

    # CLI always uses fixed paths — no user path injection
    src, dst = SRC_PATH, DST_PATH
    try:
        if args.plan:
            return plan(src, dst, enforce_real_abs=True)
        if args.preserve:
            return preserve(src, dst, enforce_real_abs=True)
        if args.cleanup:
            return cleanup(src, dst, enforce_real_abs=True, confirm=args.i_confirm_cleanup)
        if args.preserve_and_cleanup:
            return preserve_and_cleanup(
                src, dst, enforce_real_abs=True, confirm=args.i_confirm_cleanup
            )
        return EXIT_USAGE
    except ProcError as e:
        print(e.msg)
        return e.code
    except KeyboardInterrupt:
        print("STOP:INTERRUPTED")
        return EXIT_INTERRUPT


if __name__ == "__main__":
    raise SystemExit(main())
