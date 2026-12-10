#!/usr/bin/env python3
"""G2B-31 offline tests — non-destructive pre-mongosh gate.

No Railway. No remote tunnel. No real mongosh. No MongoDB.
Proves the gate never calls socket.create_connection / connect.
"""
from __future__ import annotations

import importlib.util
import json
import socket
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
ACQ_PATH = STAGING / "_g2b22_acquire_once.py"
OUT = Path("/tmp/g2b31-offline")
PASS_REASON = "TUNNEL_PROCESS_ALIVE_AND_LISTENING_PRE_MONGOSH"


def load_acq():
    spec = importlib.util.spec_from_file_location("g2b22_acquire_once", ACQ_PATH)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def free_port() -> int:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    port = int(s.getsockname()[1])
    s.close()
    return port


def wait_listen(acq, port: int, timeout: float = 5.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if acq.port_listening(port):
            return True
        time.sleep(0.05)
    return False


def spawn_listener(mode: str, port: int) -> subprocess.Popen:
    """mode: stable | early_exit | alive_no_listen | close_after_client_disconnect"""
    code = r"""
import socket, sys, time, select
mode = sys.argv[1]
port = int(sys.argv[2])
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
if mode == "alive_no_listen":
    print("READY", flush=True)
    time.sleep(60)
    sys.exit(0)
s.bind(("127.0.0.1", port))
s.listen(5)
print("READY", flush=True)
if mode == "early_exit":
    time.sleep(0.35)
    s.close()
    sys.exit(0)
if mode == "close_after_client_disconnect":
    # Accept clients; after each client closes, unbind listen but keep process alive.
    conn, _ = s.accept()
    conn.close()
    s.close()
    time.sleep(60)
    sys.exit(0)
# stable
while True:
    try:
        conn, _ = s.accept()
        conn.close()
    except Exception:
        time.sleep(0.1)
"""
    return subprocess.Popen(
        [sys.executable, "-c", code, mode, str(port)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        stdin=subprocess.DEVNULL,
        start_new_session=True,
    )


def wait_ready(proc: subprocess.Popen) -> None:
    assert proc.stdout is not None
    line = proc.stdout.readline().strip()
    if line != "READY":
        time.sleep(0.15)


def gate_with_connect_trap(acq, proc, port: int) -> tuple[dict, int]:
    """Run gate while trapping any create_connection calls."""
    calls = {"n": 0}

    def boom(*_a, **_k):
        calls["n"] += 1
        raise AssertionError("gate must not call socket.create_connection")

    with mock.patch.object(acq.socket, "create_connection", side_effect=boom):
        # Also patch builtin path used if any
        with mock.patch("socket.create_connection", side_effect=boom):
            gate = acq.pre_mongosh_tunnel_gate(proc, port)
    return gate, calls["n"]


def run_all(acq) -> list[dict]:
    results: list[dict] = []

    # 1) process exited
    port = free_port()
    proc = spawn_listener("early_exit", port)
    wait_ready(proc)
    deadline = time.time() + 5
    while time.time() < deadline and proc.poll() is None:
        time.sleep(0.05)
    gate, nconn = gate_with_connect_trap(acq, proc, port)
    ok = (
        gate.get("ok") is False
        and gate.get("reason") == "TUNNEL_EXITED_BEFORE_MONGOSH"
        and nconn == 0
        and gate.get("tcp_probe_used") is False
    )
    results.append(
        {
            "name": "process_exited",
            "ok": ok,
            "gate": gate,
            "connect_calls_during_gate": nconn,
            "mongosh_invoked": False,
        }
    )
    acq.kill_owned_tree(proc)

    # 2) alive but no listener
    port = free_port()
    proc = spawn_listener("alive_no_listen", port)
    wait_ready(proc)
    time.sleep(0.1)
    gate, nconn = gate_with_connect_trap(acq, proc, port)
    ok = (
        gate.get("ok") is False
        and gate.get("reason") == "TUNNEL_NOT_LISTENING_BEFORE_MONGOSH"
        and nconn == 0
    )
    results.append(
        {
            "name": "listener_absent",
            "ok": ok,
            "gate": gate,
            "connect_calls_during_gate": nconn,
            "mongosh_invoked": False,
        }
    )
    acq.kill_owned_tree(proc)

    # 3) alive + listening → PASS, no connect
    port = free_port()
    proc = spawn_listener("stable", port)
    wait_ready(proc)
    assert wait_listen(acq, port), "stable listen not observed"
    gate, nconn = gate_with_connect_trap(acq, proc, port)
    mongosh_simulated = bool(gate.get("ok"))
    ok = (
        gate.get("ok") is True
        and gate.get("reason") == PASS_REASON
        and nconn == 0
        and gate.get("tcp_probe_used") is False
        and mongosh_simulated
    )
    results.append(
        {
            "name": "alive_and_listening",
            "ok": ok,
            "gate": gate,
            "connect_calls_during_gate": nconn,
            "mongosh_invoked": False,
            "mongosh_simulated": mongosh_simulated,
        }
    )
    acq.kill_owned_tree(proc)

    # 4) probe_then_second_connect_fails — gate must NOT consume; first real client still works
    port = free_port()
    proc = spawn_listener("close_after_client_disconnect", port)
    wait_ready(proc)
    assert wait_listen(acq, port)
    gate, nconn = gate_with_connect_trap(acq, proc, port)
    # After non-destructive PASS, first real TCP client should still connect
    first_client_ok = False
    if gate.get("ok"):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1.0):
                first_client_ok = True
        except OSError:
            first_client_ok = False
    time.sleep(0.2)
    second_client_ok = False
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.5):
            second_client_ok = True
    except OSError:
        second_client_ok = False
    ok = (
        gate.get("ok") is True
        and gate.get("reason") == PASS_REASON
        and nconn == 0
        and first_client_ok is True
        and second_client_ok is False
    )
    results.append(
        {
            "name": "probe_then_second_connect_fails",
            "ok": ok,
            "gate": gate,
            "connect_calls_during_gate": nconn,
            "first_client_after_gate": first_client_ok,
            "second_client_after_first": second_client_ok,
            "mongosh_invoked": False,
            "note": "gate did not consume; first post-gate client is the destructive one",
        }
    )
    acq.kill_owned_tree(proc)

    # 5) inspection fail-closed (ss broken)
    port = free_port()
    proc = spawn_listener("stable", port)
    wait_ready(proc)
    assert wait_listen(acq, port)

    def ss_boom(*_a, **_k):
        raise RuntimeError("ss_unavailable")

    with mock.patch.object(acq.subprocess, "run", side_effect=ss_boom):
        with mock.patch.object(acq.socket, "create_connection", side_effect=AssertionError("no connect")):
            gate = acq.pre_mongosh_tunnel_gate(proc, port)
    ok = (
        gate.get("ok") is False
        and gate.get("reason") == "TUNNEL_LISTENER_INSPECTION_FAILED"
        and gate.get("tcp_probe_used") is False
    )
    results.append(
        {
            "name": "inspection_error_fail_closed",
            "ok": ok,
            "gate": gate,
            "mongosh_invoked": False,
        }
    )
    acq.kill_owned_tree(proc)

    # 6) static: gate source must not call tcp_ok / create_connection
    import inspect as pyinspect

    src = pyinspect.getsource(acq.pre_mongosh_tunnel_gate)
    static_ok = (
        "tcp_ok(" not in src
        and "create_connection(" not in src
        and "inspect_local_listener(" in src
    )
    results.append(
        {
            "name": "static_gate_no_tcp_probe",
            "ok": static_ok,
            "mongosh_invoked": False,
        }
    )

    # 7) AGG pin unchanged
    results.append(
        {
            "name": "agg_pin_unchanged",
            "ok": acq.EXPECT["agg"]
            == "c55217c18f88399a25f3ee3a3b2b697a44f418c7bf9b005c48c77ed42449769e",
            "mongosh_invoked": False,
        }
    )

    return results


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    acq = load_acq()
    results = run_all(acq)
    all_ok = all(r.get("ok") for r in results)
    report = {
        "fase": "G2B-31",
        "offline": True,
        "railway_invoked": False,
        "mongosh_real_invoked": False,
        "all_ok": all_ok,
        "scenarios": results,
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    (OUT / "g2b31_offline_result.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    (STAGING / "g2b31_offline_result.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, indent=2))
    print("G2B31_OFFLINE", "PASS" if all_ok else "FAIL")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
