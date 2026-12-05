#!/usr/bin/env python3
"""G2B-44R2 TOCTOU-closed launcher: read once, hash, exec same bytes."""
from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path

EXPECTED = "cd16612df4ed0ed8866e60d1330d2d3a3094c61533ef2a688c107e712eece273"
SCRIPT = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_g2b44_direct_ssh_once.py")
SSH_USER = "1fdac099-d25e-4b6f-ae3c-5c96f68f393f"


def main() -> int:
    data = SCRIPT.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    print("G2B44R2_SHA_READ", sha)
    if sha != EXPECTED:
        print("STOP:SHA_MISMATCH")
        print("expected", EXPECTED)
        print("actual", sha)
        return 91
    print("G2B44R2_SHA_MATCH")
    os.environ["G2B44_DIRECT_SSH"] = "1"
    os.environ["G2B44_EXPECTED_SHA"] = EXPECTED
    os.environ["G2B44_SSH_USER"] = SSH_USER
    os.environ.setdefault("G2B44_HOLD_S", "12")
    code = compile(data, str(SCRIPT), "exec")
    ns = {
        "__name__": "__main__",
        "__file__": str(SCRIPT),
        "__builtins__": __builtins__,
    }
    print("G2B44R2_EXEC_SAME_BYTES_START")
    print("G2B44R2_SSH_USER", SSH_USER)
    print("G2B44R2_KEY", "/home/omnia/.ssh/omnia_railway_ed25519")
    exec(code, ns)  # noqa: S102
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit as e:
        code = e.code
        if code is None:
            raise SystemExit(0)
        if isinstance(code, int):
            raise SystemExit(code)
        raise SystemExit(1)
