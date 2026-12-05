#!/usr/bin/env python3
"""G2B-43R TOCTOU-closed launcher: read once, hash, exec same bytes. No reopen."""
from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path

EXPECTED = "7615d98d1951e7ca5bb396b3d319ac3bdff417c30645238d6313ae6b9efc7ba8"
SCRIPT = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_g2b43_connectivity_once.py")

def main() -> int:
    data = SCRIPT.read_bytes()  # single read
    sha = hashlib.sha256(data).hexdigest()
    print("G2B43R_SHA_READ", sha)
    if sha != EXPECTED:
        print("STOP:SHA_MISMATCH")
        print("expected", EXPECTED)
        print("actual", sha)
        return 91
    print("G2B43R_SHA_MATCH")
    # Arm per script contract
    os.environ["G2B43_REMOTE_CONNECTIVITY"] = "1"
    os.environ.setdefault("G2B43_HOLD_S", "12")
    # Execute exact bytes without reopening the file
    code = compile(data, str(SCRIPT), "exec")
    ns = {
        "__name__": "__main__",
        "__file__": str(SCRIPT),
        "__builtins__": __builtins__,
    }
    print("G2B43R_EXEC_SAME_BYTES_START")
    exec(code, ns)  # noqa: S102 — intentional verified-bytes exec
    # If script called SystemExit, it won't return; if main returned via raise SystemExit handled below
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit as e:
        # Propagate script exit code if exec raised SystemExit from script
        code = e.code
        if code is None:
            raise SystemExit(0)
        if isinstance(code, int):
            raise SystemExit(code)
        raise SystemExit(1)
