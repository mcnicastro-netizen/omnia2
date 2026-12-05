#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

PKG = Path.home() / ".local/share/fnm/node-versions/v26.14.0/installation/lib/node_modules/@railway/cli"
BIN = PKG / "bin" / "railway"
JS = PKG / "bin" / "railway.js"
LINK = Path.home() / ".local/share/fnm/node-versions/v26.14.0/installation/bin/railway"
NODE = Path.home() / ".local/share/fnm/node-versions/v26.14.0/installation/bin/node"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


print("pkg_exists", PKG.is_dir())
pj = PKG / "package.json"
if pj.is_file():
    data = json.loads(pj.read_text(encoding="utf-8"))
    print("name", data.get("name"))
    print("version", data.get("version"))
    print("package_json_sha", sha(pj))
print("bin_path", BIN, "exists", BIN.is_file(), "symlink", BIN.is_symlink(), "size", BIN.stat().st_size if BIN.exists() else None)
if BIN.is_file():
    print("bin_sha", sha(BIN.resolve()))
    # magic bytes
    magic = BIN.read_bytes()[:8]
    print("bin_magic", magic)
print("js_path", JS, "exists", JS.is_file())
if JS.is_file():
    print("js_sha", sha(JS))
    print("js_head", JS.read_text(encoding="utf-8", errors="replace").splitlines()[:8])
print("link_path", LINK, "exists", LINK.exists(), "symlink", LINK.is_symlink())
if LINK.exists():
    print("link_realpath", LINK.resolve())
    print("link_sha_target", sha(LINK.resolve()))
print("node_exists", NODE.is_file())
print("on_path_railway", any((Path(d) / "railway").exists() for d in os.environ.get("PATH", "").split(":") if d))

# mongosh
import shutil

print("mongosh_which", shutil.which("mongosh"))
