#!/usr/bin/env python3
"""Generate V5.1.2 LF-only artifacts from immutable V5.1.1 sources (read-only)."""
from __future__ import annotations

import hashlib
from pathlib import Path

BASE = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")


def lf(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if not text.endswith("\n"):
        text += "\n"
    if "\r" in text or "\x00" in text:
        raise SystemExit("CR_OR_NUL")
    return text


def write_lf(name: str, text: str) -> str:
    data = lf(text).encode("utf-8")
    if b"\r" in data:
        raise SystemExit(f"CR_IN_{name}")
    (BASE / name).write_bytes(data)
    h = hashlib.sha256(data).hexdigest()
    print(f"WROTE {name} bytes={len(data)} sha={h}")
    return h


def main() -> None:
    # --- meta_io ---
    meta = lf((BASE / "g2b_mongo_ro_meta_io_v5_1_1.py").read_text(encoding="utf-8"))
    meta = meta.replace("for probe_debug V5.1.1.", "for probe_debug V5.1.2.")
    meta = meta.replace(
        "Path-lock: ONLY /tmp/g2b-mongo-v5-1-1 ",
        "Path-lock: ONLY /tmp/g2b-mongo-v5-1-2 ",
    )
    old_const = (
        'ALLOWED_OUT_DIR = "/tmp/g2b-mongo-v5-1-1"\n'
        'ALLOWED_META_PATH = "/tmp/g2b-mongo-v5-1-1/probe_debug_meta.txt"\n'
    )
    new_const = (
        'ALLOWED_OUT_DIR = "/tmp/g2b-mongo-v5-1-2"\n'
        'ALLOWED_META_PATH = "/tmp/g2b-mongo-v5-1-2/probe_debug_meta.txt"\n'
    )
    if old_const not in meta:
        raise SystemExit("META_CONST_MISSING")
    meta = meta.replace(old_const, new_const)

    old_v = (
        'V4_OUT_DIR = "/tmp/g2b-mongo-v4"\n'
        'V4_PRESERVED = "/tmp/g2b-mongo-v4-preserved"\n'
        'V5_OUT_DIR = "/tmp/g2b-mongo-v5"  # previous generation OUT — reject\n'
    )
    new_v = (
        'V4_OUT_DIR = "/tmp/g2b-mongo-v4"\n'
        'V4_PRESERVED = "/tmp/g2b-mongo-v4-preserved"\n'
        'V5_OUT_DIR = "/tmp/g2b-mongo-v5"  # previous generation OUT — reject\n'
        'V5_1_1_OUT_DIR = "/tmp/g2b-mongo-v5-1-1"  # previous generation OUT — reject\n'
    )
    if old_v not in meta:
        raise SystemExit("META_V_MISSING")
    meta = meta.replace(old_v, new_v)

    old_rej = (
        '    if path == V5_OUT_DIR or path.startswith(V5_OUT_DIR + "/"):\n'
        '        die("V5_PATH_REJECT")\n'
    )
    new_rej = (
        '    if path == V5_OUT_DIR or path.startswith(V5_OUT_DIR + "/"):\n'
        '        die("V5_PATH_REJECT")\n'
        '    if path == V5_1_1_OUT_DIR or path.startswith(V5_1_1_OUT_DIR + "/"):\n'
        '        die("V5_1_1_PATH_REJECT")\n'
    )
    if old_rej not in meta:
        raise SystemExit("META_REJ_MISSING")
    meta = meta.replace(old_rej, new_rej, 1)

    old_flags = (
        "def require_flags() -> None:\n"
        '    if not hasattr(os, "O_NOFOLLOW"):\n'
        '        die("NO_ONOFOLLOW")\n'
        '    if not hasattr(os, "O_CLOEXEC"):\n'
        '        die("NO_OCLOEXEC")\n'
        '    if not hasattr(os, "O_EXCL"):\n'
        '        die("NO_OEXCL")\n'
    )
    new_flags = (
        "def require_flags() -> None:\n"
        '    if not hasattr(os, "O_NOFOLLOW"):\n'
        '        die("NO_ONOFOLLOW")\n'
        '    if not hasattr(os, "O_CLOEXEC"):\n'
        '        die("NO_OCLOEXEC")\n'
        '    if not hasattr(os, "O_EXCL"):\n'
        '        die("NO_OEXCL")\n'
        '    if not hasattr(os, "O_NONBLOCK"):\n'
        '        die("NO_ONONBLOCK")\n'
    )
    if old_flags not in meta:
        raise SystemExit("META_FLAGS_MISSING")
    meta = meta.replace(old_flags, new_flags, 1)

    old_append = '''def cmd_append(meta_path: str, line: str) -> None:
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
        payload = (line + "\\n").encode("utf-8")
        write_all(fd, payload)
        os.fsync(fd)
    finally:
        os.close(fd)
    print("OK")
'''
    # Fix escapes: in source file the content has real \n in quotes as backslash-n
    old_append = (
        "def cmd_append(meta_path: str, line: str) -> None:\n"
        "    require_flags()\n"
        "    reject_env_overrides()\n"
        "    assert_exact_meta_path(meta_path)\n"
        '    if "\\n" in line or "\\r" in line:\n'
        '        die("META_LINE_INVALID")\n'
        "    # Pre-open lstat: refuse FIFO/special without blocking on open().\n"
        "    try:\n"
        "        st0 = os.lstat(meta_path)\n"
        "    except FileNotFoundError:\n"
        '        die("META_NOT_CREATED")\n'
        "    except OSError:\n"
        '        die("META_LSTAT_FAIL")\n'
        "    if stat.S_ISLNK(st0.st_mode):\n"
        '        die("META_SYMLINK")\n'
        "    if not stat.S_ISREG(st0.st_mode):\n"
        '        die("META_NOT_REGULAR")\n'
        "    flags = os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW | os.O_CLOEXEC\n"
        "    try:\n"
        "        fd = os.open(meta_path, flags)\n"
        "    except FileNotFoundError:\n"
        '        die("META_NOT_CREATED")\n'
        "    except OSError as e:\n"
        '        if e.errno == getattr(errno, "ELOOP", -1):\n'
        '            die("META_SYMLINK")\n'
        '        die("META_OPEN_FAIL")\n'
        "    try:\n"
        "        st = os.fstat(fd)\n"
        "        if not stat.S_ISREG(st.st_mode):\n"
        '            die("META_NOT_REGULAR")\n'
        "        if (st.st_dev, st.st_ino) != (st0.st_dev, st0.st_ino):\n"
        '            die("META_IDENTITY_CHANGED")\n'
        '        payload = (line + "\\n").encode("utf-8")\n'
        "        write_all(fd, payload)\n"
        "        os.fsync(fd)\n"
        "    finally:\n"
        "        os.close(fd)\n"
        '    print("OK")\n'
    )
    new_append = (
        "def cmd_append(meta_path: str, line: str) -> None:\n"
        "    require_flags()\n"
        "    reject_env_overrides()\n"
        "    assert_exact_meta_path(meta_path)\n"
        '    if "\\n" in line or "\\r" in line:\n'
        '        die("META_LINE_INVALID")\n'
        "    # Pre-open lstat + nonblocking open closes FIFO hang / TOCTOU window.\n"
        "    try:\n"
        "        st0 = os.lstat(meta_path)\n"
        "    except FileNotFoundError:\n"
        '        die("META_NOT_CREATED")\n'
        "    except OSError:\n"
        '        die("META_LSTAT_FAIL")\n'
        "    if stat.S_ISLNK(st0.st_mode):\n"
        '        die("META_SYMLINK")\n'
        "    if not stat.S_ISREG(st0.st_mode):\n"
        '        die("META_NOT_REGULAR")\n'
        "    flags = (\n"
        "        os.O_WRONLY\n"
        "        | os.O_APPEND\n"
        "        | os.O_NOFOLLOW\n"
        "        | os.O_CLOEXEC\n"
        "        | os.O_NONBLOCK\n"
        "    )\n"
        "    try:\n"
        "        fd = os.open(meta_path, flags)\n"
        "    except FileNotFoundError:\n"
        '        die("META_NOT_CREATED")\n'
        "    except OSError as e:\n"
        "        en = e.errno\n"
        '        if en == getattr(errno, "ELOOP", -1):\n'
        '            die("META_SYMLINK")\n'
        "        # Linux: O_WRONLY|O_NONBLOCK on FIFO with no reader -> ENXIO\n"
        '        if en == getattr(errno, "ENXIO", -1):\n'
        '            die("META_OPEN_ENXIO")\n'
        '        if en == getattr(errno, "EAGAIN", -1):\n'
        '            die("META_OPEN_EAGAIN")\n'
        '        if en == getattr(errno, "EWOULDBLOCK", -1) and errno.EWOULDBLOCK != errno.EAGAIN:\n'
        '            die("META_OPEN_EWOULDBLOCK")\n'
        '        die("META_OPEN_FAIL")\n'
        "    try:\n"
        "        st = os.fstat(fd)\n"
        "        if stat.S_ISLNK(st.st_mode):\n"
        '            die("META_SYMLINK")\n'
        "        if not stat.S_ISREG(st.st_mode):\n"
        '            die("META_NOT_REGULAR")\n'
        "        if stat.S_ISFIFO(st.st_mode) or stat.S_ISSOCK(st.st_mode) or stat.S_ISCHR(st.st_mode) or stat.S_ISBLK(st.st_mode) or stat.S_ISDIR(st.st_mode):\n"
        '            die("META_SPECIAL")\n'
        "        if (st.st_dev, st.st_ino) != (st0.st_dev, st0.st_ino):\n"
        '            die("META_IDENTITY_CHANGED")\n'
        "        # Drop NONBLOCK for the short append write on the verified regular fd.\n"
        "        try:\n"
        "            import fcntl\n"
        "\n"
        "            cur = fcntl.fcntl(fd, fcntl.F_GETFL)\n"
        "            fcntl.fcntl(fd, fcntl.F_SETFL, cur & ~os.O_NONBLOCK)\n"
        "        except OSError:\n"
        '            die("META_FCNTL_FAIL")\n'
        '        payload = (line + "\\n").encode("utf-8")\n'
        "        write_all(fd, payload)\n"
        "        os.fsync(fd)\n"
        "    finally:\n"
        "        os.close(fd)\n"
        '    print("OK")\n'
    )
    if old_append not in meta:
        # debug
        idx = meta.find("def cmd_append")
        raise SystemExit(f"META_APPEND_MISSING idx={idx} snippet={meta[idx:idx+200]!r}")
    meta = meta.replace(old_append, new_append, 1)
    write_lf("g2b_mongo_ro_meta_io_v5_1_2.py", meta)

    # --- telemetry ---
    tel = lf((BASE / "g2b_mongo_ro_load_telemetry_v5_1_1.py").read_text(encoding="utf-8"))
    tel = tel.replace("gate V5.1.1", "gate V5.1.2")
    tel = tel.replace(
        "ALLOWED_OUT_DIR is /tmp/g2b-mongo-v5-1-1 only",
        "ALLOWED_OUT_DIR is /tmp/g2b-mongo-v5-1-2 only",
    )
    tel = tel.replace(
        'ALLOWED_OUT_DIR = "/tmp/g2b-mongo-v5-1-1"',
        'ALLOWED_OUT_DIR = "/tmp/g2b-mongo-v5-1-2"',
    )
    tel = tel.replace(
        'ALLOWED_META = "/tmp/g2b-mongo-v5-1-1/probe_debug_meta.txt"',
        'ALLOWED_META = "/tmp/g2b-mongo-v5-1-2/probe_debug_meta.txt"',
    )
    old_tv = (
        'V4_OUT_DIR = "/tmp/g2b-mongo-v4"\n'
        'V4_PRESERVED = "/tmp/g2b-mongo-v4-preserved"\n'
        'V5_OUT_DIR = "/tmp/g2b-mongo-v5"  # previous generation OUT — reject\n'
    )
    new_tv = (
        'V4_OUT_DIR = "/tmp/g2b-mongo-v4"\n'
        'V4_PRESERVED = "/tmp/g2b-mongo-v4-preserved"\n'
        'V5_OUT_DIR = "/tmp/g2b-mongo-v5"  # previous generation OUT — reject\n'
        'V5_1_1_OUT_DIR = "/tmp/g2b-mongo-v5-1-1"  # previous generation OUT — reject\n'
    )
    if old_tv not in tel:
        raise SystemExit("TEL_V_MISSING")
    tel = tel.replace(old_tv, new_tv)
    old_tr = (
        '    if path == V5_OUT_DIR or path.startswith(V5_OUT_DIR + "/"):\n'
        '        raise TelemetryError("V5_PATH_REJECT")\n'
    )
    new_tr = (
        '    if path == V5_OUT_DIR or path.startswith(V5_OUT_DIR + "/"):\n'
        '        raise TelemetryError("V5_PATH_REJECT")\n'
        '    if path == V5_1_1_OUT_DIR or path.startswith(V5_1_1_OUT_DIR + "/"):\n'
        '        raise TelemetryError("V5_1_1_PATH_REJECT")\n'
    )
    if old_tr not in tel:
        raise SystemExit("TEL_REJ_MISSING")
    tel = tel.replace(old_tr, new_tr)
    tel = tel.replace(
        'description="G2-B load telemetry V5.1.1"',
        'description="G2-B load telemetry V5.1.2"',
    )
    tel = tel.replace("_g2b_scrub_v5_1_1_dep", "_g2b_scrub_v5_1_2_dep")
    # require O_NONBLOCK in telemetry require_flags too for consistency
    tel = tel.replace(
        '    for name in ("O_NOFOLLOW", "O_CLOEXEC", "O_EXCL"):\n',
        '    for name in ("O_NOFOLLOW", "O_CLOEXEC", "O_EXCL", "O_NONBLOCK"):\n',
        1,
    )
    write_lf("g2b_mongo_ro_load_telemetry_v5_1_2.py", tel)

    # --- probe ---
    sh = lf((BASE / "probe_debug_v5_1_1.sh").read_text(encoding="utf-8"))
    sh = sh.replace("V5.1.1 local mongosh", "V5.1.2 local mongosh")
    sh = sh.replace("path-locked to /tmp/g2b-mongo-v5-1-1.", "path-locked to /tmp/g2b-mongo-v5-1-2.")
    sh = sh.replace("g2b_mongo_ro_meta_io_v5_1_1.py", "g2b_mongo_ro_meta_io_v5_1_2.py")
    sh = sh.replace("g2b_mongo_ro_load_telemetry_v5_1_1.py", "g2b_mongo_ro_load_telemetry_v5_1_2.py")
    sh = sh.replace("/tmp/g2b-mongo-v5-1-1/", "/tmp/g2b-mongo-v5-1-2/")
    sh = sh.replace("OUT_DIR=/tmp/g2b-mongo-v5-1-1\n", "OUT_DIR=/tmp/g2b-mongo-v5-1-2\n")
    sh = sh.replace(
        '[[ "$OUT_DIR" == "/tmp/g2b-mongo-v5-1-1" ]]',
        '[[ "$OUT_DIR" == "/tmp/g2b-mongo-v5-1-2" ]]',
    )
    sh = sh.replace(
        '[[ "$OUT_META" == "/tmp/g2b-mongo-v5-1-2/probe_debug_meta.txt" ]]',
        '[[ "$OUT_META" == "/tmp/g2b-mongo-v5-1-2/probe_debug_meta.txt" ]]',
    )
    old_case = (
        'case "$OUT_DIR" in\n'
        "  /tmp/g2b-mongo-v4|/tmp/g2b-mongo-v4/*|/tmp/g2b-mongo-v4-preserved|/tmp/g2b-mongo-v4-preserved/*)\n"
        '    die "V4_PATH_REJECT"\n'
        "    ;;\n"
        "  /tmp/g2b-mongo-v5|/tmp/g2b-mongo-v5/*)\n"
        '    die "V5_PATH_REJECT"\n'
        "    ;;\n"
        "esac"
    )
    new_case = (
        'case "$OUT_DIR" in\n'
        "  /tmp/g2b-mongo-v4|/tmp/g2b-mongo-v4/*|/tmp/g2b-mongo-v4-preserved|/tmp/g2b-mongo-v4-preserved/*)\n"
        '    die "V4_PATH_REJECT"\n'
        "    ;;\n"
        "  /tmp/g2b-mongo-v5|/tmp/g2b-mongo-v5/*)\n"
        '    die "V5_PATH_REJECT"\n'
        "    ;;\n"
        "  /tmp/g2b-mongo-v5-1-1|/tmp/g2b-mongo-v5-1-1/*)\n"
        '    die "V5_1_1_PATH_REJECT"\n'
        "    ;;\n"
        "esac"
    )
    if old_case not in sh:
        raise SystemExit("PROBE_CASE_MISSING")
    sh = sh.replace(old_case, new_case)
    # leftover bare v5-1-1 only in reject case
    for i, line in enumerate(sh.splitlines(), 1):
        if "/tmp/g2b-mongo-v5-1-1" in line and "V5_1_1_PATH_REJECT" not in line and not line.strip().startswith(
            "/tmp/g2b-mongo-v5-1-1|/tmp/g2b-mongo-v5-1-1/*)"
        ):
            raise SystemExit(f"PROBE_LEFTOVER_V511 line {i}: {line}")
    write_lf("probe_debug_v5_1_2.sh", sh)
    print("CORE_OK")


if __name__ == "__main__":
    main()
