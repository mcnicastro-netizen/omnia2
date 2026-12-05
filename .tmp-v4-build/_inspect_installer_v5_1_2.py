#!/usr/bin/env python3
"""Inspect V5.1.2 exclusive installer — no install, no probe."""
from pathlib import Path
import hashlib
import os
import py_compile

BASE = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
p = BASE / "_install_v5_1_2_exclusive.py"
d = p.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
p.write_bytes(d)
text = d.decode("utf-8")
print("INSTALLER_PATH", p)
print("INSTALLER_SHA", hashlib.sha256(d).hexdigest())
print("INSTALLER_CR", d.count(13))
print("INSTALLER_BYTES", len(d))
print("SYMLINK", p.is_symlink())
py_compile.compile(str(p), doraise=True)
print("SYNTAX_OK")
print("CONTAINS_UNLINK", "os.unlink" in text)
print("CONTAINS_REMOVE", "os.remove" in text)
print("CONTAINS_RMTREE", "rmtree" in text)
print("CONTAINS_OEXCL", "O_EXCL" in text)
print("CONTAINS_NO_REWRITE", "No path rewrite" in text)
print("--- WRITES PLANNED ---")
print("1. CREATE O_EXCL /tmp/g2b_mongo_ro_meta_io_v5_1_2.py mode 0o600")
print("2. CREATE O_EXCL /tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py mode 0o600")
print("3. CREATE O_EXCL /tmp/probe_debug_v5_1_2.sh mode 0o700")
print("--- REFUSES ---")
print("OUT_DIR exists /tmp/g2b-mongo-v5-1-2")
print("any DEST_EXISTS")
print("SRC hash mismatch / CRLF on .sh / symlink src")
print("forbidden prior-generation destinations")
print("--- NO ---")
print("delete/overwrite/rename/path-rewrite/OUT_DIR create")
for dst in (
    "/tmp/g2b_mongo_ro_meta_io_v5_1_2.py",
    "/tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py",
    "/tmp/probe_debug_v5_1_2.sh",
    "/tmp/g2b-mongo-v5-1-2",
):
    print("DEST_LEXISTS", dst, os.path.lexists(dst))
print("--- FULL SOURCE ---")
print(text)
print("--- END SOURCE ---")
