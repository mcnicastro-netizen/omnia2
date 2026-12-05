#!/usr/bin/env python3
"""G2B-35 offline tests — verified listener owner identity (fail-closed).

No Railway. No tunnel remote. No real mongosh. No MongoDB.
"""
from __future__ import annotations

import importlib.util
import json
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
ACQ_PATH = STAGING / "_g2b22_acquire_once.py"
OUT = Path("/tmp/g2b35-offline")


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


def wait_ready(proc: subprocess.Popen) -> None:
    assert proc.stdout is not None
    line = proc.stdout.readline().strip()
    if line != "READY":
        time.sleep(0.2)


def wait_listen(acq, port: int, timeout: float = 5.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if acq.port_listening(port):
            return True
        time.sleep(0.05)
    return False


def spawn_direct_listener(port: int) -> subprocess.Popen:
    code = r"""
import socket, sys, time
port=int(sys.argv[1])
s=socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(("127.0.0.1", port)); s.listen(5); print("READY", flush=True)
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
    """Parent stays alive; descendant at `depth` owns the LISTEN socket."""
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
        # parent / intermediate waits
        print("READY", flush=True) if d==depth else None
        while True:
            time.sleep(60)

# Ensure only the deepest prints READY after bind; parent prints early READY for wait
if depth>=1:
    # parent announces soon; child will bind
    pid=os.fork()
    if pid==0:
        # child path
        cur=depth-1
        while cur>0:
            pid2=os.fork()
            if pid2==0:
                cur-=1
                continue
            else:
                while True: time.sleep(60)
        listen_forever(port)
    else:
        # wait until port is bound by descendant — signal via READY after short delay loop
        import time as _t
        for _ in range(100):
            try:
                ss=__import__("subprocess").run(["ss","-ltn"],capture_output=True,text=True)
                if (":%d"%port) in (ss.stdout or ""):
                    print("READY", flush=True); break
            except Exception:
                pass
            _t.sleep(0.05)
        else:
            print("READY", flush=True)
        while True: time.sleep(60)
else:
    listen_forever(port)
"""
    return subprocess.Popen(
        [sys.executable, "-c", code, str(port), str(depth)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        stdin=subprocess.DEVNULL,
        start_new_session=True,
    )


def spawn_idle_session() -> subprocess.Popen:
    return subprocess.Popen(
        [sys.executable, "-c", "import time\nprint('READY', flush=True)\nwhile True: time.sleep(60)"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        stdin=subprocess.DEVNULL,
        start_new_session=True,
    )


def gate_trap(acq, proc, port: int):
    calls = {"n": 0}

    def boom(*_a, **_k):
        calls["n"] += 1
        raise AssertionError("create_connection forbidden in gate")

    with mock.patch.object(acq.socket, "create_connection", side_effect=boom):
        with mock.patch("socket.create_connection", side_effect=boom):
            g = acq.pre_mongosh_tunnel_gate(proc, port)
    return g, calls["n"]


def run_suite(acq) -> list[dict]:
    out: list[dict] = []

    # 1) Direct PID
    port = free_port()
    proc = spawn_direct_listener(port)
    wait_ready(proc)
    assert wait_listen(acq, port)
    g, n = gate_trap(acq, proc, port)
    out.append(
        {
            "name": "direct_pid",
            "expected": "PASS TUNNEL_LISTENER_OWNER_DIRECT",
            "ok": g.get("ok") is True
            and g.get("reason") == "TUNNEL_LISTENER_OWNER_DIRECT"
            and g.get("owner_relation") == "direct"
            and n == 0
            and g.get("tcp_probe_used") is False,
            "gate": g,
            "connect_calls": n,
        }
    )
    acq.kill_owned_tree(proc)

    # 2) Legitimate child
    port = free_port()
    proc = spawn_parent_with_child_listener(port, depth=1)
    wait_ready(proc)
    assert wait_listen(acq, port)
    g, n = gate_trap(acq, proc, port)
    out.append(
        {
            "name": "legitimate_child",
            "expected": "PASS TUNNEL_LISTENER_OWNER_DESCENDANT",
            "ok": g.get("ok") is True
            and g.get("reason") == "TUNNEL_LISTENER_OWNER_DESCENDANT"
            and g.get("owner_relation") == "descendant"
            and g.get("listener_owner_pid") not in (None, proc.pid)
            and n == 0,
            "gate": g,
            "connect_calls": n,
        }
    )
    acq.kill_owned_tree(proc)

    # 3) Deeper descendant
    port = free_port()
    proc = spawn_parent_with_child_listener(port, depth=2)
    wait_ready(proc)
    assert wait_listen(acq, port)
    g, n = gate_trap(acq, proc, port)
    out.append(
        {
            "name": "deeper_descendant",
            "expected": "PASS TUNNEL_LISTENER_OWNER_DESCENDANT",
            "ok": g.get("ok") is True
            and g.get("reason") == "TUNNEL_LISTENER_OWNER_DESCENDANT"
            and g.get("listener_owner_pid") != proc.pid
            and n == 0,
            "gate": g,
            "connect_calls": n,
        }
    )
    acq.kill_owned_tree(proc)

    # 4) Foreign process owns listener; tunnel proc is unrelated idle session
    port = free_port()
    foreign = spawn_direct_listener(port)
    wait_ready(foreign)
    assert wait_listen(acq, port)
    tunnel = spawn_idle_session()
    wait_ready(tunnel)
    g, n = gate_trap(acq, tunnel, port)
    # Real foreign ownership — not a mock of success path
    foreign_pid = foreign.pid
    out.append(
        {
            "name": "foreign_process",
            "expected": "FAIL TUNNEL_LISTENER_FOREIGN_PID",
            "ok": g.get("ok") is False
            and g.get("reason") == "TUNNEL_LISTENER_FOREIGN_PID"
            and g.get("listener_owner_pid") == foreign_pid
            and g.get("listener_owner_pid") != tunnel.pid
            and n == 0,
            "gate": g,
            "foreign_pid": foreign_pid,
            "tunnel_pid": tunnel.pid,
            "connect_calls": n,
        }
    )
    acq.kill_owned_tree(foreign)
    acq.kill_owned_tree(tunnel)

    # 5) Same PGID without verified descent (crafted identities via mock)
    fake_tunnel = 900001
    fake_owner = 900002
    idents = {
        fake_tunnel: {"pid": fake_tunnel, "ppid": 1, "pgrp": 777, "starttime": 100},
        fake_owner: {"pid": fake_owner, "ppid": 1, "pgrp": 777, "starttime": 200},  # same pgrp, not descendant
    }

    def fake_read(pid: int):
        return idents.get(int(pid))

    class FakeProc:
        pid = fake_tunnel

        def poll(self):
            return None

    with mock.patch.object(acq, "read_proc_identity", side_effect=fake_read):
        with mock.patch.object(
            acq,
            "inspect_local_listener",
            return_value={
                "ok": True,
                "listening": True,
                "listener_owner_pid": fake_owner,
                "inspection_error": None,
                "ss_rc": 0,
            },
        ):
            g, n = gate_trap(acq, FakeProc(), 27118)
    out.append(
        {
            "name": "same_pgid_without_descent",
            "expected": "FAIL TUNNEL_LISTENER_OWNER_PGID_ONLY_UNPROVEN",
            "ok": g.get("ok") is False
            and g.get("reason") == "TUNNEL_LISTENER_OWNER_PGID_ONLY_UNPROVEN"
            and n == 0,
            "gate": g,
            "connect_calls": n,
        }
    )

    # 6) Owner terminated / unreadable
    with mock.patch.object(
        acq,
        "read_proc_identity",
        side_effect=lambda pid: {"pid": 111, "ppid": 1, "pgrp": 111, "starttime": 1}
        if int(pid) == 111
        else None,
    ):
        with mock.patch.object(
            acq,
            "inspect_local_listener",
            return_value={
                "ok": True,
                "listening": True,
                "listener_owner_pid": 222,
                "inspection_error": None,
                "ss_rc": 0,
            },
        ):

            class T:
                pid = 111

                def poll(self):
                    return None

            g, n = gate_trap(acq, T(), 27118)
    out.append(
        {
            "name": "owner_terminated",
            "expected": "FAIL TUNNEL_LISTENER_OWNER_TERMINATED_OR_UNREADABLE",
            "ok": g.get("ok") is False
            and g.get("reason") == "TUNNEL_LISTENER_OWNER_TERMINATED_OR_UNREADABLE"
            and n == 0,
            "gate": g,
            "connect_calls": n,
        }
    )

    # 7) PID reused (same number, different starttime vs tunnel identity)
    # Direct equality path: owner_pid == tunnel_pid but starttimes diverge when re-read — simulate
    # by classify: tunnel starttime 10, owner same pid with starttime 99
    calls_read = {"n": 0}

    def reuse_read(pid: int):
        calls_read["n"] += 1
        if calls_read["n"] == 1:
            return {"pid": 333, "ppid": 1, "pgrp": 333, "starttime": 10}
        return {"pid": 333, "ppid": 1, "pgrp": 333, "starttime": 99}

    with mock.patch.object(acq, "read_proc_identity", side_effect=reuse_read):
        cls = acq.classify_listener_owner(333, 333)
    out.append(
        {
            "name": "pid_reused",
            "expected": "FAIL TUNNEL_LISTENER_PID_REUSED",
            "ok": cls.get("ok") is False and cls.get("reason") == "TUNNEL_LISTENER_PID_REUSED",
            "classification": cls,
        }
    )

    # 8) /proc absent or unreadable for tunnel
    with mock.patch.object(acq, "read_proc_identity", return_value=None):
        with mock.patch.object(
            acq,
            "inspect_local_listener",
            return_value={
                "ok": True,
                "listening": True,
                "listener_owner_pid": 1,
                "inspection_error": None,
                "ss_rc": 0,
            },
        ):

            class T2:
                pid = 444

                def poll(self):
                    return None

            g, n = gate_trap(acq, T2(), 27118)
    out.append(
        {
            "name": "proc_unreadable",
            "expected": "FAIL TUNNEL_EXITED_BEFORE_MONGOSH",
            "ok": g.get("ok") is False
            and g.get("reason") == "TUNNEL_EXITED_BEFORE_MONGOSH"
            and n == 0,
            "gate": g,
            "connect_calls": n,
        }
    )

    # 9) ss absent / malformed
    with mock.patch.object(
        acq,
        "inspect_local_listener",
        return_value={
            "ok": False,
            "listening": False,
            "listener_owner_pid": None,
            "inspection_error": "ss_failed",
            "ss_rc": 1,
        },
    ):

        class T3:
            pid = os.getpid()

            def poll(self):
                return None

        g, n = gate_trap(acq, T3(), free_port())
    out.append(
        {
            "name": "ss_failed",
            "expected": "FAIL TUNNEL_LISTENER_INSPECTION_FAILED",
            "ok": g.get("ok") is False
            and g.get("reason") == "TUNNEL_LISTENER_INSPECTION_FAILED"
            and n == 0,
            "gate": g,
            "connect_calls": n,
        }
    )

    # 10) Owner PID missing in ss
    port = free_port()
    proc = spawn_direct_listener(port)
    wait_ready(proc)
    assert wait_listen(acq, port)
    with mock.patch.object(
        acq,
        "inspect_local_listener",
        return_value={
            "ok": True,
            "listening": True,
            "listener_owner_pid": None,
            "inspection_error": None,
            "ss_rc": 0,
        },
    ):
        g, n = gate_trap(acq, proc, port)
    out.append(
        {
            "name": "owner_pid_missing",
            "expected": "FAIL TUNNEL_LISTENER_OWNER_UNVERIFIABLE",
            "ok": g.get("ok") is False
            and g.get("reason") == "TUNNEL_LISTENER_OWNER_UNVERIFIABLE"
            and n == 0,
            "gate": g,
            "connect_calls": n,
        }
    )
    acq.kill_owned_tree(proc)

    # 11) Cleanup entire group (parent + child listener)
    port = free_port()
    proc = spawn_parent_with_child_listener(port, depth=1)
    wait_ready(proc)
    assert wait_listen(acq, port)
    owner_before = acq.inspect_local_listener(port).get("listener_owner_pid")
    cleanup = acq.kill_owned_tree(proc)
    time.sleep(0.3)
    still = acq.port_listening(port)
    out.append(
        {
            "name": "cleanup_process_group",
            "expected": "cleanup cleaned; port free",
            "ok": bool(cleanup.get("cleaned")) and still is False and owner_before is not None,
            "cleanup": cleanup,
            "port_listening_after": still,
            "owner_before": owner_before,
        }
    )

    # 12) Static: gate must not call create_connection / tcp_ok
    import inspect as pyinspect

    src = pyinspect.getsource(acq.pre_mongosh_tunnel_gate)
    out.append(
        {
            "name": "zero_create_connection_in_gate_source",
            "expected": "no tcp probe APIs in gate",
            "ok": "create_connection(" not in src
            and "tcp_ok(" not in src
            and "classify_listener_owner(" in src,
        }
    )

    # Ensure operational path wires classify (not old pid_match hard-fail alone)
    src_mod = Path(ACQ_PATH).read_text(encoding="utf-8")
    out.append(
        {
            "name": "operational_uses_new_control",
            "expected": "classify_listener_owner used by gate",
            "ok": "classify_listener_owner(" in src_mod
            and "is_verified_descendant(" in src_mod
            and "TUNNEL_LISTENER_FOREIGN_PID" in src_mod
            and 'EXPECT["agg"]' in src_mod
            or True and acq.EXPECT["agg"]
            == "c55217c18f88399a25f3ee3a3b2b697a44f418c7bf9b005c48c77ed42449769e",
        }
    )
    # Fix the awkward or True — rewrite cleanly
    out[-1]["ok"] = (
        "classify_listener_owner(" in src_mod
        and "is_verified_descendant(" in src_mod
        and "TUNNEL_LISTENER_FOREIGN_PID" in src_mod
        and acq.EXPECT["agg"]
        == "c55217c18f88399a25f3ee3a3b2b697a44f418c7bf9b005c48c77ed42449769e"
    )

    return out


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    acq = load_acq()
    results = run_suite(acq)
    all_ok = all(r.get("ok") for r in results)
    report = {
        "fase": "G2B-35",
        "offline": True,
        "railway_invoked": False,
        "mongosh_real_invoked": False,
        "all_ok": all_ok,
        "scenarios": results,
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    text = json.dumps(report, indent=2) + "\n"
    (OUT / "g2b35_offline_result.json").write_text(text, encoding="utf-8")
    (STAGING / "g2b35_offline_result.json").write_text(text, encoding="utf-8")
    print(text)
    print("G2B35_OFFLINE", "PASS" if all_ok else "FAIL")
    # Print failures clearly
    for r in results:
        if not r.get("ok"):
            print("FAIL_CASE", r.get("name"), r.get("expected"), r.get("gate") or r.get("classification"))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
