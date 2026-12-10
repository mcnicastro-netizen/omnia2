#!/usr/bin/env python3
"""LF-normalize the two G2B-22B authorized files and re-pin EXPECT agg SHA."""
from pathlib import Path
import hashlib
import re

ROOT = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
AGG = ROOT / "_g2b22_agg_ro.js"
ACQ = ROOT / "_g2b22_acquire_once.py"


def lf(p: Path) -> bytes:
    b = p.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    p.write_bytes(b)
    return b


def main() -> int:
    lf(AGG)
    h = hashlib.sha256(AGG.read_bytes()).hexdigest()
    text = ACQ.read_text(encoding="utf-8")
    text2, n = re.subn(
        r'"agg": "[0-9a-f]{64}"',
        f'"agg": "{h}"',
        text,
        count=1,
    )
    if n != 1:
        raise SystemExit(f"pin_replace_failed n={n}")
    # write acquire as LF
    ACQ.write_bytes(text2.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8"))
    print("AGG_SHA", h)
    print("AGG_CR", AGG.read_bytes().count(bytes([13])))
    print("ACQ_CR", ACQ.read_bytes().count(bytes([13])))
    print("ACQ_SHA", hashlib.sha256(ACQ.read_bytes()).hexdigest())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
