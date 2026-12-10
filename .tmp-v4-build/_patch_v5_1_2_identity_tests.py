#!/usr/bin/env python3
from pathlib import Path

base = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")

# Enforce LF on meta after StrReplace
mp = base / "g2b_mongo_ro_meta_io_v5_1_2.py"
d = mp.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
if not d.endswith(b"\n"):
    d += b"\n"
assert b"META_SIZE_CHANGED" in d
assert b"O_NONBLOCK" in d
assert b"\r" not in d
mp.write_bytes(d)

# Patch tests R04/R07 to seed content before race
tp = base / "test_probe_load_telemetry_v5_1_2.py"
t = tp.read_text(encoding="utf-8")
old4 = '''    def test_R04_regular_file_identity_changed(self) -> None:
        self._init_meta_file()
        path = str(self.meta_path)
'''
new4 = '''    def test_R04_regular_file_identity_changed(self) -> None:
        self._init_meta_file()
        # Seed content so empty→empty inode reuse cannot mask replacement.
        meta.cmd_append(str(self.meta_path), "seed")
        path = str(self.meta_path)
'''
if old4 not in t:
    raise SystemExit("R04_HEADER_MISSING")
t = t.replace(old4, new4, 1)

old7 = '''    def test_R07_fd_closed_on_identity_fail(self) -> None:
        """Force identity mismatch and ensure no leaked fd left open via /proc."""
        self._init_meta_file()
        path = str(self.meta_path)
'''
new7 = '''    def test_R07_fd_closed_on_identity_fail(self) -> None:
        """Force identity mismatch and ensure no leaked fd left open via /proc."""
        self._init_meta_file()
        meta.cmd_append(str(self.meta_path), "seed")
        path = str(self.meta_path)
'''
if old7 not in t:
    raise SystemExit("R07_HEADER_MISSING")
t = t.replace(old7, new7, 1)

data = t.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
if not data.endswith(b"\n"):
    data += b"\n"
assert b"\r" not in data
tp.write_bytes(data)
import hashlib
print("META", hashlib.sha256(mp.read_bytes()).hexdigest())
print("TEST", hashlib.sha256(data).hexdigest())
