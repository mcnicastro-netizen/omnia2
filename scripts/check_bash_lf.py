#!/usr/bin/env python3
"""PRE-GTM-ENV-01 — fail if tracked Bash scripts contain CR in the working tree.

Scans git-tracked *.sh / *.bash. Exits 1 on any CR/CRLF; exits 0 when clean.
No network. Does not mutate Git config.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def repo_root() -> Path:
    out = subprocess.check_output(
        ["git", "rev-parse", "--show-toplevel"],
        stderr=subprocess.DEVNULL,
        text=True,
    )
    return Path(out.strip())


def tracked_bash_scripts(root: Path) -> list[Path]:
    out = subprocess.check_output(
        ["git", "ls-files", "-z", "--", "*.sh", "*.bash"],
        cwd=root,
    )
    rels = [p.decode("utf-8", errors="surrogateescape") for p in out.split(b"\0") if p]
    return [root / rel for rel in rels]


def file_has_cr(path: Path) -> bool:
    return b"\r" in path.read_bytes()


def check_paths(paths: list[Path]) -> list[str]:
    bad: list[str] = []
    for p in paths:
        if not p.is_file():
            continue
        if file_has_cr(p):
            bad.append(str(p))
    return bad


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="PRE-GTM-ENV-01 Bash LF integrity check")
    ap.add_argument(
        "--path",
        action="append",
        default=[],
        help="Limit to path prefix relative to repo root (repeatable)",
    )
    ap.add_argument(
        "--list",
        action="store_true",
        help="List scanned files and exit 0",
    )
    args = ap.parse_args(argv)

    root = repo_root()
    paths = tracked_bash_scripts(root)
    if args.path:
        resolved_prefixes = []
        for p in args.path:
            pref = (root / p).resolve()
            resolved_prefixes.append(str(pref))
        paths = [
            p
            for p in paths
            if any(
                str(p.resolve()) == pref or str(p.resolve()).startswith(pref + "/")
                or str(p.resolve()).startswith(pref + "\\")
                for pref in resolved_prefixes
            )
        ]

    if args.list:
        for p in paths:
            print(p.relative_to(root).as_posix())
        return 0

    bad = check_paths(paths)
    if bad:
        print("PRE-GTM-ENV-01 FAIL: CR/CRLF in tracked Bash script(s):", file=sys.stderr)
        for b in bad:
            try:
                print(" -", Path(b).relative_to(root).as_posix(), file=sys.stderr)
            except ValueError:
                print(" -", b, file=sys.stderr)
        print(
            "Fix: use LF only; see .gitattributes (*.sh/*.bash text eol=lf).",
            file=sys.stderr,
        )
        return 1
    print(f"PRE-GTM-ENV-01 PASS: {len(paths)} tracked Bash script(s) are LF-only")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
