#!/usr/bin/env python3
"""G2B-22 bootstrap — requires explicit G2B22_EXECUTE=1 after G2B-22A acceptance.

Static review guard: G2B22A_STATIC_ACCEPTANCE=1 → exit 90 (no acquire).
Without G2B22_EXECUTE=1 → exit 91.
Does not modify G2B-21 / V5.1.8 artifacts.
"""
from pathlib import Path
import os
import subprocess
import sys

root = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")

# --- G2B-22A static guard (must be first) ---
if os.environ.get("G2B22A_STATIC_ACCEPTANCE", "").strip() == "1":
    print("STOP:G2B22A_STATIC_ACCEPTANCE_NO_EXEC")
    raise SystemExit(90)

# Live execute must be separately armed after Founder GO post-22A
if os.environ.get("G2B22_EXECUTE", "").strip() != "1":
    print("STOP:G2B22_EXECUTE_REQUIRED")
    raise SystemExit(91)

for n in (
    "_g2b22_run_once.sh",
    "_g2b22_acquire_once.py",
    "_g2b22_bootstrap_run.py",
    "_g2b22_agg_ro.js",
):
    p = root / n
    if not p.exists():
        continue
    b = p.read_bytes()
    f = b.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    if f != b:
        p.write_bytes(f)
    if n.endswith(".sh"):
        p.chmod(0o755)

env = os.environ.copy()
env["G2B22_ALLOW_ACQUIRE"] = "1"
env["G2B22_EXECUTE"] = "1"
env["G2B22_LIVE_AUTH"] = (
    "OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-22 — ACQUISIZIONE CONTROLLATA DI SOLE "
    "AGGREGAZIONI READ-ONLY SU MONGODB RAILWAY PRODUCTION — DATABASE omnia — "
    "SOLO CONTEGGI, INDICI E METADATI — NESSUNA LETTURA DOCUMENTI, NESSUNA "
    "SCRITTURA, NESSUN DUMP/RESTORE, NESSUNA MODIFICA O DEPLOY"
)
env["G2B22_OUT"] = "/tmp/g2b22-acquire"
Path("/tmp/g2b22-acquire").mkdir(parents=True, exist_ok=True)
os.chmod("/tmp/g2b22-acquire", 0o700)

rc = subprocess.call([sys.executable, str(root / "_g2b22_acquire_once.py")], env=env)
raise SystemExit(rc)
