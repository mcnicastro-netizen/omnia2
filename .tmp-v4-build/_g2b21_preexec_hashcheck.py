#!/usr/bin/env python3
from pathlib import Path
import hashlib
import socket

root = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
launcher = root / "_g2b21e_launcher_lf.sh"
diag = root / "_g2b21_remote_tunnel_diag.py"
expect_l = "69b0823a791e6adf036765f3114014387adf910a1541e722c6cce06efe4c0223"
expect_d = "447e50ac6e28b27a726ac408dfc7491952d444b2a83223ecd0ca4f14115b9fb8"
expect_run = "6047fe3244f2f036d634438833b0be33413fffebd1c571a57c6fbd0c2cdd7b54"
expect_tun = "9a0ce3c84f0370619925c460973a1b244df190799a9ad64a7e237eae54d0432b"

def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

lb = launcher.read_bytes()
ls, ds = sha(launcher), sha(diag)
rs = sha(Path("/tmp/g2b_mongo_ro_run_v5_1_8.sh"))
ts = sha(Path("/tmp/g2b_mongo_ro_tunnel_lib_v5_1_8.py"))
busy = False
try:
    s = socket.create_connection(("127.0.0.1", 27118), timeout=0.3)
    s.close()
    busy = True
except OSError:
    busy = False

ok = (
    ls == expect_l
    and ds == expect_d
    and rs == expect_run
    and ts == expect_tun
    and bytes([13]) not in lb
    and not busy
)
print("launcher", ls, ls == expect_l)
print("diag", ds, ds == expect_d)
print("runner", rs, rs == expect_run)
print("tunnel_lib", ts, ts == expect_tun)
print("launcher_cr", lb.count(bytes([13])))
print("port_busy", busy)
print("PREEXEC", "PASS" if ok else "FAIL")
raise SystemExit(0 if ok else 2)
