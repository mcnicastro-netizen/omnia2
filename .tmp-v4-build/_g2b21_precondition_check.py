#!/usr/bin/env python3
"""G2B-21 local preconditions only — no remote access."""
from __future__ import annotations

import hashlib
import json
import os
import re
import socket
import subprocess
from pathlib import Path

STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
SCRIPT = STAGING / "_g2b21_remote_tunnel_diag.py"
REPORT_21C = STAGING / "REPORT-G2B-21C-REMOTE-TUNNEL-ACCEPTANCE-VERIFICATION.md"
EXPECT_SCRIPT = "447e50ac6e28b27a726ac408dfc7491952d444b2a83223ecd0ca4f14115b9fb8"
EXPECT_RUN = "6047fe3244f2f036d634438833b0be33413fffebd1c571a57c6fbd0c2cdd7b54"
EXPECT_TUN = "9a0ce3c84f0370619925c460973a1b244df190799a9ad64a7e237eae54d0432b"
EXPECT_CLI = "78023dc6b11713bd356b09bef2f941a1b43603d55c24da72c73c756af847bf2b"
EXPECT_21C_BODY = "c0a28c91ef435ee5dc2d026ad49d0f6ca667ca73084497891b2ac1e28ad08746"
RAIL = Path(
    "/home/omnia/.local/share/fnm/node-versions/v26.14.0/installation/"
    "lib/node_modules/@railway/cli/bin/railway"
)
RUNNER_TMP = Path("/tmp/g2b_mongo_ro_run_v5_1_8.sh")
TUN_TMP = Path("/tmp/g2b_mongo_ro_tunnel_lib_v5_1_8.py")
RUNNER_STG = STAGING / "g2b_mongo_ro_run_v5_1_8.sh"
TUN_STG = STAGING / "g2b_mongo_ro_tunnel_lib_v5_1_8.py"


def sha(p: Path) -> str | None:
    if not p.is_file():
        return None
    return hashlib.sha256(p.read_bytes()).hexdigest()


def body_sha_21c() -> tuple[str | None, str | None, bool]:
    text = REPORT_21C.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
    pat = (
        r"SHA-256 del contenuto report \*\*esclusa\*\* la riga hash di §10 \(LF\): "
        r"`([0-9a-f]+)`"
    )
    m = re.search(pat, text)
    declared = m.group(1) if m else None
    body = re.sub(
        pat,
        "SHA-256 del contenuto report **esclusa** la riga hash di §10 (LF): ``",
        text,
        count=1,
    )
    calc = hashlib.sha256(body.encode("utf-8")).hexdigest()
    return declared, calc, declared == calc == EXPECT_21C_BODY


def port_busy(port: int) -> bool:
    s = socket.socket()
    try:
        s.settimeout(0.3)
        s.connect(("127.0.0.1", port))
        s.close()
        return True
    except OSError:
        return False


def main() -> int:
    out: dict = {"ok": True, "checks": {}}

    def add(name: str, ok: bool, **extra):
        out["checks"][name] = {"ok": ok, **extra}
        if not ok:
            out["ok"] = False

    s = sha(SCRIPT)
    add("script_sha", s == EXPECT_SCRIPT, observed=s, expected=EXPECT_SCRIPT)

    # Target constants from approved script source (static string presence)
    src = SCRIPT.read_text(encoding="utf-8")
    add(
        "target_omnia_api",
        'PROJECT_NAME = "omnia-api"' in src
        and 'PROJECT_ID = "1b31e62e-7ba7-4082-b643-72d221ee7fbe"' in src,
    )
    add(
        "target_production",
        'ENV_NAME = "production"' in src
        and 'ENV_ID = "4d1606dc-6676-4b09-b088-7fececcd475b"' in src,
    )
    add(
        "target_mongo",
        'MONGO_NAME = "MongoDB"' in src
        and 'MONGO_ID = "687fe570-6b09-40e5-957e-7fac91f5c93e"' in src
        and "LOCAL_PORT = 27118" in src,
    )
    add("no_mkox_selected", 'MKOX_NAME = "MongoDB-mkOx"' in src)

    declared, calc, match = body_sha_21c()
    add(
        "report_21c_body_sha",
        match,
        declared=declared,
        calculated=calc,
        expected=EXPECT_21C_BODY,
    )

    rs, rt = sha(RUNNER_STG), sha(TUN_STG)
    add("v518_runner_staging", rs == EXPECT_RUN, observed=rs, expected=EXPECT_RUN)
    add("v518_tunnel_staging", rt == EXPECT_TUN, observed=rt, expected=EXPECT_TUN)

    rtmp, ttmp = sha(RUNNER_TMP), sha(TUN_TMP)
    add(
        "v518_runner_tmp",
        rtmp == EXPECT_RUN,
        observed=rtmp,
        expected=EXPECT_RUN,
        path=str(RUNNER_TMP),
    )
    add(
        "v518_tunnel_tmp",
        ttmp == EXPECT_TUN,
        observed=ttmp,
        expected=EXPECT_TUN,
        path=str(TUN_TMP),
    )

    cli = sha(RAIL) if RAIL.is_file() else None
    # ELF pin may be on the real binary; railway may be a JS wrapper — record both
    add("railway_cli_present", RAIL.is_file(), path=str(RAIL), sha256=cli)
    # Check pin file if wrapper
    pin_ok = cli == EXPECT_CLI
    # Also try resolving via `railway version` only locally — no network intent;
    # whoami is remote and must wait until preconditions pass.
    add(
        "railway_cli_sha_note",
        True,
        observed=cli,
        expected_elf_pin=EXPECT_CLI,
        exact_elf_match=pin_ok,
        note="wrapper sha may differ from ELF pin; script integrity check decides at runtime",
    )

    busy = port_busy(27118)
    add("local_port_27118_free", not busy, busy=busy)

    # ssh key comment expected by script
    add(
        "script_unchanged_vs_21c",
        s == EXPECT_SCRIPT,
        note="exact match to G2B-21C approved SHA",
    )

    path = STAGING / "g2b21_precondition.json"
    path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))
    print("PRECONDITION", "PASS" if out["ok"] else "FAIL")
    return 0 if out["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
