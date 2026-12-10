#!/usr/bin/env python3
"""Local discovery of railway CLI — no network, no railway subcommands that talk remote."""
from __future__ import annotations

import hashlib
import os
import stat
from pathlib import Path

CANDIDATES = [
    Path.home() / ".local/bin/railway",
    Path("/usr/local/bin/railway"),
    Path("/usr/bin/railway"),
    Path.home() / ".cargo/bin/railway",
    Path.home() / ".npm-global/bin/railway",
    Path("/home/omnia/.local/share/fnm/node-versions/v26.14.0/installation/lib/node_modules/@railway/cli/bin/railway"),
]

SEARCH_ROOTS = [
    Path.home() / ".local",
    Path.home() / ".npm-global",
    Path("/usr/local"),
    Path("/opt"),
]


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def describe(p: Path) -> dict:
    st = p.stat()
    mode = stat.filemode(st.st_mode)
    return {
        "path": str(p),
        "exists": True,
        "is_symlink": p.is_symlink(),
        "realpath": str(p.resolve()),
        "mode": mode,
        "size": st.st_size,
        "sha256": sha256(p.resolve()) if p.resolve().is_file() else None,
    }


found = []
seen = set()

# PATH entries
for d in os.environ.get("PATH", "").split(":"):
    if not d:
        continue
    p = Path(d) / "railway"
    if p.exists() and str(p.resolve()) not in seen:
        found.append(describe(p))
        seen.add(str(p.resolve()))

for p in CANDIDATES:
    if p.exists() and str(p.resolve()) not in seen:
        found.append(describe(p))
        seen.add(str(p.resolve()))

# shallow find under known roots for */railway or */@railway/cli/**
for root in SEARCH_ROOTS:
    if not root.exists():
        continue
    for p in root.rglob("railway"):
        if not p.is_file():
            continue
        # skip huge trees noise: only bin-like or cli package
        s = str(p)
        if "/node_modules/@railway/cli/" in s or p.parent.name in ("bin", ".local"):
            rp = str(p.resolve())
            if rp not in seen:
                found.append(describe(p))
                seen.add(rp)
        if len(found) > 30:
            break

print("PATH=", os.environ.get("PATH", ""))
print("FOUND_COUNT=", len(found))
for item in found:
    print("---")
    for k, v in item.items():
        print(f"{k}={v}")
