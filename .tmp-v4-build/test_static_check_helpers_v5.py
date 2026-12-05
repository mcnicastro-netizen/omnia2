#!/usr/bin/env python3
"""Adversarial unit tests for static_check_helpers_v5 (synthetic sources only).

Does NOT import or execute install_lf / probe / meta_io / runner / suite.
"""
from __future__ import annotations

import sys
from pathlib import Path

# Load V5 checker as a module from the same directory
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import static_check_helpers_v5 as v5  # noqa: E402


def run_case(case_id: str, property_name: str, expected: str, actual: str) -> dict:
    ok = expected == actual
    return {
        "id": case_id,
        "property": property_name,
        "expected": expected,
        "actual": actual,
        "result": "PASS" if ok else "FAIL",
    }


# ---------------------------------------------------------------------------
# Positive synthetic sources
# ---------------------------------------------------------------------------

POS1 = '''
import os, stat
def read_source_secure(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW
    fd = os.open(str(path), flags)
    try:
        st1 = os.fstat(fd)
        if not stat.S_ISREG(st1.st_mode):
            raise SystemExit(1)
        data = os.read(fd, 4096)
        st2 = os.fstat(fd)
        if (st1.st_dev, st1.st_ino) != (st2.st_dev, st2.st_ino):
            raise SystemExit(1)
        if st1.st_size != st2.st_size:
            raise SystemExit(1)
        return data
    finally:
        os.close(fd)
'''

POS2 = '''
import os
def open_it(path):
    flags = os.O_RDONLY
    flags = flags  # local assign
    flags = os.O_RDONLY | os.O_NOFOLLOW
    fd = os.open(str(path), flags)
    os.close(fd)
'''

POS3 = '''
import os
def open_it(path):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    fd = os.open(path, flags, 0o600)
    os.close(fd)
'''

POS4 = '''
import os, stat
def read_it(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW
    fd = os.open(str(path), flags)
    try:
        st = os.fstat(fd)
        _ = os.read(fd, 100)
        return st
    finally:
        os.close(fd)
'''

POS5 = '''
import os, stat
def write_all(fd, data):
    offset = 0
    while offset < len(data):
        n = os.write(fd, data[offset:])
        if n <= 0:
            raise SystemExit(1)
        offset += n

def open_excl_write(path, data):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    fd = os.open(str(path), flags, 0o600)
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise SystemExit(1)
        write_all(fd, data)
        os.fsync(fd)
    finally:
        os.close(fd)
'''

# ---------------------------------------------------------------------------
# Negative synthetic sources
# ---------------------------------------------------------------------------

NEG1 = '''
import os
O_NOFOLLOW = os.O_NOFOLLOW  # present in file
def open_it(path):
    flags = os.O_RDONLY  # NOFOLLOW not applied
    fd = os.open(str(path), flags)
    os.close(fd)
'''

NEG2 = '''
import os
# O_EXCL mentioned in comment / unused name
UNUSED = os.O_EXCL
def open_it(path):
    flags = os.O_WRONLY | os.O_CREAT  # EXCL not passed
    fd = os.open(path, flags, 0o600)
    os.close(fd)
'''

NEG3 = '''
import os
def read_it(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW
    fd = os.open(str(path), flags)
    other = 99
    st = os.fstat(other)  # wrong fd
    os.close(fd)
'''

NEG4 = '''
import os
def read_it(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW
    fd = os.open(str(path), flags)
    other = 99
    _ = os.read(other, 10)  # wrong fd
    os.close(fd)
'''

NEG5 = '''
import os
def write_all(fd, data):
    os.write(fd, data)

def open_excl_write(path, data):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    fd = os.open(str(path), flags, 0o600)
    other = 7
    write_all(other, data)  # wrong fd
    os.close(fd)
'''

NEG6 = '''
import os
def open_excl_write(path, data):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    fd = os.open(str(path), flags, 0o600)
    other = 7
    os.fsync(other)  # wrong fd
    os.close(fd)
'''

NEG7 = '''
import os
def open_it(path):
    flags = os.O_RDONLY
    if False:
        flags = flags | os.O_NOFOLLOW
    fd = os.open(str(path), flags)
    os.close(fd)
'''

NEG8 = '''
import os
def open_it(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW
    flags = os.O_RDONLY  # overwritten — NOFOLLOW lost
    fd = os.open(str(path), flags)
    os.close(fd)
'''

NEG9 = '''
import os
def open_it(path):
    # O_NOFOLLOW available on os but not used
    flags = os.O_RDONLY
    fd = os.open(str(path), flags)
    os.close(fd)
'''

NEG10 = '''
import os
def open_it(path):
    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(str(path), flags)
    os.close(fd)
'''

NEG11 = '''
import os
def open_it(path):
    flags = os.O_RDONLY  # outer insecure
    def open_it(path):  # nested omonima — must NOT be selected
        flags = os.O_RDONLY | os.O_NOFOLLOW
        fd = os.open(str(path), flags)
        os.close(fd)
    fd = os.open(str(path), flags)
    os.close(fd)
'''

NEG12 = '''
import os
def open_it(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW
    fd = os.open(str(path), flags)  # nested parens in str(path)
    os.close(fd)
'''


