#!/usr/bin/env python3
"""G2B-38/39 fake tunnel helpers for offline E2E — no Railway, no Mongo, no real mongosh."""
from __future__ import annotations

import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any


def free_port() -> int:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    port = int(s.getsockname()[1])
    s.close()
    return port


def wait_ready(proc: subprocess.Popen, label: str = "READY", timeout: float = 5.0) -> None:
    assert proc.stdout is not None
    deadline = time.time() + timeout
    while time.time() < deadline:
        line = proc.stdout.readline()
        if not line and proc.poll() is not None:
            raise RuntimeError(f"process exited before {label}: rc={proc.returncode}")
        if line and label in line:
            return
        time.sleep(0.01)
    raise TimeoutError(f"timeout waiting for {label}")


def terminate_tree(proc: subprocess.Popen | None) -> None:
    if proc is None:
        return
    if proc.poll() is not None:
        return
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError, OSError):
        try:
            proc.terminate()
        except OSError:
            pass
    try:
        proc.wait(timeout=3)
    except Exception:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except Exception:
            pass


def spawn_ipv4_listener(port: int, *, accept: bool = True, backlog: int = 5) -> subprocess.Popen:
    """LISTEN on 127.0.0.1. If accept=False, never calls accept (still LISTEN)."""
    code = r"""
import socket, sys, time
port=int(sys.argv[1]); accept=sys.argv[2]=="1"; backlog=int(sys.argv[3])
s=socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(("127.0.0.1", port)); s.listen(backlog)
print("READY", flush=True)
if not accept:
    while True:
        time.sleep(60)
while True:
    c,_=s.accept(); c.close()
"""
    return subprocess.Popen(
        [sys.executable, "-c", code, str(port), "1" if accept else "0", str(backlog)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        stdin=subprocess.DEVNULL,
        start_new_session=True,
    )


def spawn_ipv6_only_listener(port: int) -> subprocess.Popen:
    """LISTEN only on ::1 (IPv6 loopback)."""
    code = r"""
import socket, sys, time
port=int(sys.argv[1])
s=socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
try:
    s.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
except OSError:
    pass
s.bind(("::1", port)); s.listen(5)
print("READY", flush=True)
while True:
    c,_=s.accept(); c.close()
"""
    return subprocess.Popen(
        [sys.executable, "-c", code, str(port)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        stdin=subprocess.DEVNULL,
        start_new_session=True,
    )


def spawn_parent_with_child_listener(port: int, depth: int = 1) -> subprocess.Popen:
    """Parent stays alive; descendant at depth owns LISTEN on 127.0.0.1."""
    code = r"""
import os, socket, sys, time
port=int(sys.argv[1]); depth=int(sys.argv[2])

def listen_forever(p):
    s=socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("127.0.0.1", p)); s.listen(5); print("READY", flush=True)
    while True:
        c,_=s.accept(); c.close()

def go(d):
    if d<=0:
        listen_forever(port)
        return
    pid=os.fork()
    if pid==0:
        go(d-1)
        os._exit(0)
    else:
        if d==depth:
            # wait until child prints READY — child prints it
            pass
        while True:
            time.sleep(60)

go(depth)
"""
    proc = subprocess.Popen(
        [sys.executable, "-c", code, str(port), str(depth)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        stdin=subprocess.DEVNULL,
        start_new_session=True,
    )
    wait_ready(proc)
    return proc


def spawn_silent_parent(port: int) -> tuple[subprocess.Popen, subprocess.Popen]:
    """Return (parent_no_listen, foreign_listener) — foreign is not a descendant of parent."""
    parent = subprocess.Popen(
        [sys.executable, "-c", "import time\nwhile True: time.sleep(60)"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
        start_new_session=True,
    )
    foreign = spawn_ipv4_listener(port, accept=True)
    wait_ready(foreign)
    return parent, foreign


def spawn_pgid_sibling_listener(port: int) -> subprocess.Popen:
    """
    Same process group, but listener is NOT a ppid-descendant of the session leader
    in a way classify expects: we fork a child that listens, parent is tunnel.
    Actually for PGID_ONLY we need same pgrp without ppid chain to tunnel.

    Simpler: tunnel process A; separately start listener B with start_new_session=False
    inheriting... hard. Use: parent P forks child C that listens; we pass P as tunnel.
    That is DESCENDANT not PGID_ONLY.

    For PGID_ONLY_UNPROVEN: create process in same pgrp that is NOT descendant.
    Linux: setpgid. Mock via two unrelated processes — classify returns FOREIGN not PGID.

    True PGID_ONLY: start tunnel with start_new_session; from another code path
    join its pgrp — requires privileges.

    Offline approximation used by G2B-35: mock read_proc_identity to claim same pgrp
    without descent. Helpers expose `fake_identities_pgid_only()` for that.
    """
    raise NotImplementedError("use identity mocks for PGID_ONLY; see suite T16")


def fake_identities_pgid_only(tunnel_pid: int = 100, owner_pid: int = 200) -> dict[str, dict]:
    return {
        str(tunnel_pid): {"pid": tunnel_pid, "ppid": 1, "pgrp": 50, "starttime": 1000},
        str(owner_pid): {"pid": owner_pid, "ppid": 1, "pgrp": 50, "starttime": 2000},
    }


def fake_identities_pid_reuse(pid: int = 81) -> dict[str, dict]:
    """Same PID number appearing twice with different starttimes — simulated via sequential reads."""
    return {
        "tunnel": {"pid": pid, "ppid": 1, "pgrp": pid, "starttime": 1000},
        "owner": {"pid": pid, "ppid": 1, "pgrp": pid, "starttime": 9999},
    }


def spawn_parent_child_kill_child(port: int) -> tuple[subprocess.Popen, int]:
    """Parent stays alive; child owns LISTEN then is killed (G2B-41 pattern offline).

    Returns (parent_proc, child_pid_before_kill). After return, child is dead and
    LISTEN should be gone; parent remains.
    """
    parent = spawn_parent_with_child_listener(port, depth=1)
    # Discover child owner via ss-equivalent: poll /proc children or use port owner
    # Caller uses acquire.inspect — here we find listener pid from /proc/net is hard;
    # read from ss by returning after READY and letting suite inspect, then kill.
    # For convenience: walk children of parent.
    child_pid = None
    deadline = time.time() + 3
    while time.time() < deadline and child_pid is None:
        try:
            for name in os.listdir(f"/proc/{parent.pid}/task/{parent.pid}/children"):
                pass
        except OSError:
            pass
        # /proc/<pid>/task/*/children may be empty on some kernels; use pstree walk
        try:
            for ent in Path("/proc").iterdir():
                if not ent.name.isdigit():
                    continue
                try:
                    st = (ent / "stat").read_text(encoding="utf-8")
                except OSError:
                    continue
                # ppid field
                rparen = st.rfind(")")
                if rparen < 0:
                    continue
                parts = st[rparen + 1 :].split()
                if len(parts) < 2:
                    continue
                ppid = int(parts[1])
                if ppid == parent.pid:
                    child_pid = int(ent.name)
                    break
        except OSError:
            pass
        if child_pid is None:
            time.sleep(0.05)
    if child_pid is None:
        terminate_tree(parent)
        raise RuntimeError("child_listener_pid_not_found")
    os.kill(int(child_pid), signal.SIGKILL)
    time.sleep(0.15)
    return parent, int(child_pid)


def railway_banner_sample() -> str:
    """Railway-like banner with User/Password — for scrub tests only (fake values)."""
    return (
        "MongoDB tunnel open — point an external client at:\n"
        "\n"
        "  Host:     127.0.0.1\n"
        "  Port:     27118\n"
        "  User:     fakeuser\n"
        "  Password: fakepassword_do_not_leak\n"
        "\n"
        "  URL:      mongodb://fakeuser:fakepassword_do_not_leak@127.0.0.1:27118\n"
    )


def connect_refused_stderr() -> str:
    return "MongoNetworkError: connect ECONNREFUSED 127.0.0.1:27118"


def timeout_stderr() -> str:
    return "MongoNetworkError: connection timed out"


def parse_ok_stdout() -> str:
    return '{"ok":true,"db":"omnia","acquisitionComplete":true}\n'


def parse_bad_stdout() -> str:
    return "not-json-{{{{"


def client_connect(host: str, port: int, timeout: float = 0.5) -> dict[str, Any]:
    """Test-only client (NOT used by gate). Simulates mongosh TCP connect outcome."""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return {"ok": True, "error": None}
    except ConnectionRefusedError:
        return {"ok": False, "error": "ECONNREFUSED"}
    except TimeoutError:
        return {"ok": False, "error": "TIMEOUT"}
    except OSError as e:
        return {"ok": False, "error": type(e).__name__}
