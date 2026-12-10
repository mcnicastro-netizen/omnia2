#!/usr/bin/env python3
"""Secure metadata / dependency I/O for probe_debug V5.1.4.

Path-lock: ONLY /tmp/g2b-mongo-v5-1-4 (no V4 fallback, no env override).
Fail-closed. No network, no MongoDB, no shell, no subprocess.

Commands:
  init-dir <dir>
  init-meta <meta_path>
  append <meta_path> <line>
  stage-dep <src_path> <dst_path>
"""
from __future__ import annotations

import errno
import os
import stat
import sys

ALLOWED_OUT_DIR = "/tmp/g2b-mongo-v5-1-4"
ALLOWED_META_PATH = "/tmp/g2b-mongo-v5-1-4/probe_debug_meta.txt"
ALLOWED_META_BASENAME = "probe_debug_meta.txt"
ALLOWED_STAGE_BASENAMES = frozenset(
    {
        "stdin_probe_staged.js",
        "scrub_staged.py",
        "meta_io_staged.py",
    }
)
FORBIDDEN_ENV = frozenset(
    {
        "G2B_OUT_DIR",
        "G2B_META",
        "G2B_META_PATH",
        "OMNIA_G2B_OUT",
        "OMNIA_G2B_OUT_DIR",
    }
)
V4_OUT_DIR = "/tmp/g2b-mongo-v4"
V4_PRESERVED = "/tmp/g2b-mongo-v4-preserved"
V5_OUT_DIR = "/tmp/g2b-mongo-v5"  # previous generation OUT — reject
V5_1_1_OUT_DIR = "/tmp/g2b-mongo-v5-1-1"  # previous generation OUT — reject
V5_1_2_OUT_DIR = "/tmp/g2b-mongo-v5-1-2"  # previous generation OUT — reject
V5_1_3_OUT_DIR = "/tmp/g2b-mongo-v5-1-3"  # previous generation OUT — reject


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
    if not hasattr(os, "O_NONBLOCK"):
        die("NO_ONONBLOCK")


def reject_env_overrides() -> None:
    for key in FORBIDDEN_ENV:
        if key in os.environ:
            die("ENV_OVERRIDE_REJECT")


def reject_forbidden_targets(path: str) -> None:
    if path == V4_OUT_DIR or path.startswith(V4_OUT_DIR + "/"):
        die("V4_PATH_REJECT")
    if path == V4_PRESERVED or path.startswith(V4_PRESERVED + "/"):
        die("PRESERVED_PATH_REJECT")
    if path == V5_OUT_DIR or path.startswith(V5_OUT_DIR + "/"):
        die("V5_PATH_REJECT")
    if path == V5_1_1_OUT_DIR or path.startswith(V5_1_1_OUT_DIR + "/"):
        die("V5_1_1_PATH_REJECT")
    if path == V5_1_2_OUT_DIR or path.startswith(V5_1_2_OUT_DIR + "/"):
        die("V5_1_2_PATH_REJECT")
    if path == V5_1_3_OUT_DIR or path.startswith(V5_1_3_OUT_DIR + "/"):
        die("V5_1_3_PATH_REJECT")
    if ".." in path.split("/") or ".." in path.split(os.sep):
        die("PATH_TRAVERSAL")
    if "\x00" in path:
        die("PATH_NUL")
    if not path.startswith("/"):
        die("PATH_NOT_ABS")
    if path != "/" and path.endswith("/"):
        die("PATH_TRAILING_SLASH")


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


def assert_exact_out_dir(dir_path: str) -> None:
    reject_forbidden_targets(dir_path)
    if dir_path != ALLOWED_OUT_DIR:
        die("META_DIR_REJECT")


def assert_exact_meta_path(meta_path: str) -> None:
    reject_forbidden_targets(meta_path)
    if meta_path != ALLOWED_META_PATH:
        die("META_PATH_REJECT")
    if os.path.basename(meta_path) != ALLOWED_META_BASENAME:
        die("META_NAME_REJECT")


def cmd_init_dir(dir_path: str) -> None:
    require_flags()
    reject_env_overrides()
    assert_exact_out_dir(dir_path)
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
    if os.path.realpath(dir_path) != ALLOWED_OUT_DIR:
        die("META_DIR_REALPATH_REJECT")
    print("OK")


def cmd_init_meta(meta_path: str) -> None:
    require_flags()
    reject_env_overrides()
    assert_exact_meta_path(meta_path)
    # Parent must already be the locked out dir (created by init-dir)
    parent = os.path.dirname(meta_path)
    if parent != ALLOWED_OUT_DIR:
        die("META_PARENT_REJECT")
    try:
        pst = os.lstat(parent)
    except OSError:
        die("META_PARENT_MISSING")
    if stat.S_ISLNK(pst.st_mode) or not stat.S_ISDIR(pst.st_mode):
        die("META_PARENT_INVALID")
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
        # Partial-write policy: empty exclusive create succeeded; OK only if still empty regula
    finally:
        os.close(fd)
    if os.path.realpath(meta_path) != ALLOWED_META_PATH:
        die("META_REALPATH_REJECT")
    print("OK")