def main() -> int:
    cases: list[dict] = []

    # --- Positive ---
    cases.append(
        run_case(
            "POS1",
            "os.open(str(path), flags) with O_RDONLY|O_NOFOLLOW",
            "PASS",
            v5.prove_open_flags(POS1, "read_source_secure", ["O_RDONLY", "O_NOFOLLOW"]),
        )
    )
    cases.append(
        run_case(
            "POS2",
            "flags via local assignments then open",
            "PASS",
            v5.prove_open_flags(POS2, "open_it", ["O_RDONLY", "O_NOFOLLOW"]),
        )
    )
    cases.append(
        run_case(
            "POS3",
            "bitwise OR flags including EXCL|NOFOLLOW",
            "PASS",
            v5.prove_open_flags(POS3, "open_it", ["O_WRONLY", "O_CREAT", "O_EXCL", "O_NOFOLLOW"]),
        )
    )
    cases.append(
        run_case(
            "POS4",
            "same fd for fstat+read+close_finally",
            "PASS",
            v5.prove_fd_chain(POS4, "read_it", need_fstat=True, need_read=True, need_close_finally=True),
        )
    )
    cases.append(
        run_case(
            "POS5",
            "write_all+fsync+fstat on same fd from open",
            "PASS",
            v5.prove_fd_chain(
                POS5,
                "open_excl_write",
                need_fstat=True,
                need_write_all=True,
                need_fsync=True,
                need_close_finally=True,
            ),
        )
    )

    # --- Negative ---
    cases.append(
        run_case(
            "NEG1",
            "O_NOFOLLOW in file but not in open flags → FAIL",
            "FAIL",
            v5.prove_open_flags(NEG1, "open_it", ["O_NOFOLLOW"]),
        )
    )
    cases.append(
        run_case(
            "NEG2",
            "O_EXCL declared elsewhere but not passed → FAIL",
            "FAIL",
            v5.prove_open_flags(NEG2, "open_it", ["O_EXCL"]),
        )
    )
    cases.append(
        run_case(
            "NEG3",
            "fstat on different fd → FAIL",
            "FAIL",
            v5.prove_fd_chain(NEG3, "read_it", need_fstat=True),
        )
    )
    cases.append(
        run_case(
            "NEG4",
            "os.read on different fd → FAIL",
            "FAIL",
            v5.prove_fd_chain(NEG4, "read_it", need_read=True),
        )
    )
    cases.append(
        run_case(
            "NEG5",
            "write_all on different fd → FAIL",
            "FAIL",
            v5.prove_fd_chain(NEG5, "open_excl_write", need_write_all=True),
        )
    )
    cases.append(
        run_case(
            "NEG6",
            "fsync on different fd → FAIL",
            "FAIL",
            v5.prove_fd_chain(NEG6, "open_excl_write", need_fsync=True),
        )
    )
    cases.append(
        run_case(
            "NEG7",
            "O_NOFOLLOW only in unreachable if False → FAIL",
            "FAIL",
            v5.prove_open_flags(NEG7, "open_it", ["O_NOFOLLOW"]),
        )
    )
    cases.append(
        run_case(
            "NEG8",
            "flags overwritten clearing O_NOFOLLOW → FAIL",
            "FAIL",
            v5.prove_open_flags(NEG8, "open_it", ["O_NOFOLLOW"]),
        )
    )
    cases.append(
        run_case(
            "NEG9",
            "open without O_NOFOLLOW when could use it → FAIL",
            "FAIL",
            v5.prove_open_flags(NEG9, "open_it", ["O_NOFOLLOW"]),
        )
    )
    # NEG10: hasattr-guarded must NOT be classified as unconditional equivalent
    cls = v5.nofollow_classification(NEG10, "open_it")
    cases.append(
        run_case(
            "NEG10",
            "hasattr fallback NOT classified as UNCONDITIONAL",
            "PASS",
            "PASS" if cls == "HASATTR_GUARDED" else "FAIL",
        )
    )
    # Also ensure we do not claim unconditional PASS for equivalence
    cases.append(
        run_case(
            "NEG10b",
            "hasattr-guarded must not equal UNCONDITIONAL",
            "PASS",
            "PASS" if cls != "UNCONDITIONAL" else "FAIL",
        )
    )
    cases.append(
        run_case(
            "NEG11",
            "nested omonima ignored — outer lacks NOFOLLOW → FAIL",
            "FAIL",
            v5.prove_open_flags(NEG11, "open_it", ["O_NOFOLLOW"]),
        )
    )
    cases.append(
        run_case(
            "NEG12",
            "nested parens str(path) still resolves flags → PASS",
            "PASS",
            v5.prove_open_flags(NEG12, "open_it", ["O_RDONLY", "O_NOFOLLOW"]),
        )
    )

    print("ADVERSARIAL_TEST_MATRIX")
    fail_n = 0
    pass_n = 0
    for c in cases:
        print(
            f"{c['result']}\t{c['id']}\texpected={c['expected']}\tactual={c['actual']}\t{c['property']}"
        )
        if c["result"] == "PASS":
            pass_n += 1
        else:
            fail_n += 1
    print(f"SUMMARY\tPASS={pass_n}\tFAIL={fail_n}\tTOTAL={len(cases)}")
    print(
        "NOTE\tchecker_unreliable_if_any_adversarial_FAIL"
    )
    return 0 if fail_n == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
