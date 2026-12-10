#!/usr/bin/env python3
"""G2B-22 single controlled RO acquisition on Railway Production MongoDB / omnia.

Does NOT modify G2B-21 artifacts or V5.1.8 runner.
Reuses: verified tunnel argv (G2B-21), pinned agg V5.1.4, scrub/deny patterns.
One tunnel attempt. One mongosh session. Cleanup mandatory. No retry.
G2B-39: telemetry + AF gate + atomic recheck + error taxonomy. No TCP probe.
LISTEN ≠ connectivity. Mongosh remains first TCP client.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import signal
import socket
import subprocess
import threading
import time
from pathlib import Path
from urllib.parse import quote, urlparse, urlunparse

STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
OUT = Path(os.environ.get("G2B22_OUT", "/tmp/g2b22-acquire"))
RAIL = Path(
    "/home/omnia/.local/share/fnm/node-versions/v26.14.0/installation/"
    "lib/node_modules/@railway/cli/bin/railway"
)
AGG = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_g2b22_agg_ro.js")
SCRUB = Path("/tmp/g2b_mongo_ro_scrub_v5_1_4.py")
LIVE_LIB = Path("/tmp/g2b_mongo_ro_live_exec_lib_v5_1_8.py")
STATIC = Path("/tmp/g2b_mongo_ro_agg_static_check_v5_1_4.py")
RUNNER = Path("/tmp/g2b_mongo_ro_run_v5_1_8.sh")
TUN_LIB = Path("/tmp/g2b_mongo_ro_tunnel_lib_v5_1_8.py")
LAUNCHER = STAGING / "_g2b21e_launcher_lf.sh"
DIAG = STAGING / "_g2b21_remote_tunnel_diag.py"
RUN_ONCE = STAGING / "_g2b22_run_once.sh"
ACQUIRE_SELF = STAGING / "_g2b22_acquire_once.py"

EXPECT = {
    "launcher": "69b0823a791e6adf036765f3114014387adf910a1541e722c6cce06efe4c0223",
    "diag": "447e50ac6e28b27a726ac408dfc7491952d444b2a83223ecd0ca4f14115b9fb8",
    "runner": "6047fe3244f2f036d634438833b0be33413fffebd1c571a57c6fbd0c2cdd7b54",
    "tunnel_lib": "9a0ce3c84f0370619925c460973a1b244df190799a9ad64a7e237eae54d0432b",
    "agg": "c55217c18f88399a25f3ee3a3b2b697a44f418c7bf9b005c48c77ed42449769e",
    "scrub": "ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced",
    "cli": "78023dc6b11713bd356b09bef2f941a1b43603d55c24da72c73c756af847bf2b",
    # P9: pin of run_once (acquire does NOT self-pin — avoids circular hash).
    # P8: acquire SHA is enforced by run_once.sh EXPECTED_ACQUIRE_SHA (one-way).
    "run_once": "aa57b56427a0710ecb9b505a65e06770377118185c5c275f39ce0795b3129f94",
}

PROJECT_ID = "1b31e62e-7ba7-4082-b643-72d221ee7fbe"
PROJECT_NAME = "omnia-api"
ENV_NAME = "production"
ENV_ID = "4d1606dc-6676-4b09-b088-7fececcd475b"
MONGO_NAME = "MongoDB"
MONGO_ID = "687fe570-6b09-40e5-957e-7fac91f5c93e"
DB_NAME = "omnia"
LOCAL_PORT = 27118
TUNNEL_WAIT_S = 25

G2B22_AUTH_EXPECTED = (
    "OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-22 — ACQUISIZIONE CONTROLLATA DI SOLE "
    "AGGREGAZIONI READ-ONLY SU MONGODB RAILWAY PRODUCTION — DATABASE omnia — "
    "SOLO CONTEGGI, INDICI E METADATI — NESSUNA LETTURA DOCUMENTI, NESSUNA "
    "SCRITTURA, NESSUN DUMP/RESTORE, NESSUNA MODIFICA O DEPLOY"
)

ALLOWLIST_CMDS = [
    {"op": "hello", "form": "runCommand({hello:1})", "purpose": "metadata/connectivity"},
    {"op": "buildInfo", "form": "runCommand({buildInfo:1})", "purpose": "metadata/version"},
    {"op": "dbStats", "form": "runCommand({dbStats:1,scale:1})", "purpose": "db metadata/sizes"},
    {"op": "getCollectionNames", "form": "db.getCollectionNames()", "purpose": "collection inventory"},
    {"op": "collStats", "form": "runCommand({collStats:name})", "purpose": "count/size estimate"},
    {"op": "listIndexes", "form": "runCommand({listIndexes:name})", "purpose": "index metadata"},
]

FORBIDDEN_IN_SESSION = [
    "find(",
    "findOne",
    "countDocuments",
    "estimatedDocumentCount",
    "insert",
    "update",
    "delete",
    "replace",
    "mongodump",
    "mongorestore",
    "$out",
    "$merge",
    "$sample",
]

DENY = [
    re.compile(r"mongodb(?:\+srv)?:\/\/\S+", re.I),
    re.compile(r"(?i)(token|password|secret|authorization|api[_-]?key)\s*[:=]\s*\S+"),
    re.compile(r"(?i)RAILWAY_TOKEN\s*[:=]\s*\S+"),
    re.compile(r"(?i)^\s*user\s*:\s*\S+"),
    re.compile(r"(?i)^\s*password\s*:\s*\S+"),
    re.compile(r"[^\s:@/]+:[^\s:@/]+@[^\s]+"),
    re.compile(r"eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),
]

# G2B-43: continuous LISTEN owner window (no TCP). Clamped to 300–500 ms.
STABLE_LISTEN_MS_DEFAULT = 400
STABLE_LISTEN_MS_MIN = 300
STABLE_LISTEN_MS_MAX = 500


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def sha_run_once_stable(p: Path) -> str:
    """SHA of run_once with EXPECTED_ACQUIRE_SHA line normalized — avoids P8/P9 circular hash."""
    raw = p.read_text(encoding="utf-8")
    norm = re.sub(
        r"^EXPECTED_ACQUIRE_SHA=.*$",
        'EXPECTED_ACQUIRE_SHA="__PIN__"',
        raw,
        count=1,
        flags=re.M,
    )
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()


def scrub_text(text: str) -> str:
    """Redact secrets/URI and Railway banner User:/Password: lines (G2B-43)."""
    out = []
    for line in (text or "").splitlines():
        # Prefer structured banner redact (keep key, drop value).
        if re.search(r"(?i)^\s*(user|password)\s*:", line):
            out.append(
                re.sub(
                    r"(?i)^(\s*(?:user|password)\s*:\s*)\S(.*)?$",
                    r"\1[REDACTED]",
                    line,
                )
            )
            continue
        if any(p.search(line) for p in DENY):
            out.append("[REDACTED_LINE]")
            continue
        line = re.sub(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            "[REDACTED_EMAIL]",
            line,
        )
        out.append(line)
    return "\n".join(out)


def tcp_ok(host: str, port: int, timeout: float = 0.5) -> bool:
    """LEGACY active TCP probe (connect+close).

    G2B-39: NOT used by ready, gate, recheck, busy, or leftover paths.
    Retained only so offline suite can assert it is unreachable from those paths.
    """
    raise RuntimeError("tcp_ok_forbidden_in_g2b39_path")


def mono_ms() -> int:
    """Monotonic milliseconds for gate/recheck/mongosh/fail intervals."""
    return int(time.monotonic() * 1000)


def brief_proc_tree(pid: int | None, *, max_depth: int = 6) -> list[dict]:
    """Short ancestor chain via /proc (pid, ppid, starttime). Fail-soft."""
    out: list[dict] = []
    if pid is None:
        return out
    current = int(pid)
    seen: set[int] = set()
    for _ in range(max_depth):
        if current in seen or current <= 0:
            break
        seen.add(current)
        ident = read_proc_identity(current)
        if not ident:
            out.append({"pid": current, "error": "unreadable"})
            break
        out.append(
            {
                "pid": ident["pid"],
                "ppid": ident["ppid"],
                "pgrp": ident["pgrp"],
                "starttime": ident["starttime"],
            }
        )
        current = int(ident["ppid"])
    return out


def parse_ss_local_address(line: str) -> dict:
    """Extract local bind address/port/family hints from one ss LISTEN line.

    LISTEN does NOT prove connectability. This only classifies bind vs URI host.
    """
    result = {
        "ss_line": (line or "")[:500],
        "local_address": None,
        "address_family": None,
        "ipv4_loopback_compatible": None,
        "address_parse_ok": False,
        "address_reason": None,
    }
    if not line:
        result["address_reason"] = "empty_ss_line"
        return result
    # Typical: ... LISTEN 0 4096 127.0.0.1:27118 0.0.0.0:* users:(...)
    # Or: :::27118 / [::1]:27118 / *:27118
    m = re.search(
        r"(?:^|\s)(\*|\[?\d[\d.]*\]?|\[?[0-9a-fA-F:]+\]?|\d+\.\d+\.\d+\.\d+|::1|::|\*):(\d+)\s",
        line,
    )
    if not m:
        # fallback: token containing :port
        m2 = re.search(r"(\S+):(\d+)\s+\S+", line)
        if not m2:
            result["address_reason"] = "local_address_unparseable"
            return result
        host, _port = m2.group(1), m2.group(2)
    else:
        host, _port = m.group(1), m.group(2)
    host = host.strip()
    if host.startswith("[") and host.endswith("]"):
        host = host[1:-1]
    result["local_address"] = host
    result["address_parse_ok"] = True

    # Family + compatibility with URI mongodb://…@127.0.0.1:PORT
    if host in ("127.0.0.1", "0.0.0.0", "*"):
        result["address_family"] = "ipv4"
        result["ipv4_loopback_compatible"] = True
        result["address_reason"] = "ipv4_compatible"
    elif host in ("::1",):
        result["address_family"] = "ipv6"
        result["ipv4_loopback_compatible"] = False
        result["address_reason"] = "ipv6_loopback_only"
    elif host in ("::",):
        # IPv6 wildcard only — dual-stack NOT proven by ss/proc (no IPV6_V6ONLY).
        # Fail-closed: do not assume IPv4-mapped accept for URI 127.0.0.1.
        result["address_family"] = "ipv6_wildcard"
        result["ipv4_loopback_compatible"] = None
        result["address_reason"] = "ipv6_wildcard_dualstack_unproven"
    elif ":" in host:
        result["address_family"] = "ipv6"
        result["ipv4_loopback_compatible"] = False
        result["address_reason"] = "ipv6_non_loopback"
    elif re.match(r"^\d+\.\d+\.\d+\.\d+$", host):
        result["address_family"] = "ipv4"
        # non-loopback specific IPv4 — not reachable via 127.0.0.1
        ok = host == "127.0.0.1"
        result["ipv4_loopback_compatible"] = ok
        result["address_reason"] = "ipv4_specific" if ok else "ipv4_non_loopback"
    else:
        result["address_family"] = "unknown"
        result["ipv4_loopback_compatible"] = False
        result["address_reason"] = "address_unclassified"
    return result


def classify_mongosh_failure(rc: int | None, stdout: str, stderr: str) -> dict:
    """Classify network vs parse BEFORE treating stdout as acquisition JSON."""
    err = (stderr or "") + "\n" + (stdout or "")
    err_l = err.lower()
    out = {
        "rc": rc,
        "reason": None,
        "network_failure": False,
        "parse_failure": False,
    }
    if "econnrefused" in err_l:
        out["reason"] = "MONGOSH_ECONNREFUSED"
        out["network_failure"] = True
        return out
    if "timed out" in err_l or "timeout" in err_l or rc == -9:
        # subprocess timeout raises; callers may pass reason separately
        out["reason"] = "MONGOSH_TIMEOUT"
        out["network_failure"] = True
        return out
    if "mongonetworkerror" in err_l or "connect failed" in err_l:
        out["reason"] = "MONGOSH_NETWORK_ERROR"
        out["network_failure"] = True
        return out
    out["reason"] = "ACQUIRE_PARSE_OR_NOT_OK"
    out["parse_failure"] = True
    return out


def listener_snapshot(port: int, proc: subprocess.Popen | None = None) -> dict:
    """Non-destructive LISTEN/ownership snapshot (no TCP). For telemetry only."""
    snap = {
        "monotonic_ms": mono_ms(),
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "port": port,
        "proc_alive": None if proc is None else (proc.poll() is None),
        "proc_pid": None if proc is None else proc.pid,
    }
    insp = inspect_local_listener(port)
    snap.update(
        {
            "listening": insp.get("listening"),
            "listener_owner_pid": insp.get("listener_owner_pid"),
            "local_address": insp.get("local_address"),
            "address_family": insp.get("address_family"),
            "ipv4_loopback_compatible": insp.get("ipv4_loopback_compatible"),
            "ss_line": insp.get("ss_line"),
            "inspection_error": insp.get("inspection_error"),
            "address_reason": insp.get("address_reason"),
        }
    )
    if proc is not None and proc.pid:
        snap["proc_tree"] = brief_proc_tree(proc.pid)
        if insp.get("listener_owner_pid"):
            snap["owner_tree"] = brief_proc_tree(int(insp["listener_owner_pid"]))
            own = classify_listener_owner(int(proc.pid), int(insp["listener_owner_pid"]))
            snap["owner_relation"] = own.get("relation")
            snap["owner_reason"] = own.get("reason")
            snap["tunnel_starttime"] = own.get("tunnel_starttime")
            snap["owner_starttime"] = own.get("owner_starttime")
    # Explicit: LISTEN ≠ connectivity
    snap["listen_means_connectivity"] = False
    return snap

def read_proc_identity(pid: int) -> dict | None:
    """Stable process identity from /proc: pid + starttime (+ ppid/pgrp).

    Returns None if the process is gone or /proc is unreadable.
    starttime (field 22) distinguishes PID reuse.
    """
    if pid is None or int(pid) <= 0:
        return None
    try:
        raw = Path(f"/proc/{int(pid)}/stat").read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    lparen = raw.find("(")
    rparen = raw.rfind(")")
    if lparen < 0 or rparen < lparen:
        return None
    try:
        after = raw[rparen + 1 :].strip().split()
        # after: state ppid pgrp ... starttime at index 19 (procfs field 22)
        if len(after) < 20:
            return None
        return {
            "pid": int(pid),
            "ppid": int(after[1]),
            "pgrp": int(after[2]),
            "starttime": int(after[19]),
        }
    except (ValueError, IndexError):
        return None


def is_verified_descendant(
    owner_pid: int,
    ancestor_pid: int,
    ancestor_starttime: int,
    *,
    max_depth: int = 64,
) -> bool:
    """True iff owner_pid walks to ancestor_pid via live ppid chain with matching starttime."""
    if owner_pid == ancestor_pid:
        ident = read_proc_identity(owner_pid)
        return bool(ident and ident["starttime"] == ancestor_starttime)
    seen: set[int] = set()
    current = int(owner_pid)
    for _ in range(max_depth):
        if current in seen or current <= 1:
            return False
        seen.add(current)
        ident = read_proc_identity(current)
        if not ident:
            return False
        if current == ancestor_pid:
            return ident["starttime"] == ancestor_starttime
        # Same PGID alone is insufficient — continue only via ppid.
        current = int(ident["ppid"])
    return False


def classify_listener_owner(
    tunnel_pid: int,
    owner_pid: int | None,
) -> dict:
    """Fail-closed ownership classification (G2B-35). No TCP connect."""
    tunnel = read_proc_identity(tunnel_pid)
    if not tunnel:
        return {
            "ok": False,
            "reason": "TUNNEL_EXITED_BEFORE_MONGOSH",
            "relation": "tunnel_unreadable",
            "listener_owner_pid": owner_pid,
            "tunnel_starttime": None,
            "owner_starttime": None,
        }
    if owner_pid is None:
        return {
            "ok": False,
            "reason": "TUNNEL_LISTENER_OWNER_UNVERIFIABLE",
            "relation": "owner_pid_missing",
            "listener_owner_pid": None,
            "tunnel_starttime": tunnel["starttime"],
            "owner_starttime": None,
        }
    owner = read_proc_identity(int(owner_pid))
    if not owner:
        return {
            "ok": False,
            "reason": "TUNNEL_LISTENER_OWNER_TERMINATED_OR_UNREADABLE",
            "relation": "owner_dead_or_unreadable",
            "listener_owner_pid": int(owner_pid),
            "tunnel_starttime": tunnel["starttime"],
            "owner_starttime": None,
        }
    # Direct owner
    if int(owner_pid) == int(tunnel_pid):
        if owner["starttime"] != tunnel["starttime"]:
            return {
                "ok": False,
                "reason": "TUNNEL_LISTENER_PID_REUSED",
                "relation": "pid_reuse",
                "listener_owner_pid": int(owner_pid),
                "tunnel_starttime": tunnel["starttime"],
                "owner_starttime": owner["starttime"],
            }
        return {
            "ok": True,
            "reason": "TUNNEL_LISTENER_OWNER_DIRECT",
            "relation": "direct",
            "listener_owner_pid": int(owner_pid),
            "tunnel_starttime": tunnel["starttime"],
            "owner_starttime": owner["starttime"],
        }
    if is_verified_descendant(int(owner_pid), int(tunnel_pid), tunnel["starttime"]):
        return {
            "ok": True,
            "reason": "TUNNEL_LISTENER_OWNER_DESCENDANT",
            "relation": "descendant",
            "listener_owner_pid": int(owner_pid),
            "tunnel_starttime": tunnel["starttime"],
            "owner_starttime": owner["starttime"],
        }
    # Same PGID without proven ppid descent is insufficient (G2B-35).
    if owner.get("pgrp") == tunnel.get("pgrp"):
        return {
            "ok": False,
            "reason": "TUNNEL_LISTENER_OWNER_PGID_ONLY_UNPROVEN",
            "relation": "same_pgid_not_descendant",
            "listener_owner_pid": int(owner_pid),
            "tunnel_starttime": tunnel["starttime"],
            "owner_starttime": owner["starttime"],
        }
    return {
        "ok": False,
        "reason": "TUNNEL_LISTENER_FOREIGN_PID",
        "relation": "foreign",
        "listener_owner_pid": int(owner_pid),
        "tunnel_starttime": tunnel["starttime"],
        "owner_starttime": owner["starttime"],
    }


def inspect_local_listener(port: int, pid: int | None = None) -> dict:
    """Non-destructive LISTEN check via `ss` — never opens a TCP client connection.

    Extracts listener_owner_pid and local bind address when available.
    LISTEN presence is NOT proof the tunnel is usable for mongosh.
    """
    del pid  # ownership classification is separate (G2B-35/39)
    port_token = f":{port}"
    base = {
        "ok": False,
        "listening": False,
        "listener_owner_pid": None,
        "inspection_error": None,
        "ss_rc": None,
        "ss_line": None,
        "local_address": None,
        "address_family": None,
        "ipv4_loopback_compatible": None,
        "address_parse_ok": False,
        "address_reason": None,
    }
    try:
        p = subprocess.run(
            ["ss", "-ltnp"],
            text=True,
            capture_output=True,
            timeout=5,
            check=False,
        )
        out = (p.stdout or "") + (p.stderr or "")
        ss_rc = p.returncode
        if p.returncode != 0 and not out.strip():
            p2 = subprocess.run(
                ["ss", "-ltn"],
                text=True,
                capture_output=True,
                timeout=5,
                check=False,
            )
            out = (p2.stdout or "") + (p2.stderr or "")
            ss_rc = p2.returncode
            if p2.returncode != 0 and not out.strip():
                base.update({"inspection_error": "ss_failed", "ss_rc": p2.returncode})
                return base
        for line in out.splitlines():
            if not re.search(rf"{re.escape(port_token)}([^0-9]|$)", line):
                continue
            addr = parse_ss_local_address(line)
            owner_pid = None
            m = re.search(r"pid=(\d+)", line)
            if m:
                owner_pid = int(m.group(1))
            base.update(
                {
                    "ok": True,
                    "listening": True,
                    "listener_owner_pid": owner_pid,
                    "inspection_error": None,
                    "ss_rc": ss_rc,
                    **addr,
                }
            )
            return base
        base.update({"ok": True, "listening": False, "ss_rc": ss_rc, "address_reason": "not_listening"})
        return base
    except Exception as e:
        base["inspection_error"] = type(e).__name__
        return base


def pre_mongosh_tunnel_gate(
    proc: subprocess.Popen,
    port: int,
    host: str = "127.0.0.1",
) -> dict:
    """G2B-39 gate: LISTEN + verified owner + IPv4 URI compatibility. No TCP probe.

    LISTEN/owner/AF checks are NOT proof of Railway forwarding readiness.
    """
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    pid = proc.pid
    pgid = proc.pid  # start_new_session → session leader
    alive = proc.poll() is None
    base = {
        "proc_alive": alive,
        "tcp_probe_used": False,
        "pid": pid,
        "pgid": pgid,
        "port": port,
        "host": host,
        "timestamp_utc": ts,
        "monotonic_ms": mono_ms(),
        "listening": False,
        "listener_owner_pid": None,
        "owner_relation": None,
        "tunnel_starttime": None,
        "owner_starttime": None,
        "inspection_error": None,
        "ss_line": None,
        "local_address": None,
        "address_family": None,
        "ipv4_loopback_compatible": None,
        "address_reason": None,
        "proc_tree": brief_proc_tree(pid) if pid else [],
        "listen_means_connectivity": False,
    }
    if not alive:
        return {**base, "ok": False, "reason": "TUNNEL_EXITED_BEFORE_MONGOSH"}
    insp = inspect_local_listener(port)
    base["listening"] = bool(insp.get("listening"))
    base["listener_owner_pid"] = insp.get("listener_owner_pid")
    base["inspection_error"] = insp.get("inspection_error")
    base["ss_line"] = insp.get("ss_line")
    base["local_address"] = insp.get("local_address")
    base["address_family"] = insp.get("address_family")
    base["ipv4_loopback_compatible"] = insp.get("ipv4_loopback_compatible")
    base["address_reason"] = insp.get("address_reason")
    if not insp.get("ok"):
        return {
            **base,
            "ok": False,
            "reason": "TUNNEL_LISTENER_INSPECTION_FAILED",
        }
    if not base["listening"]:
        return {
            **base,
            "ok": False,
            "reason": "TUNNEL_NOT_LISTENING_BEFORE_MONGOSH",
        }
    # AF / bind vs URI 127.0.0.1 — fail-closed
    if insp.get("address_parse_ok") is False or insp.get("ipv4_loopback_compatible") is False:
        return {
            **base,
            "ok": False,
            "reason": "TUNNEL_LISTENER_AF_MISMATCH",
        }
    if insp.get("ipv4_loopback_compatible") is None:
        return {
            **base,
            "ok": False,
            "reason": "TUNNEL_LISTENER_AF_UNVERIFIABLE",
        }
    ownership = classify_listener_owner(
        int(pid),
        None if insp.get("listener_owner_pid") is None else int(insp["listener_owner_pid"]),
    )
    if insp.get("listener_owner_pid"):
        base["owner_tree"] = brief_proc_tree(int(insp["listener_owner_pid"]))
    return {
        **base,
        "ok": bool(ownership.get("ok")),
        "reason": ownership.get("reason"),
        "owner_relation": ownership.get("relation"),
        "listener_owner_pid": ownership.get("listener_owner_pid"),
        "tunnel_starttime": ownership.get("tunnel_starttime"),
        "owner_starttime": ownership.get("owner_starttime"),
    }

def port_listening(port: int) -> bool:
    """Non-destructive LISTEN presence check (no TCP connect)."""
    insp = inspect_local_listener(port)
    if not insp.get("ok"):
        return False
    return bool(insp.get("listening"))


def pin_listener_from_gate(gate: dict) -> dict:
    """Pin listener owner identity after a PASS gate (pid + starttime)."""
    return {
        "listener_owner_pid": gate.get("listener_owner_pid"),
        "owner_starttime": gate.get("owner_starttime"),
        "tunnel_pid": gate.get("pid"),
        "tunnel_starttime": gate.get("tunnel_starttime"),
        "local_address": gate.get("local_address"),
        "address_family": gate.get("address_family"),
        "port": gate.get("port"),
        "pinned_monotonic_ms": mono_ms(),
        "ss_line": gate.get("ss_line"),
    }


def assert_pinned_listener(
    port: int,
    pin: dict,
    proc: subprocess.Popen | None = None,
) -> dict:
    """G2B-43: same owner pid+starttime must still own LISTEN. No TCP.

    Distinguishes SSH-child exit (G2B-41 pattern) from generic not-listening.
    """
    out: dict = {
        "ok": False,
        "reason": None,
        "tcp_probe_used": False,
        "monotonic_ms": mono_ms(),
        "port": port,
        "pinned_owner_pid": pin.get("listener_owner_pid"),
        "pinned_owner_starttime": pin.get("owner_starttime"),
        "listener_owner_pid": None,
        "owner_starttime": None,
        "listening": False,
        "proc_alive": None if proc is None else (proc.poll() is None),
        "listen_means_connectivity": False,
    }
    pinned_pid = pin.get("listener_owner_pid")
    pinned_st = pin.get("owner_starttime")
    if pinned_pid is None or pinned_st is None:
        out["reason"] = "TUNNEL_LISTENER_PIN_MISSING"
        return out

    owner_ident = read_proc_identity(int(pinned_pid))
    if owner_ident is None:
        out["reason"] = "TUNNEL_SSH_CHILD_EXITED"
        out["detail"] = "pinned_owner_proc_gone"
        return out
    if int(owner_ident["starttime"]) != int(pinned_st):
        out["reason"] = "TUNNEL_SSH_CHILD_EXITED"
        out["detail"] = "pinned_owner_starttime_mismatch"
        out["owner_starttime"] = owner_ident["starttime"]
        return out

    out["owner_starttime"] = owner_ident["starttime"]
    insp = inspect_local_listener(port)
    out["listening"] = bool(insp.get("listening"))
    out["listener_owner_pid"] = insp.get("listener_owner_pid")
    out["ss_line"] = insp.get("ss_line")
    out["local_address"] = insp.get("local_address")
    out["inspection_error"] = insp.get("inspection_error")

    if not insp.get("ok"):
        out["reason"] = "TUNNEL_LISTENER_INSPECTION_FAILED"
        return out
    if not out["listening"]:
        # Prefer SSH-child-exited when owner already reaped (G2B-41); else socket lost.
        owner_ident2 = read_proc_identity(int(pinned_pid))
        if owner_ident2 is None:
            out["reason"] = "TUNNEL_SSH_CHILD_EXITED"
            out["detail"] = "listener_absent_and_owner_reaped"
            return out
        out["reason"] = "TUNNEL_LISTENER_LOST"
        out["detail"] = "listener_absent_owner_proc_still_present"
        return out
    if insp.get("listener_owner_pid") is None:
        out["reason"] = "TUNNEL_LISTENER_LOST"
        return out
    if int(insp["listener_owner_pid"]) != int(pinned_pid):
        out["reason"] = "TUNNEL_LISTENER_OWNER_CHANGED"
        return out

    out["ok"] = True
    out["reason"] = "TUNNEL_LISTENER_PIN_OK"
    return out


def wait_stable_listener(
    port: int,
    pin: dict,
    *,
    stable_ms: int = STABLE_LISTEN_MS_DEFAULT,
    interval_ms: int = 50,
    proc: subprocess.Popen | None = None,
) -> dict:
    """Require continuous pinned LISTEN for stable_ms (clamped 300–500). No TCP."""
    need = int(stable_ms)
    if need < STABLE_LISTEN_MS_MIN:
        need = STABLE_LISTEN_MS_MIN
    if need > STABLE_LISTEN_MS_MAX:
        need = STABLE_LISTEN_MS_MAX
    t0 = mono_ms()
    samples: list[dict] = []
    ok_streak_start: int | None = None
    deadline = t0 + need + 2000  # allow up to +2s to gather a continuous window
    while mono_ms() < deadline:
        sample = assert_pinned_listener(port, pin, proc)
        samples.append(
            {
                "monotonic_ms": sample.get("monotonic_ms"),
                "ok": sample.get("ok"),
                "reason": sample.get("reason"),
                "listening": sample.get("listening"),
                "listener_owner_pid": sample.get("listener_owner_pid"),
            }
        )
        now = mono_ms()
        if sample.get("ok"):
            if ok_streak_start is None:
                ok_streak_start = now
            elif now - ok_streak_start >= need:
                return {
                    "ok": True,
                    "reason": "TUNNEL_LISTENER_STABLE",
                    "stable_ms_required": need,
                    "stable_ms_observed": now - ok_streak_start,
                    "samples": len(samples),
                    "tcp_probe_used": False,
                    "pin": pin,
                    "last": sample,
                    "monotonic_ms": now,
                }
        else:
            # Hard fail on child exit / lost — do not wait out the window.
            if sample.get("reason") in {
                "TUNNEL_SSH_CHILD_EXITED",
                "TUNNEL_LISTENER_LOST",
                "TUNNEL_LISTENER_OWNER_CHANGED",
                "TUNNEL_LISTENER_PIN_MISSING",
            }:
                return {
                    "ok": False,
                    "reason": sample.get("reason"),
                    "stable_ms_required": need,
                    "stable_ms_observed": 0,
                    "samples": len(samples),
                    "tcp_probe_used": False,
                    "pin": pin,
                    "last": sample,
                    "monotonic_ms": now,
                    "sample_tail": samples[-5:],
                }
            ok_streak_start = None
        time.sleep(max(interval_ms, 1) / 1000.0)

    last = samples[-1] if samples else {"reason": "TUNNEL_LISTENER_STABLE_TIMEOUT"}
    return {
        "ok": False,
        "reason": last.get("reason") or "TUNNEL_LISTENER_STABLE_TIMEOUT",
        "stable_ms_required": need,
        "stable_ms_observed": 0,
        "samples": len(samples),
        "tcp_probe_used": False,
        "pin": pin,
        "last": last,
        "monotonic_ms": mono_ms(),
        "sample_tail": samples[-5:],
    }


def refine_network_failure_reason(
    network_reason: str,
    post_snap: dict,
    pin: dict | None,
) -> dict:
    """Reclassify ECONNREFUSED when post-snapshot shows G2B-41 pattern (child gone, parent alive)."""
    base = {
        "original_reason": network_reason,
        "refined_reason": network_reason,
        "refined": False,
        "tcp_probe_used": False,
    }
    if network_reason not in {"MONGOSH_ECONNREFUSED", "MONGOSH_NETWORK_ERROR"}:
        return base
    parent_alive = bool(post_snap.get("proc_alive"))
    listening = bool(post_snap.get("listening"))
    owner_now = post_snap.get("listener_owner_pid")
    pinned_pid = (pin or {}).get("listener_owner_pid")

    if parent_alive and not listening:
        # Prefer SSH-child exited when pinned owner is gone from /proc.
        if pinned_pid is not None:
            ident = read_proc_identity(int(pinned_pid))
            if ident is None:
                base["refined_reason"] = "TUNNEL_SSH_CHILD_EXITED"
                base["refined"] = True
                base["evidence"] = "parent_alive_listener_absent_pinned_owner_gone"
                return base
        base["refined_reason"] = "TUNNEL_LISTENER_LOST"
        base["refined"] = True
        base["evidence"] = "parent_alive_listener_absent"
        return base

    if (
        parent_alive
        and pinned_pid is not None
        and owner_now is not None
        and int(owner_now) != int(pinned_pid)
    ):
        base["refined_reason"] = "TUNNEL_LISTENER_OWNER_CHANGED"
        base["refined"] = True
        base["evidence"] = "owner_pid_changed_after_mongosh"
        return base
    return base


def kill_owned_tree(proc: subprocess.Popen) -> dict:
    if proc.pid is None:
        return {"cleaned": False, "reason": "no_pid"}
    pgid = proc.pid
    if proc.poll() is not None:
        return {"cleaned": True, "reason": "already_exited", "pid": proc.pid, "pgid": pgid}
    try:
        os.killpg(pgid, signal.SIGTERM)
    except ProcessLookupError:
        return {"cleaned": True, "reason": "already_dead", "pid": proc.pid, "pgid": pgid}
    except PermissionError:
        return {"cleaned": False, "reason": "PERMISSION", "pid": proc.pid, "pgid": pgid}
    deadline = time.time() + 5
    while time.time() < deadline:
        if proc.poll() is not None:
            return {"cleaned": True, "reason": "terminated", "pid": proc.pid, "pgid": pgid}
        time.sleep(0.1)
    try:
        os.killpg(pgid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    except PermissionError:
        return {"cleaned": False, "reason": "PERMISSION_KILL", "pid": proc.pid, "pgid": pgid}
    try:
        proc.wait(timeout=3)
    except Exception:
        pass
    return {"cleaned": True, "reason": "killed", "pid": proc.pid, "pgid": pgid}


def drain(pipe, bucket: list[str]) -> None:
    try:
        while True:
            chunk = pipe.read(4096)
            if not chunk:
                break
            bucket.append(chunk)
    except Exception:
        pass


def run_cmd(name: str, argv: list[str], timeout: int = 90, env: dict | None = None) -> dict:
    t0 = time.time()
    try:
        p = subprocess.run(
            argv,
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
            env=env or os.environ.copy(),
        )
        out, err, rc = p.stdout or "", p.stderr or "", p.returncode
    except subprocess.TimeoutExpired:
        out, err, rc = "", "TIMEOUT", 124
    return {
        "name": name,
        "argv": argv,
        "rc": rc,
        "elapsed_s": round(time.time() - t0, 3),
        "stdout_scrubbed": scrub_text(out)[:8000],
        "stderr_scrubbed": scrub_text(err)[:4000],
    }


def parse_json_loose(raw: str):
    raw = (raw or "").strip()
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass
    # last JSON object in output
    idx = raw.rfind("\n{")
    if idx == -1:
        idx = raw.find("{")
    else:
        idx = idx + 1
    if idx < 0:
        return None
    try:
        return json.loads(raw[idx:])
    except json.JSONDecodeError:
        return None


def require_auth() -> None:
    if os.environ.get("G2B22A_STATIC_ACCEPTANCE", "").strip() == "1":
        raise SystemExit("STOP:G2B22A_STATIC_ACCEPTANCE_NO_EXEC")
    if os.environ.get("G2B22_EXECUTE", "").strip() != "1":
        raise SystemExit("STOP:G2B22_EXECUTE_REQUIRED")
    if os.environ.get("G2B22_ALLOW_ACQUIRE", "").strip() != "1":
        raise SystemExit("STOP:G2B22_ARM_REQUIRED")
    auth = os.environ.get("G2B22_LIVE_AUTH", "").strip()
    if auth != G2B22_AUTH_EXPECTED:
        raise SystemExit("STOP:G2B22_AUTH_MISMATCH")


def integrity() -> dict:
    """Pin checks. Acquire self-SHA is enforced by run_once (P8 one-way); here we pin run_once (P9)."""
    checks = {
        "launcher": sha(LAUNCHER) == EXPECT["launcher"],
        "diag": sha(DIAG) == EXPECT["diag"],
        "runner": sha(RUNNER) == EXPECT["runner"],
        "tunnel_lib": sha(TUN_LIB) == EXPECT["tunnel_lib"],
        "agg": sha(AGG) == EXPECT["agg"],
        "scrub": sha(SCRUB) == EXPECT["scrub"],
        "cli": sha(RAIL) == EXPECT["cli"] if RAIL.is_file() else False,
        "run_once": (
            sha_run_once_stable(RUN_ONCE) == EXPECT["run_once"] if RUN_ONCE.is_file() else False
        ),
        "v518_never_remote": True,  # documented: runner dies REMOTE_CONNECT_BLOCKED
    }
    observed = {
        "launcher": sha(LAUNCHER),
        "diag": sha(DIAG),
        "runner": sha(RUNNER),
        "tunnel_lib": sha(TUN_LIB),
        "agg": sha(AGG),
        "scrub": sha(SCRUB),
        "cli": sha(RAIL) if RAIL.is_file() else None,
        "run_once": sha_run_once_stable(RUN_ONCE) if RUN_ONCE.is_file() else None,
        "run_once_full": sha(RUN_ONCE) if RUN_ONCE.is_file() else None,
        "acquire_self_observed": sha(ACQUIRE_SELF) if ACQUIRE_SELF.is_file() else None,
        "acquire_self_pin_locus": "run_once.sh:EXPECTED_ACQUIRE_SHA",
        "run_once_pin_mode": "stable_hash_excludes_EXPECTED_ACQUIRE_SHA_line",
    }
    return {"ok": all(checks.values()), "checks": checks, "observed": observed}


def static_ro_gates() -> dict:
    c1 = subprocess.run(
        ["python3", str(LIVE_LIB), "check-agg", str(AGG)],
        text=True,
        capture_output=True,
        check=False,
    )
    c2 = subprocess.run(
        ["python3", str(STATIC), str(AGG)],
        text=True,
        capture_output=True,
        check=False,
    )
    j1 = parse_json_loose(c1.stdout) or {}
    # static check may print dict with single quotes — tolerate
    ok_static = c2.returncode == 0 and ("True" in (c2.stdout or "") or '"ok": true' in (c2.stdout or "").lower() or "'ok': True" in (c2.stdout or ""))
    agg_txt = AGG.read_text(encoding="utf-8")
    forbidden_hits = [f for f in FORBIDDEN_IN_SESSION if f in agg_txt.replace(" ", "") or f in agg_txt]
    # refine: check stripped of comments roughly
    stripped = re.sub(r"/\*.*?\*/", "", agg_txt, flags=re.S)
    stripped = re.sub(r"//.*?$", "", stripped, flags=re.M)
    bad = []
    for pat, name in [
        (r"\bfindOne\b", "findOne"),
        (r"\.find\s*\(", "find"),
        (r"\bcountDocuments\b", "countDocuments"),
        (r"\bestimatedDocumentCount\b", "estimatedDocumentCount"),
        (r"\binsertOne\b", "insertOne"),
        (r"\.getIndexes\s*\(", "getIndexes"),
        (r"mongodump", "mongodump"),
        (r"mongorestore", "mongorestore"),
    ]:
        if re.search(pat, stripped):
            bad.append(name)
    return {
        "live_check_agg_ok": bool(j1.get("ok")),
        "static_check_ok": ok_static,
        "forbidden_in_agg": bad,
        "allowlist_cmds": ALLOWLIST_CMDS,
        "ok": bool(j1.get("ok")) and ok_static and not bad,
    }


def verify_railway_identity(commands: list) -> dict:
    c = run_cmd("railway_whoami", [str(RAIL), "whoami"])
    commands.append(c)
    if c["rc"] != 0:
        return {"ok": False, "reason": "AUTH"}
    c = run_cmd("railway_list_json", [str(RAIL), "list", "--json"])
    commands.append(c)
    listed = parse_json_loose(c.get("stdout_scrubbed") or "")
    # scrub may have damaged JSON — re-run capturing raw carefully without logging
    p = subprocess.run(
        [str(RAIL), "list", "--json"],
        text=True,
        capture_output=True,
        timeout=90,
        check=False,
    )
    listed = parse_json_loose(p.stdout or "")
    if p.returncode != 0 or not isinstance(listed, list):
        return {"ok": False, "reason": "LIST"}
    proj = next(
        (x for x in listed if x.get("id") == PROJECT_ID and x.get("name") == PROJECT_NAME),
        None,
    )
    if not proj:
        return {"ok": False, "reason": "PROJECT"}
    env_id_seen = None
    for edge in ((proj.get("environments") or {}).get("edges") or []):
        node = (edge or {}).get("node") or {}
        if node.get("name") == ENV_NAME:
            env_id_seen = node.get("id")
            break
    c = run_cmd(
        "railway_service_list_json",
        [
            str(RAIL),
            "service",
            "list",
            "--project",
            PROJECT_ID,
            "--environment",
            ENV_NAME,
            "--json",
        ],
    )
    commands.append(c)
    p2 = subprocess.run(
        [
            str(RAIL),
            "service",
            "list",
            "--project",
            PROJECT_ID,
            "--environment",
            ENV_NAME,
            "--json",
        ],
        text=True,
        capture_output=True,
        timeout=90,
        check=False,
    )
    services = parse_json_loose(p2.stdout or "")
    if p2.returncode != 0 or not isinstance(services, list):
        return {"ok": False, "reason": "SERVICE"}
    mongo = [s for s in services if s.get("name") == MONGO_NAME]
    if len(mongo) != 1 or mongo[0].get("id") != MONGO_ID:
        return {"ok": False, "reason": "SERVICE_MISMATCH"}
    return {
        "ok": True,
        "project_name": PROJECT_NAME,
        "project_id": PROJECT_ID,
        "environment_name": ENV_NAME,
        "environment_id_seen": env_id_seen,
        "environment_id_match": env_id_seen == ENV_ID,
        "mongo_service_name": MONGO_NAME,
        "mongo_service_id": MONGO_ID,
        "mkox_present": any(s.get("name") == "MongoDB-mkOx" for s in services),
        "mkox_selected": False,
        "db_name_locked": DB_NAME,
    }


def build_local_uri_from_vars() -> tuple[str | None, str]:
    """Fetch MongoDB service variables; return localhost URI. Never log secrets."""
    p = subprocess.run(
        [
            str(RAIL),
            "variables",
            "--project",
            PROJECT_ID,
            "--environment",
            ENV_NAME,
            "--service",
            MONGO_NAME,
            "--json",
        ],
        text=True,
        capture_output=True,
        timeout=90,
        check=False,
    )
    if p.returncode != 0:
        return None, "VARIABLES_RC"
    data = parse_json_loose(p.stdout or "")
    if not isinstance(data, dict):
        return None, "VARIABLES_PARSE"
    # Railway may nest under variables key
    vars_map = data.get("variables") if isinstance(data.get("variables"), dict) else data
    if not isinstance(vars_map, dict):
        return None, "VARIABLES_SHAPE"

    user = vars_map.get("MONGOUSER") or vars_map.get("MONGO_USER")
    password = vars_map.get("MONGOPASSWORD") or vars_map.get("MONGO_PASSWORD")
    auth_db = vars_map.get("MONGO_AUTH_SOURCE") or "admin"
    mongo_url = vars_map.get("MONGO_URL") or vars_map.get("DATABASE_URL")

    if user and password:
        u = quote(str(user), safe="")
        pw = quote(str(password), safe="")
        uri = f"mongodb://{u}:{pw}@127.0.0.1:{LOCAL_PORT}/?authSource={auth_db}"
        return uri, "from_user_pass"
    if mongo_url and isinstance(mongo_url, str) and mongo_url.startswith("mongodb"):
        # Rewrite host/port to local tunnel; keep userinfo + authSource query if present.
        try:
            parsed = urlparse(mongo_url)
            # Force local tunnel endpoint
            replaced = parsed._replace(
                netloc=f"{parsed.username}:{parsed.password}@127.0.0.1:{LOCAL_PORT}"
                if parsed.username
                else f"127.0.0.1:{LOCAL_PORT}"
            )
            # urlparse password may be None; rebuild carefully
            if parsed.username is not None:
                userinfo = quote(parsed.username, safe="")
                if parsed.password is not None:
                    userinfo += ":" + quote(parsed.password, safe="")
                netloc = f"{userinfo}@127.0.0.1:{LOCAL_PORT}"
            else:
                netloc = f"127.0.0.1:{LOCAL_PORT}"
            replaced = parsed._replace(netloc=netloc)
            return urlunparse(replaced), "from_mongo_url_rewritten"
        except Exception:
            return None, "URI_REWRITE_FAIL"
    return None, "NO_CREDS"


def extract_acquisition(payload: dict) -> dict:
    """Keep only authorized structural fields."""
    cols_out = []
    for row in payload.get("collections") or []:
        if not isinstance(row, dict):
            continue
        entry = {
            "collection": row.get("collection"),
            "present": row.get("present"),
            "domainFocus": row.get("domainFocus"),
        }
        if row.get("present"):
            stats = row.get("stats") or {}
            entry["stats"] = {
                "countKind": stats.get("countKind"),
                "count": stats.get("count"),
                "size": stats.get("size"),
                "storageSize": stats.get("storageSize"),
                "nindexes": stats.get("nindexes"),
                "totalIndexSize": stats.get("totalIndexSize"),
                "error": stats.get("error"),
            }
            idxs = row.get("indexes")
            if isinstance(idxs, list):
                entry["indexes"] = [
                    {
                        "name": ix.get("name"),
                        "key": ix.get("key"),
                        "unique": ix.get("unique"),
                        "sparse": ix.get("sparse"),
                    }
                    for ix in idxs
                    if isinstance(ix, dict)
                ]
            elif isinstance(idxs, dict):
                entry["indexes"] = idxs
            entry["exact"] = row.get("exact")
        cols_out.append(entry)
    return {
        "ok": payload.get("ok"),
        "acquisitionComplete": payload.get("acquisitionComplete"),
        "policy": payload.get("policy"),
        "mongo": payload.get("mongo"),
        "db": payload.get("db"),
        "dbStats": payload.get("dbStats"),
        "collections": cols_out,
        "completeness": payload.get("completeness"),
        "elapsedMs": payload.get("elapsedMs"),
    }


def persist(result: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    os.chmod(OUT, 0o700)
    text = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if re.search(r"mongodb(?:\+srv)?:\/\/", text, re.I):
        text = re.sub(r"mongodb(?:\+srv)?:\/\/\S+", "[REDACTED_URI]", text, flags=re.I)
    path = OUT / "g2b22_result.json"
    path.write_text(text, encoding="utf-8")
    os.chmod(path, 0o600)
    try:
        STAGING.joinpath("g2b22_result.json").write_text(text, encoding="utf-8")
        os.chmod(STAGING / "g2b22_result.json", 0o600)
    except OSError:
        pass


def main() -> int:
    require_auth()
    commands: list[dict] = []
    notes: list[str] = []
    integ = integrity()
    if not integ["ok"]:
        persist(
            {
                "overall": "FAIL",
                "fase": "G2B-22",
                "reason": "INTEGRITY",
                "integrity": integ,
                "mongosh": False,
                "acquire": False,
                "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            }
        )
        print("STOP:INTEGRITY")
        return 10

    ro = static_ro_gates()
    if not ro["ok"]:
        persist(
            {
                "overall": "FAIL",
                "fase": "G2B-22",
                "reason": "RO_POLICY",
                "integrity": integ,
                "ro_policy": ro,
                "mongosh": False,
                "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            }
        )
        print("STOP:RO_POLICY")
        return 11

    # Persist allowlist evidence pre-remote
    (OUT).mkdir(parents=True, exist_ok=True)
    (OUT / "g2b22_allowlist.json").write_text(
        json.dumps({"commands": ALLOWLIST_CMDS, "agg_sha": EXPECT["agg"]}, indent=2) + "\n",
        encoding="utf-8",
    )

    # G2B-39 P6: busy check via ss LISTEN only (no TCP probe).
    if port_listening(LOCAL_PORT):
        persist(
            {
                "overall": "STOP PRECONDITION",
                "fase": "G2B-22",
                "reason": "LOCAL_PORT_BUSY",
                "integrity": integ,
                "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            }
        )
        print("STOP:LOCAL_PORT_BUSY")
        return 18

    identity = verify_railway_identity(commands)
    if not identity.get("ok"):
        persist(
            {
                "overall": "STOP PRECONDITION",
                "fase": "G2B-22",
                "reason": f"IDENTITY_{identity.get('reason')}",
                "integrity": integ,
                "commands": commands,
                "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            }
        )
        print("STOP:IDENTITY")
        return 14

    # G2B-24: fetch creds BEFORE opening tunnel (URI is rewritten to localhost; no tunnel needed).
    uri, uri_src = build_local_uri_from_vars()
    commands.append(
        {
            "name": "railway_variables_mongo_ONCE",
            "argv": [
                "railway",
                "variables",
                "--project",
                PROJECT_ID,
                "--environment",
                ENV_NAME,
                "--service",
                MONGO_NAME,
                "--json",
            ],
            "note": f"creds_source={uri_src}; values not logged; before_tunnel=true",
            "rc": 0 if uri else 1,
        }
    )
    if not uri:
        persist(
            {
                "overall": "FAIL",
                "fase": "G2B-22",
                "reason": f"CREDS_{uri_src}",
                "integrity": integ,
                "identity": identity,
                "commands": commands,
                "mongosh": False,
                "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            }
        )
        print("STOP:CREDS")
        return 20

    tunnel_argv = [
        str(RAIL),
        "connect",
        MONGO_NAME,
        "--project",
        PROJECT_ID,
        "--environment",
        ENV_NAME,
        "--tunnel-only",
        "-P",
        str(LOCAL_PORT),
    ]
    proc = None
    buckets_out: list[str] = []
    buckets_err: list[str] = []
    tunnel_meta: dict = {"attempted": True, "attempts": 1, "retry": False}
    try:
        t0 = time.time()
        proc = subprocess.Popen(
            tunnel_argv,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            stdin=subprocess.DEVNULL,
            start_new_session=True,
        )
        threading.Thread(target=drain, args=(proc.stdout, buckets_out), daemon=True).start()
        threading.Thread(target=drain, args=(proc.stderr, buckets_err), daemon=True).start()
        listen_ok = False
        listen_ready = False
        early = None
        deadline = time.time() + TUNNEL_WAIT_S
        while time.time() < deadline:
            if proc.poll() is not None:
                early = proc.returncode
                break
            # G2B-31/39: readiness = LISTEN observed only — NOT connectivity.
            if port_listening(LOCAL_PORT):
                listen_ok = True
                listen_ready = True
                break
            time.sleep(0.3)
        tunnel_meta.update(
            {
                "listener_ready": listen_ok,
                "listen_ready": listen_ready,
                "listen_ready_means": "listen_observed_nondestructive_NOT_connectivity",
                # legacy alias retained for readers of old reports; same meaning as listen_ready
                "tcp_ready": listen_ready,
                "tcp_ready_means": "DEPRECATED_alias_of_listen_ready_NOT_tcp_probe",
                "early_exit_rc": early,
                "owned_pid": proc.pid,
                "elapsed_s_to_ready": round(time.time() - t0, 3),
                # G2B-43 telemetry (not a demonstrated root-cause fix)
                "stdin_mode": "DEVNULL",
                "stdout_stderr_mode": "PIPE_drain_threads",
                "start_new_session": True,
                "g2b43_owner_continuity": True,
            }
        )
        commands.append(
            {
                "name": "railway_connect_tunnel_only_ONCE",
                "argv": tunnel_argv,
                "note": "single attempt",
                "stdout_scrubbed": scrub_text("".join(buckets_out))[:2000],
                "stderr_scrubbed": scrub_text("".join(buckets_err))[:2000],
            }
        )
        if not (listen_ok and listen_ready):
            tunnel_meta["post_fail_snapshot"] = listener_snapshot(LOCAL_PORT, proc)
            cleanup = kill_owned_tree(proc)
            tunnel_meta["cleanup"] = cleanup
            persist(
                {
                    "overall": "FAIL",
                    "fase": "G2B-22",
                    "reason": "TUNNEL_NOT_READY",
                    "integrity": integ,
                    "identity": identity,
                    "ro_policy": ro,
                    "tunnel": tunnel_meta,
                    "commands": commands,
                    "mongosh": False,
                    "mongosh_invoked": False,
                    "query_documents": False,
                    "acquire_documents": False,
                    "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                }
            )
            print("TUNNEL_FAIL")
            return 1

        def _gate_cmd_record(name: str, gate: dict) -> dict:
            return {
                "name": name,
                "note": "G2B-39 fail-closed LISTEN+owner+AF; no TCP; LISTEN≠connectivity",
                "result": {
                    "ok": gate.get("ok"),
                    "reason": gate.get("reason"),
                    "proc_alive": gate.get("proc_alive"),
                    "listening": gate.get("listening"),
                    "listener_owner_pid": gate.get("listener_owner_pid"),
                    "owner_relation": gate.get("owner_relation"),
                    "tunnel_starttime": gate.get("tunnel_starttime"),
                    "owner_starttime": gate.get("owner_starttime"),
                    "tcp_probe_used": gate.get("tcp_probe_used"),
                    "inspection_error": gate.get("inspection_error"),
                    "pid": gate.get("pid"),
                    "pgid": gate.get("pgid"),
                    "port": gate.get("port"),
                    "timestamp_utc": gate.get("timestamp_utc"),
                    "monotonic_ms": gate.get("monotonic_ms"),
                    "ss_line": gate.get("ss_line"),
                    "local_address": gate.get("local_address"),
                    "address_family": gate.get("address_family"),
                    "ipv4_loopback_compatible": gate.get("ipv4_loopback_compatible"),
                    "address_reason": gate.get("address_reason"),
                    "proc_tree": gate.get("proc_tree"),
                    "owner_tree": gate.get("owner_tree"),
                    "listen_means_connectivity": False,
                },
            }

        # Gate 1
        gate = pre_mongosh_tunnel_gate(proc, LOCAL_PORT)
        tunnel_meta["pre_mongosh"] = gate
        tunnel_meta["gate1_monotonic_ms"] = gate.get("monotonic_ms")
        commands.append(_gate_cmd_record("pre_mongosh_tunnel_gate", gate))
        if not gate.get("ok"):
            tunnel_meta["post_fail_snapshot"] = listener_snapshot(LOCAL_PORT, proc)
            cleanup = kill_owned_tree(proc)
            tunnel_meta["cleanup"] = cleanup
            reason = str(gate.get("reason") or "TUNNEL_NOT_LISTENING_BEFORE_MONGOSH")
            persist(
                {
                    "overall": "FAIL",
                    "fase": "G2B-22",
                    "reason": reason,
                    "integrity": integ,
                    "identity": identity,
                    "ro_policy": ro,
                    "tunnel": tunnel_meta,
                    "commands": commands,
                    "mongosh": False,
                    "mongosh_invoked": False,
                    "query_documents": False,
                    "acquire_documents": False,
                    "retry": False,
                    "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                }
            )
            print(reason)
            return 1

        # G2B-43: pin owner + stability window (300–500 ms) before mongosh. No TCP.
        pin = pin_listener_from_gate(gate)
        tunnel_meta["listener_pin"] = pin
        stable = wait_stable_listener(
            LOCAL_PORT,
            pin,
            stable_ms=STABLE_LISTEN_MS_DEFAULT,
            proc=proc,
        )
        tunnel_meta["listener_stability"] = {
            k: stable.get(k)
            for k in (
                "ok",
                "reason",
                "stable_ms_required",
                "stable_ms_observed",
                "samples",
                "tcp_probe_used",
                "monotonic_ms",
            )
        }
        commands.append(
            {
                "name": "listener_stability_window",
                "note": "G2B-43 continuous pinned LISTEN; no TCP; not connectivity proof",
                "result": tunnel_meta["listener_stability"],
            }
        )
        if not stable.get("ok"):
            tunnel_meta["post_fail_snapshot"] = listener_snapshot(LOCAL_PORT, proc)
            cleanup = kill_owned_tree(proc)
            tunnel_meta["cleanup"] = cleanup
            reason = str(stable.get("reason") or "TUNNEL_LISTENER_STABLE_TIMEOUT")
            persist(
                {
                    "overall": "FAIL",
                    "fase": "G2B-22",
                    "reason": reason,
                    "integrity": integ,
                    "identity": identity,
                    "ro_policy": ro,
                    "tunnel": tunnel_meta,
                    "commands": commands,
                    "mongosh": False,
                    "mongosh_invoked": False,
                    "query_documents": False,
                    "acquire_documents": False,
                    "retry": False,
                    "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                }
            )
            print(reason)
            return 1

        # P4: atomic recheck + pin assert immediately before mongosh.
        recheck = pre_mongosh_tunnel_gate(proc, LOCAL_PORT)
        pin_assert = assert_pinned_listener(LOCAL_PORT, pin, proc)
        tunnel_meta["pre_mongosh_recheck"] = recheck
        tunnel_meta["pre_mongosh_pin_assert"] = pin_assert
        tunnel_meta["gate2_monotonic_ms"] = recheck.get("monotonic_ms")
        commands.append(_gate_cmd_record("pre_mongosh_tunnel_recheck", recheck))
        commands.append(
            {
                "name": "pre_mongosh_pin_assert",
                "note": "G2B-43 pinned owner continuity",
                "result": {
                    "ok": pin_assert.get("ok"),
                    "reason": pin_assert.get("reason"),
                    "listener_owner_pid": pin_assert.get("listener_owner_pid"),
                    "pinned_owner_pid": pin_assert.get("pinned_owner_pid"),
                    "tcp_probe_used": False,
                },
            }
        )
        if not recheck.get("ok") or not pin_assert.get("ok"):
            tunnel_meta["post_fail_snapshot"] = listener_snapshot(LOCAL_PORT, proc)
            cleanup = kill_owned_tree(proc)
            tunnel_meta["cleanup"] = cleanup
            if not pin_assert.get("ok"):
                reason = str(pin_assert.get("reason") or "TUNNEL_LISTENER_PIN_FAILED")
            else:
                reason = str(recheck.get("reason") or "TUNNEL_RECHECK_FAILED")
            persist(
                {
                    "overall": "FAIL",
                    "fase": "G2B-22",
                    "reason": reason,
                    "integrity": integ,
                    "identity": identity,
                    "ro_policy": ro,
                    "tunnel": tunnel_meta,
                    "commands": commands,
                    "mongosh": False,
                    "mongosh_invoked": False,
                    "query_documents": False,
                    "acquire_documents": False,
                    "retry": False,
                    "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                }
            )
            print(reason)
            return 1

        # Single mongosh session: DB identity gate then load G2B-22A agg (listIndexes-only).
        session_eval = (
            f'const __d=db.getSiblingDB("{DB_NAME}");'
            f'if (__d.getName()!=="{DB_NAME}") {{'
            f'print(JSON.stringify({{ok:false,error:"DB_IDENTITY",db:__d.getName()}})); quit(1);}}'
            f'load("{AGG.as_posix()}");'
        )
        mongosh_start_ms = mono_ms()
        tunnel_meta["mongosh_start_monotonic_ms"] = mongosh_start_ms
        try:
            acq = subprocess.run(
                ["mongosh", uri, "--quiet", "--eval", session_eval],
                text=True,
                capture_output=True,
                timeout=90,
                check=False,
            )
            timed_out = False
        except subprocess.TimeoutExpired as e:
            timed_out = True
            acq = type("R", (), {})()
            acq.returncode = -1
            acq.stdout = (e.stdout or "") if isinstance(e.stdout, str) else ""
            acq.stderr = ((e.stderr or "") if isinstance(e.stderr, str) else "") or "MONGOSH_TIMEOUT"
        mongosh_end_ms = mono_ms()
        tunnel_meta["mongosh_end_monotonic_ms"] = mongosh_end_ms
        tunnel_meta["mongosh_elapsed_ms"] = mongosh_end_ms - mongosh_start_ms

        classif = (
            {"reason": "MONGOSH_TIMEOUT", "network_failure": True, "parse_failure": False, "rc": -1}
            if timed_out
            else classify_mongosh_failure(acq.returncode, acq.stdout or "", acq.stderr or "")
        )
        commands.append(
            {
                "name": "mongosh_identity_and_load_agg_ONCE",
                "argv": [
                    "mongosh",
                    "[REDACTED_URI]",
                    "--quiet",
                    "--eval",
                    "identityGate+load(_g2b22_agg_ro.js)",
                ],
                "rc": acq.returncode,
                "stdout_scrubbed": scrub_text(acq.stdout or "")[:2000],
                "stderr_scrubbed": scrub_text(acq.stderr or "")[:2000],
                "classification": classif,
                "note": "single mongosh process; identity then allowlisted agg; first TCP client",
            }
        )

        payload = None if classif.get("network_failure") else parse_json_loose(acq.stdout or "")
        if timed_out or classif.get("network_failure") or not isinstance(payload, dict) or not payload.get("ok"):
            # P1: snapshot AFTER fail BEFORE cleanup
            tunnel_meta["post_fail_snapshot"] = listener_snapshot(LOCAL_PORT, proc)
            tunnel_meta["fail_monotonic_ms"] = mono_ms()
            if classif.get("network_failure") and not timed_out:
                refined = refine_network_failure_reason(
                    str(classif.get("reason") or "MONGOSH_NETWORK_ERROR"),
                    tunnel_meta["post_fail_snapshot"],
                    pin,
                )
                tunnel_meta["failure_refine"] = refined
                classif = {
                    **classif,
                    "refined_reason": refined.get("refined_reason"),
                    "refined": refined.get("refined"),
                }
            cleanup = kill_owned_tree(proc)
            tunnel_meta["cleanup"] = cleanup
            if timed_out:
                reason = "MONGOSH_TIMEOUT"
            elif classif.get("network_failure"):
                reason = str(
                    (classif.get("refined_reason") if classif.get("refined") else None)
                    or classif.get("reason")
                    or "MONGOSH_NETWORK_ERROR"
                )
            else:
                reason = "ACQUIRE_PARSE_OR_NOT_OK"
            persist(
                {
                    "overall": "FAIL",
                    "fase": "G2B-22",
                    "reason": reason,
                    "classification": classif,
                    "integrity": integ,
                    "identity": identity,
                    "tunnel": tunnel_meta,
                    "commands": commands,
                    "mongosh": True,
                    "mongosh_invoked": True,
                    "query_documents": False,
                    "acquire_documents": False,
                    "acq_rc": acq.returncode,
                    "retry": False,
                    "attempts_tunnel": 1,
                    "attempts_acquire": 1,
                    "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                }
            )
            print("ACQUIRE_FAIL")
            return 1

        if payload.get("db") != DB_NAME:
            tunnel_meta["post_fail_snapshot"] = listener_snapshot(LOCAL_PORT, proc)
            cleanup = kill_owned_tree(proc)
            tunnel_meta["cleanup"] = cleanup
            persist(
                {
                    "overall": "FAIL",
                    "fase": "G2B-22",
                    "reason": "DB_MISMATCH_IN_PAYLOAD",
                    "integrity": integ,
                    "identity": identity,
                    "tunnel": tunnel_meta,
                    "commands": commands,
                    "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                }
            )
            print("STOP:DB_MISMATCH")
            return 1

        extracted = extract_acquisition(payload)
        extracted = extract_acquisition(payload)
        cleanup = kill_owned_tree(proc)
        tunnel_meta["cleanup"] = cleanup
        time.sleep(0.3)
        # G2B-39 P6: leftover via ss LISTEN only (post-mongosh; still no probe semantics in gate)
        leftover = port_listening(LOCAL_PORT)
        tunnel_meta["tunnel_left_open"] = bool(leftover)

        complete = bool(extracted.get("acquisitionComplete"))
        overall = "PASS" if complete and not leftover and cleanup.get("cleaned") else (
            "PASS CON LIMITAZIONI" if extracted.get("ok") and not leftover else "FAIL"
        )
        result = {
            "overall": overall,
            "fase": "G2B-22",
            "integrity": integ,
            "ro_policy": ro,
            "identity": identity,
            "tunnel": tunnel_meta,
            "commands": commands,
            "acquisition": extracted,
            "mongosh": True,
            "query_documents": False,
            "find_invoked": False,
            "countDocuments_invoked": False,
            "write_invoked": False,
            "dump_invoked": False,
            "acquire_documents": False,
            "keys_modified": False,
            "railway_modified": False,
            "retry": False,
            "attempts_tunnel": 1,
            "attempts_acquire": 1,
            "g2b21_artifacts_modified": False,
            "v518_modified": False,
            "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        persist(result)
        print("ACQUIRE_" + ("PASS" if overall.startswith("PASS") else "FAIL"))
        print("OVERALL", overall)
        return 0 if overall.startswith("PASS") else 1
    finally:
        if proc is not None and proc.poll() is None:
            kill_owned_tree(proc)
        # wipe any accidental env
        if "MONGO_URL" in os.environ:
            del os.environ["MONGO_URL"]


if __name__ == "__main__":
    raise SystemExit(main())
