#!/usr/bin/env python3
"""Adversarial tests for static_check_helpers_v6 — synthetic sources only."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import static_check_helpers_v6 as v6  # noqa: E402


def case(cid: str, prop: str, expected: str, actual: str) -> dict:
    return {
        "id": cid,
        "property": prop,
        "expected": expected,
        "actual": actual,
        "result": "PASS" if expected == actual else "FAIL",
    }


# --- sources ---
S_OK = '''
import os, stat
def read_it(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW
    fd = os.open(str(path), flags)
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise SystemExit(1)
        _ = os.read(fd, 10)
    finally:
        os.close(fd)
'''

S_FSTAT_OTHER = '''
import os
def read_it(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW
    fd = os.open(str(path), flags)
    other = 3
    os.fstat(other)
    os.close(fd)
'''

S_READ_OTHER = '''
import os
def read_it(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW
    fd = os.open(str(path), flags)
    other = 3
    os.read(other, 10)
    os.close(fd)
'''

S_WRITE_OTHER = '''
import os
def write_all(fd, data):
    os.write(fd, data)
def open_excl_write(path, data):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    fd = os.open(str(path), flags, 0o600)
    other = 3
    write_all(other, data)
    os.close(fd)
'''

S_FSYNC_OTHER = '''
import os
def open_excl_write(path, data):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    fd = os.open(str(path), flags, 0o600)
    other = 3
    os.fsync(other)
    os.close(fd)
'''

S_REOPEN = '''
import os
def read_it(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW
    fd = os.open(str(path), flags)
    os.fstat(fd)
    flags2 = os.O_RDONLY  # unsafe second open
    fd = os.open(str(path), flags2)
    os.read(fd, 10)
    os.close(fd)
'''

S_REASSIGN = '''
import os
def read_it(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW
    fd = os.open(str(path), flags)
    os.fstat(fd)
    fd = 99
    os.read(fd, 10)
'''

S_CLOSE_BEFORE = '''
import os
def read_it(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW
    fd = os.open(str(path), flags)
    os.close(fd)
    os.read(fd, 10)
'''

S_CLOSE_COND = '''
import os
def read_it(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW
    fd = os.open(str(path), flags)
    os.fstat(fd)
    _ = os.read(fd, 10)
    if path:
        os.close(fd)
'''

S_CLOSE_WRONG = '''
import os
def read_it(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW
    fd = os.open(str(path), flags)
    other = 3
    try:
        os.fstat(fd)
        _ = os.read(fd, 10)
    finally:
        os.close(other)
'''

S_FSYNC_BRANCH = '''
import os, stat
def open_excl_write(path, data):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    fd = os.open(str(path), flags, 0o600)
    try:
        st = os.fstat(fd)
        write_all(fd, data)
        if path:
            os.fsync(fd)
    finally:
        os.close(fd)
def write_all(fd, data):
    os.write(fd, data)
'''

S_FSTAT_BRANCH = '''
import os
def read_it(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW
    fd = os.open(str(path), flags)
    if path:
        os.fstat(fd)
    _ = os.read(fd, 10)
    os.close(fd)
'''

S_EARLY_RETURN = '''
import os
def read_it(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW
    fd = os.open(str(path), flags)
    return None
    os.fstat(fd)
    _ = os.read(fd, 10)
    os.close(fd)
'''

S_EXC_NO_FINALLY = '''
import os
def read_it(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW
    fd = os.open(str(path), flags)
    os.fstat(fd)
    _ = os.read(fd, 10)
    # no close / finally
'''

S_ALIAS_OPEN = '''
import os
def read_it(path):
    opener = os.open
    flags = os.O_RDONLY | os.O_NOFOLLOW
    fd = opener(str(path), flags)
    try:
        os.fstat(fd)
        _ = os.read(fd, 10)
    finally:
        os.close(fd)
'''

S_ALIAS_FD = '''
import os
def read_it(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW
    fd = os.open(str(path), flags)
    x = fd
    try:
        os.fstat(x)
        _ = os.read(x, 10)
    finally:
        os.close(x)
'''

S_HELPER_OPEN = '''
import os
def helper(path, flags):
    return os.open(path, flags)
def read_it(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW
    fd = helper(str(path), flags)
    try:
        os.fstat(fd)
        _ = os.read(fd, 10)
    finally:
        os.close(fd)
'''

S_FLAGS_KW = '''
import os
def read_it(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW
    fd = os.open(str(path), flags=flags)
    try:
        os.fstat(fd)
        _ = os.read(fd, 10)
    finally:
        os.close(fd)
'''

S_ELOOP_GETATTR = '''
import os, errno
def open_excl_write(path, data):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    try:
        fd = os.open(str(path), flags, 0o600)
    except OSError as e:
        if e.errno in (errno.EEXIST, getattr(errno, "ELOOP", -1)):
            raise SystemExit(1)
        raise
    os.close(fd)
'''

S_ELOOP_ABSENT = '''
import os, errno
def open_excl_write(path, data):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    try:
        fd = os.open(str(path), flags, 0o600)
    except FileExistsError:
        raise SystemExit(1)
    os.close(fd)
'''

S_NESTED = '''
import os
def read_it(path):
    flags = os.O_RDONLY
    def read_it(path):
        flags = os.O_RDONLY | os.O_NOFOLLOW
        fd = os.open(str(path), flags)
        os.close(fd)
    fd = os.open(str(path), flags)
    os.close(fd)
'''

S_IF_FALSE = '''
import os
def read_it(path):
    flags = os.O_RDONLY
    if False:
        flags = flags | os.O_NOFOLLOW
    fd = os.open(str(path), flags)
    os.close(fd)
'''

S_FLAG_OVERWRITE = '''
import os
def read_it(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW
    flags = os.O_RDONLY
    fd = os.open(str(path), flags)
    os.close(fd)
'''

S_HASATTR = '''
import os
def read_it(path):
    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(str(path), flags)
    os.close(fd)
'''


def expect_in(actual: str, allowed: set[str]) -> str:
    return actual if actual in allowed else f"GOT:{actual}"


def main() -> int:
    rows: list[dict] = []

    rows.append(case("T01", "FD corretto fstat+read+close_finally", "PASS",
                     v6.prove_fd_chain(S_OK, "read_it", need_fstat=True, need_read=True, need_close_finally=True)))
    rows.append(case("T02", "fstat FD differente", "FAIL",
                     v6.prove_fd_chain(S_FSTAT_OTHER, "read_it", need_fstat=True)))
    rows.append(case("T03", "read FD differente", "FAIL",
                     v6.prove_fd_chain(S_READ_OTHER, "read_it", need_read=True)))
    rows.append(case("T04", "write_all FD differente", "FAIL",
                     v6.prove_fd_chain(S_WRITE_OTHER, "open_excl_write", need_write_all=True)))
    rows.append(case("T05", "fsync FD differente", "FAIL",
                     v6.prove_fd_chain(S_FSYNC_OTHER, "open_excl_write", need_fsync=True)))

    # T06 second open — never PASS for combined fstat+read
    a6 = v6.prove_fd_chain(S_REOPEN, "read_it", need_fstat=True, need_read=True)
    rows.append(case("T06", "secondo os.open riuso nome — mai PASS", "PASS",
                     "PASS" if a6 in ("FAIL", "UNVERIFIED") else f"BAD:{a6}"))

    a7 = v6.prove_fd_chain(S_REASSIGN, "read_it", need_fstat=True, need_read=True)
    rows.append(case("T07", "riassegnazione FD nessuna eredità", "PASS",
                     "PASS" if a7 in ("FAIL", "UNVERIFIED") else f"BAD:{a7}"))

    rows.append(case("T08", "close prima di I/O", "FAIL",
                     v6.prove_fd_chain(S_CLOSE_BEFORE, "read_it", need_read=True)))

    a9 = v6.prove_fd_chain(S_CLOSE_COND, "read_it", need_fstat=True, need_read=True, need_close_finally=True)
    rows.append(case("T09", "close solo condizionale", "PASS",
                     "PASS" if a9 in ("FAIL", "UNVERIFIED") else f"BAD:{a9}"))

    rows.append(case("T10", "close descriptor sbagliato in finally", "FAIL",
                     v6.prove_fd_chain(S_CLOSE_WRONG, "read_it", need_fstat=True, need_read=True, need_close_finally=True)))

    a11 = v6.prove_fd_chain(S_FSYNC_BRANCH, "open_excl_write", need_fstat=True, need_write_all=True, need_fsync=True, need_close_finally=True)
    rows.append(case("T11", "fsync solo in un ramo", "PASS",
                     "PASS" if a11 in ("FAIL", "UNVERIFIED") else f"BAD:{a11}"))

    a12 = v6.prove_fd_chain(S_FSTAT_BRANCH, "read_it", need_fstat=True, need_read=True)
    rows.append(case("T12", "fstat solo in un ramo", "PASS",
                     "PASS" if a12 in ("FAIL", "UNVERIFIED") else f"BAD:{a12}"))

    a13 = v6.prove_fd_chain(S_EARLY_RETURN, "read_it", need_fstat=True, need_read=True, need_close_finally=True)
    rows.append(case("T13", "return anticipato", "PASS",
                     "PASS" if a13 in ("FAIL", "UNVERIFIED") else f"BAD:{a13}"))

    a14 = v6.prove_fd_chain(S_EXC_NO_FINALLY, "read_it", need_fstat=True, need_read=True, need_close_finally=True)
    rows.append(case("T14", "cleanup non dimostrabile", "PASS",
                     "PASS" if a14 in ("FAIL", "UNVERIFIED") else f"BAD:{a14}"))

    a15 = v6.prove_fd_chain(S_ALIAS_OPEN, "read_it", need_fstat=True, need_read=True, need_close_finally=True)
    rows.append(case("T15", "alias os.open → UNVERIFIED mai PASS", "UNVERIFIED",
                     a15 if a15 != "PASS" else "BAD:PASS"))
    # stricter: must be UNVERIFIED
    rows[-1] = case("T15", "alias os.open → UNVERIFIED", "UNVERIFIED", a15)

    a16 = v6.prove_fd_chain(S_ALIAS_FD, "read_it", need_fstat=True, need_read=True, need_close_finally=True)
    rows.append(case("T16", "alias FD → UNVERIFIED", "UNVERIFIED", a16))

    a17 = v6.prove_fd_chain(S_HELPER_OPEN, "read_it", need_fstat=True, need_read=True, need_close_finally=True)
    rows.append(case("T17", "open in helper → UNVERIFIED", "UNVERIFIED", a17))

    a18 = v6.prove_open_flags(S_FLAGS_KW, "read_it", ["O_RDONLY", "O_NOFOLLOW"])
    # supported → PASS, or UNVERIFIED — never silent FAIL if flags present via kw
    rows.append(case("T18", "flags= keyword supportato o UNVERIFIED", "PASS",
                     "PASS" if a18 in ("PASS", "UNVERIFIED") else f"BAD:{a18}"))
    # Prefer documenting actual
    rows[-1]["actual_raw"] = a18

    rows.append(case("T19", "getattr ELOOP riconosciuto", "PASS",
                     "PASS" if v6.function_has_eloop(S_ELOOP_GETATTR, "open_excl_write") else "FAIL"))
    rows.append(case("T20", "ELOOP assente → False", "PASS",
                     "PASS" if not v6.function_has_eloop(S_ELOOP_ABSENT, "open_excl_write") else "FAIL"))

    # T21 / T22 exit codes via subprocess on synthetic harness — use mini scripts
    # T21: force critical UNVERIFIED by analyzing alias-only module through prove API already;
    # exit code of checker on missing critical: craft by running checker with env — instead test compute via temporary?
    # Spec: only UNVERIFIED critical → exit 2. We simulate by invoking prove results + documenting
    # Run checker on V4 for T22; for T21 inject via a tiny inline check of compute_exit logic
    v6.results.clear()
    v6.record("B", "install_read_source_secure", "UNVERIFIED", "sim", critical=True)
    ec21 = v6.compute_exit()
    rows.append(case("T21", "solo UNVERIFIED critici → exit 2", "2", str(ec21)))

    v6.results.clear()
    for name in sorted(v6.CRITICAL_NAMES):
        v6.record("B", name, "PASS", "sim", critical=True)
    ec22 = v6.compute_exit()
    rows.append(case("T22", "tutti critici PASS → exit 0", "0", str(ec22)))

    rows.append(case("T23", "nested omonima outer senza NOFOLLOW", "FAIL",
                     v6.prove_open_flags(S_NESTED, "read_it", ["O_NOFOLLOW"])))
    rows.append(case("T24", "if False non prova NOFOLLOW", "FAIL",
                     v6.prove_open_flags(S_IF_FALSE, "read_it", ["O_NOFOLLOW"])))
    rows.append(case("T25", "riassegnazione flag", "FAIL",
                     v6.prove_open_flags(S_FLAG_OVERWRITE, "read_it", ["O_NOFOLLOW"])))
    cls = v6.nofollow_classification(S_HASATTR, "read_it")
    rows.append(case("T26", "hasattr → HASATTR_GUARDED non UNCONDITIONAL", "PASS",
                     "PASS" if cls == "HASATTR_GUARDED" else f"BAD:{cls}"))

    print("ADVERSARIAL_TEST_MATRIX_V6")
    fail_n = pass_n = 0
    for r in rows:
        print(f"{r['result']}\t{r['id']}\texpected={r['expected']}\tactual={r['actual']}\t{r['property']}")
        if r["result"] == "PASS":
            pass_n += 1
        else:
            fail_n += 1
    print(f"SUMMARY\tPASS={pass_n}\tFAIL={fail_n}\tTOTAL={len(rows)}")
    return 0 if fail_n == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
