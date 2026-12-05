#!/usr/bin/env python3
"""Fix cmd_append: lstat before open to avoid FIFO hang (V5.1.1 only)."""
from pathlib import Path

p = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/g2b_mongo_ro_meta_io_v5_1_1.py")
t = p.read_text(encoding="utf-8")
old = '''def cmd_append(meta_path: str, line: str) -> None:
    require_flags()
    reject_env_overrides()
    assert_exact_meta_path(meta_path)
    if "\\n" in line or "\\r" in line:
        die("META_LINE_INVALID")
    flags = os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW | os.O_CLOEXEC
    try:
        fd = os.open(meta_path, flags)
    except FileNotFoundError:
        die("META_NOT_CREATED")
    except OSError as e:
        if e.errno == getattr(errno, "ELOOP", -1):
            die("META_SYMLINK")
        die("META_OPEN_FAIL")
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            die("META_NOT_REGULAR")
        if stat.S_ISFIFO(st.st_mode) or stat.S_ISCHR(st.st_mode) or stat.S_ISBLK(st.st_mode):
            die("META_SPECIAL")
'''
new = '''def cmd_append(meta_path: str, line: str) -> None:
    require_flags()
    reject_env_overrides()
    assert_exact_meta_path(meta_path)
    if "\\n" in line or "\\r" in line:
        die("META_LINE_INVALID")
    # Pre-open lstat: refuse FIFO/special without blocking on open().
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
    flags = os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW | os.O_CLOEXEC
    try:
        fd = os.open(meta_path, flags)
    except FileNotFoundError:
        die("META_NOT_CREATED")
    except OSError as e:
        if e.errno == getattr(errno, "ELOOP", -1):
            die("META_SYMLINK")
        die("META_OPEN_FAIL")
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            die("META_NOT_REGULAR")
        if (st.st_dev, st.st_ino) != (st0.st_dev, st0.st_ino):
            die("META_IDENTITY_CHANGED")
'''
if old not in t:
    raise SystemExit("APPEND_BLOCK_MISSING")
t = t.replace(old, new, 1)
data = t.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
if b"\r" in data:
    raise SystemExit("CR")
if not data.endswith(b"\n"):
    data += b"\n"
p.write_bytes(data)
import hashlib
print("FIXED_META", len(data), hashlib.sha256(data).hexdigest())
