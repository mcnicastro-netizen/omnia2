#!/usr/bin/env python3
"""Secure metadata / dependency I/O for probe_debug V4.

Fail-closed local helper only. No network, no MongoDB, no shell redirects.

Commands:
  init-dir <dir>
      Exclusive mkdir 0700. STOP if path exists (file/dir/symlink).
  init-meta <meta_path>
      Exclusive create empty regular file 0600 with O_CREAT|O_EXCL|O_NOFOLLOW.
  append <meta_path> <line>
      Open with O_WRONLY|O_APPEND|O_NOFOLLOW|O_CLOEXEC; fstat regular; write_all.
  stage-dep <src_path> <dst_path>
      Read src via O_RDONLY|O_NOFOLLOW + fstat identity; write dst via O_CREAT|O_EXCL|O_NOFOLLOW.

If required open flags are unavailable on the platform: STOP (no silent degrade).
"""
from __future__ import annotations

import errno
import os
import stat
import sys


def die(code: str) -> None:
    print(f"STOP:{code}", file=sys.stderr)
    print(f"STOP:{code}")
    raise SystemExit(1)


def require_flags() -> None:
    if not hasattr(os, "O_NOFOLLOW"):
        die("NO_ONOFOLLOW")
    if not hasattr(os, "O_CLOEXEC"):
        die("NO_OCLOEXEC")
    if not hasattr(os, "O_EXCL"):
        die("NO_OEXCL")


def write_all(fd: int, data: bytes) -> None:
    view = memoryview(data)
    total = len(data)
    offset = 0
    while offset < total:
        try:
            n = os.write(fd, view[offset:])
        except OSError:
            die("WRITE_FAILED")
        if n <= 0:
            die("WRITE_SHORT")
        offset += n
    if offset != total:
        die("WRITE_INCOMPLETE")


def cmd_init_dir(dir_path: str) -> None:
    require_flags()
    if dir_path != "/tmp/g2b-mongo-v4":
        die("META_DIR_REJECT")
    # Refuse any pre-existing path (including dangling symlink)
    try:
        os.lstat(dir_path)
        die("META_DIR_EXISTS")
    except FileNotFoundError:
        pass
    except OSError:
        die("META_DIR_LSTAT_FAIL")
    try:
        os.mkdir(dir_path, 0o700)
    except FileExistsError:
        die("META_DIR_EXISTS")
    except OSError:
        die("META_DIR_CREATE_FAIL")
    st = os.lstat(dir_path)
    if stat.S_ISLNK(st.st_mode):
        die("META_DIR_SYMLINK")
    if not stat.S_ISDIR(st.st_mode):
        die("META_DIR_NOT_DIR")
    print("OK")


def cmd_init_meta(meta_path: str) -> None:
    require_flags()
    if meta_path != "/tmp/g2b-mongo-v4/probe_debug_meta.txt":
        die("META_PATH_REJECT")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC
    try:
        fd = os.open(meta_path, flags, 0o600)
    except FileExistsError:
        die("META_EXISTS")
    except OSError as e:
        if e.errno in (errno.EEXIST, getattr(errno, "ELOOP", -1)):
            die("META_EXISTS_OR_SYMLINK")
        die("META_CREATE_FAIL")
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            die("META_NOT_REGULAR")
        if st.st_size != 0:
            die("META_NOT_EMPTY")
    finally:
        os.close(fd)
    print("OK")


def cmd_append(meta_path: str, line: str) -> None:
    require_flags()
    if meta_path != "/tmp/g2b-mongo-v4/probe_debug_meta.txt":
        die("META_PATH_REJECT")
    if "\n" in line or "\r" in line:
        die("META_LINE_INVALID")
    flags = os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW | os.O_CLOEXEC
    try:
        fd = os.open(meta_path, flags)
    except OSError as e:
        if e.errno == getattr(errno, "ELOOP", -1):
            die("META_SYMLINK")
        die("META_OPEN_FAIL")
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            die("META_NOT_REGULAR")
        payload = (line + "\n").encode("utf-8")
        write_all(fd, payload)
        os.fsync(fd)
    finally:
        os.close(fd)
    print("OK")


def cmd_stage_dep(src_path: str, dst_path: str) -> None:
    """Copy dependency into exclusive dst under OUT_DIR via fd I/O only."""
    require_flags()
    if not dst_path.startswith("/tmp/g2b-mongo-v4/"):
        die("DEP_DST_REJECT")
    if ".." in dst_path or src_path.endswith("/"):
        die("DEP_PATH_REJECT")
    # Open source without following symlinks
    sflags = os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC
    try:
        sfd = os.open(src_path, sflags)
    except OSError as e:
        if e.errno == getattr(errno, "ELOOP", -1):
            die("DEP_SRC_SYMLINK")
        die("DEP_SRC_OPEN_FAIL")
    try:
        st1 = os.fstat(sfd)
        if not stat.S_ISREG(st1.st_mode):
            die("DEP_SRC_NOT_REGULAR")
        chunks: list[bytes] = []
        while True:
            block = os.read(sfd, 1024 * 1024)
            if block == b"":
                break
            chunks.append(block)
            if sum(len(c) for c in chunks) > st1.st_size + 1024 * 1024:
                die("DEP_SRC_SIZE_ANOMALY")
        data = b"".join(chunks)
        st2 = os.fstat(sfd)
        if (st1.st_dev, st1.st_ino) != (st2.st_dev, st2.st_ino):
            die("DEP_SRC_IDENTITY_CHANGED")
        if st1.st_size != st2.st_size or len(data) != st2.st_size:
            die("DEP_SRC_SIZE_CHANGED")
    finally:
        os.close(sfd)

    dflags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC
    try:
        dfd = os.open(dst_path, dflags, 0o600)
    except FileExistsError:
        die("DEP_DST_EXISTS")
    except OSError as e:
        if e.errno in (errno.EEXIST, getattr(errno, "ELOOP", -1)):
            die("DEP_DST_EXISTS_OR_SYMLINK")
        die("DEP_DST_OPEN_FAIL")
    try:
        st = os.fstat(dfd)
        if not stat.S_ISREG(st.st_mode):
            die("DEP_DST_NOT_REGULAR")
        write_all(dfd, data)
        os.fsync(dfd)
    finally:
        os.close(dfd)
    print("OK")


def main() -> int:
    if len(sys.argv) < 2:
        die("USAGE")
    cmd = sys.argv[1]
    try:
        if cmd == "init-dir" and len(sys.argv) == 3:
            cmd_init_dir(sys.argv[2])
        elif cmd == "init-meta" and len(sys.argv) == 3:
            cmd_init_meta(sys.argv[2])
        elif cmd == "append" and len(sys.argv) == 4:
            cmd_append(sys.argv[2], sys.argv[3])
        elif cmd == "stage-dep" and len(sys.argv) == 4:
            cmd_stage_dep(sys.argv[2], sys.argv[3])
        else:
            die("USAGE")
    except SystemExit:
        raise
    except Exception:
        die("INTERNAL_ERROR")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
