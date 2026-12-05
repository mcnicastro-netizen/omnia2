#!/usr/bin/env python3
"""Resolve Railway CLI locally — file identity only. Never executes railway."""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

# Discovered on G2B-17 host (fnm @railway/cli). Pin is integrity of native ELF entry.
DEFAULT_ELF = Path.home() / (
    ".local/share/fnm/node-versions/v26.14.0/installation/"
    "lib/node_modules/@railway/cli/bin/railway"
)
DEFAULT_ELF_SHA = "78023dc6b11713bd356b09bef2f941a1b43603d55c24da72c73c756af847bf2b"
DEFAULT_PKG_VERSION = "5.77.1"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def candidates() -> list[Path]:
    out: list[Path] = []
    env = os.environ.get("G2B_RAILWAY_BIN", "").strip()
    if env:
        out.append(Path(env))
    for d in os.environ.get("PATH", "").split(":"):
        if d:
            out.append(Path(d) / "railway")
    out.append(DEFAULT_ELF)
    out.append(
        Path.home()
        / ".local/share/fnm/node-versions/v26.14.0/installation/bin/railway"
    )
    # dedupe preserving order
    seen = set()
    uniq = []
    for p in out:
        key = str(p)
        if key in seen:
            continue
        seen.add(key)
        uniq.append(p)
    return uniq


def resolve(require_pin: bool = True) -> dict:
    errors: list[str] = []
    for p in candidates():
        if not p.exists():
            continue
        if p.is_symlink():
            # Prefer resolving to real file; allow symlink only if target is file
            target = p.resolve()
            if not target.is_file():
                errors.append(f"symlink_target_invalid:{p}")
                continue
            # Prefer native ELF over .js wrapper when both exist beside each other
            elf_sibling = target.parent / "railway"
            if target.name.endswith(".js") and elf_sibling.is_file() and not elf_sibling.is_symlink():
                target = elf_sibling
            p = target
        if not p.is_file():
            continue
        digest = sha256(p)
        magic = p.read_bytes()[:4]
        is_elf = magic == b"\x7fELF"
        # Reject obvious scripts as primary if ELF available elsewhere — still accept ELF only for pin
        result = {
            "ok": True,
            "path": str(p),
            "sha256": digest,
            "is_elf": is_elf,
            "size": p.stat().st_size,
            "on_path": any(
                (Path(d) / "railway").exists() for d in os.environ.get("PATH", "").split(":") if d
            ),
            "default_version_expected": DEFAULT_PKG_VERSION,
            "pin_sha": DEFAULT_ELF_SHA,
            "pin_ok": digest == DEFAULT_ELF_SHA,
            "executed": False,
        }
        if require_pin and not result["pin_ok"]:
            # Continue searching for pinned ELF
            errors.append(f"pin_mismatch:{p}:{digest}")
            continue
        if require_pin and not is_elf:
            errors.append(f"not_elf:{p}")
            continue
        return result
    return {
        "ok": False,
        "errors": errors or ["railway_not_found"],
        "pin_sha": DEFAULT_ELF_SHA,
        "executed": False,
    }


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("usage: resolve|print-default", file=sys.stderr)
        return 2
    cmd = argv[1]
    if cmd == "resolve":
        require_pin = os.environ.get("G2B_RAILWAY_PIN", "1") != "0"
        r = resolve(require_pin=require_pin)
        print(json.dumps(r, indent=2, sort_keys=True))
        return 0 if r.get("ok") else 10
    if cmd == "print-default":
        print(str(DEFAULT_ELF))
        return 0
    if cmd == "print-pin":
        print(DEFAULT_ELF_SHA)
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