def cmd_append(meta_path: str, line: str) -> None:
    require_flags()
    reject_env_overrides()
    assert_exact_meta_path(meta_path)
    if "\n" in line or "\r" in line:
        die("META_LINE_INVALID")
    # Pre-open lstat + nonblocking open closes FIFO hang / TOCTOU window.
    try:
        st0 = os.lstat(meta_path)
    except FileNotFoundError:
        die("META_NOT_CREATED")
    except OSError:
        die("META_LSTAT_FAIL")
    if stat.S_ISLNK(st0.st_mode):
        die("META_SYMLINK")
    if not stat.S_ISREG(st0.st_mode):
        die("META_NOT_REGULAR")
    flags = (
        os.O_WRONLY
        | os.O_APPEND
        | os.O_NOFOLLOW
        | os.O_CLOEXEC
        | os.O_NONBLOCK
    )
    try:
        fd = os.open(meta_path, flags)
    except FileNotFoundError:
        die("META_NOT_CREATED")
    except OSError as e:
        en = e.errno
        if en == getattr(errno, "ELOOP", -1):
            die("META_SYMLINK")
        # Linux: O_WRONLY|O_NONBLOCK on FIFO with no reader -> ENXIO
        if en == getattr(errno, "ENXIO", -1):
            die("META_OPEN_ENXIO")
        if en == getattr(errno, "EAGAIN", -1):
            die("META_OPEN_EAGAIN")
        if en == getattr(errno, "EWOULDBLOCK", -1) and errno.EWOULDBLOCK != errno.EAGAIN:
            die("META_OPEN_EWOULDBLOCK")
        die("META_OPEN_FAIL")
    try:
        st = os.fstat(fd)
        if stat.S_ISLNK(st.st_mode):
            die("META_SYMLINK")
        if not stat.S_ISREG(st.st_mode):
            die("META_NOT_REGULAR")
        if stat.S_ISFIFO(st.st_mode) or stat.S_ISSOCK(st.st_mode) or stat.S_ISCHR(st.st_mode) or stat.S_ISBLK(st.st_mode) or stat.S_ISDIR(st.st_mode):
            die("META_SPECIAL")
        if (st.st_dev, st.st_ino) != (st0.st_dev, st0.st_ino):
            die("META_IDENTITY_CHANGED")
        # Defend against inode-number reuse after unlink+create (common on some FS):
        # size/mtime/ctime must still match the pre-open lstat snapshot.
        if st.st_size != st0.st_size:
            die("META_SIZE_CHANGED")
        if getattr(st, "st_mtime_ns", st.st_mtime) != getattr(st0, "st_mtime_ns", st0.st_mtime):
            die("META_MTIME_CHANGED")
        if getattr(st, "st_ctime_ns", st.st_ctime) != getattr(st0, "st_ctime_ns", st0.st_ctime):
            die("META_CTIME_CHANGED")
        # Drop NONBLOCK for the short append write on the verified regular fd.
        try:
            import fcntl

            cur = fcntl.fcntl(fd, fcntl.F_GETFL)
            fcntl.fcntl(fd, fcntl.F_SETFL, cur & ~os.O_NONBLOCK)
        except OSError:
            die("META_FCNTL_FAIL")
        payload = (line + "\n").encode("utf-8")
        write_all(fd, payload)
        os.fsync(fd)
    finally:
        os.close(fd)
    print("OK")


def cmd_stage_dep(src_path: str, dst_path: str) -> None:
    require_flags()
    reject_env_overrides()
    reject_forbidden_targets(src_path)
    reject_forbidden_targets(dst_path)
    if not dst_path.startswith(ALLOWED_OUT_DIR + "/"):
        die("DEP_DST_REJECT")
    base = os.path.basename(dst_path)
    if base not in ALLOWED_STAGE_BASENAMES:
        die("DEP_NAME_REJECT")
    if dst_path != f"{ALLOWED_OUT_DIR}/{base}":
        die("DEP_DST_REJECT")
    if src_path.endswith("/"):
        die("DEP_PATH_REJECT")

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
        st_after = os.fstat(dfd)
        if st_after.st_size != len(data):
            die("DEP_DST_SIZE_MISMATCH")
    finally:
        os.close(dfd)
    if not os.path.realpath(dst_path).startswith(ALLOWED_OUT_DIR + "/"):
        die("DEP_DST_REALPATH_REJECT")
    print("OK")


def main() -> int:
    reject_env_overrides()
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
