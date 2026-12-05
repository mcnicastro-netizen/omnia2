#!/usr/bin/env python3
"""G2B-24 offline tunnel lifecycle tests — local mock listeners only.

No Railway. No remote tunnel. No real mongosh. No MongoDB.
Exercises pre_mongosh_tunnel_gate from _g2b22_acquire_once.py.
"""
from __future__ import annotations

import importlib.util
import json
import socket
import subprocess
import sys
import time
from pathlib import Path

STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
ACQ_PATH = STAGING / "_g2b22_acquire_once.py"
OUT = Path("/tmp/g2b24-offline")
FORBIDDEN_BINARIES = ("railway", "mongosh")


def load_acq():
    spec = importlib.util.spec_from_file_location("g2b22_acquire_once", ACQ_PATH)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def free_port() -> int:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return int(port)


def wait_tcp(port: int, timeout: float = 5.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.3):
                return True
        except OSError:
            time.sleep(0.05)
    return False


def spawn_listener(mode: str, port: int) -> subprocess.Popen:
    """mode: stable | oneshot | early_exit"""
    code = r"""
import socket, sys, time
mode = sys.argv[1]
port = int(sys.argv[2])
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(("127.0.0.1", port))
s.listen(5)
print("READY", flush=True)
if mode == "early_exit":
    time.sleep(0.4)
    s.close()
    sys.exit(0)
if mode == "oneshot":
    conn, _ = s.accept()
    conn.close()
    s.close()
    # process stays alive without listener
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


def assert_no_forbidden_spawned(argv_seen: list[str]) -> None:
    joined = " ".join(argv_seen).lower()
    for b in FORBIDDEN_BINARIES:
        if b in joined:
            raise AssertionError(f"forbidden binary referenced in test path: {b}")


def run_scenario(name: str, mode: str, acq) -> dict:
    port = free_port()
    proc = spawn_listener(mode, port)
    mongosh_invoked = False
    mongosh_simulated = False
    cleanup = None
    try:
        # wait READY line (bind complete). Do NOT connect yet for oneshot —
        # the first tcp_ok is the readiness probe and consumes the sole accept.
        assert proc.stdout is not None
        line = proc.stdout.readline().strip()
        if line != "READY":
            time.sleep(0.2)

        initial_tcp = False
        if mode == "oneshot":
            # Simulate G2B-22 readiness probe (consumes oneshot accept)
            initial_tcp = bool(acq.tcp_ok("127.0.0.1", port, 1.0))
            assert initial_tcp, f"{name}: oneshot must pass initial tcp probe"
            time.sleep(0.35)  # allow listener close while process stays alive
        elif mode == "stable":
            assert wait_tcp(port), f"{name}: initial readiness TCP failed"
            initial_tcp = bool(acq.tcp_ok("127.0.0.1", port, 1.0))
            assert initial_tcp, f"{name}: stable must pass initial tcp"
        elif mode == "early_exit":
            # wait until process exits
            deadline = time.time() + 5
            while time.time() < deadline and proc.poll() is None:
                time.sleep(0.05)
            assert proc.poll() is not None, f"{name}: process should have exited"

        gate = acq.pre_mongosh_tunnel_gate(proc, port)
        if gate.get("ok"):
            # Simulated mongosh only — never invoke real mongosh binary
            mongosh_simulated = True
            mongosh_invoked = False
        else:
            mongosh_invoked = False
            mongosh_simulated = False

        expected_ok = mode == "stable"
        if mode == "stable":
            assert gate.get("ok") is True, gate
            assert gate.get("reason") == "TUNNEL_USABLE_PRE_MONGOSH", gate
            assert mongosh_simulated and not mongosh_invoked
        elif mode == "oneshot":
            assert gate.get("ok") is False, gate
            assert gate.get("reason") in (
                "TUNNEL_LOST_BEFORE_MONGOSH",
                "TUNNEL_EXITED_BEFORE_MONGOSH",
            ), gate
            assert not mongosh_invoked and not mongosh_simulated
        elif mode == "early_exit":
            assert gate.get("ok") is False, gate
            assert gate.get("reason") == "TUNNEL_EXITED_BEFORE_MONGOSH", gate
            assert not mongosh_invoked and not mongosh_simulated

        return {
            "name": name,
            "mode": mode,
            "ok": True,
            "gate": gate,
            "initial_tcp": initial_tcp if mode != "early_exit" else False,
            "mongosh_invoked": mongosh_invoked,
            "mongosh_simulated": mongosh_simulated,
            "expected_ok": expected_ok,
        }
    except Exception as e:
        return {
            "name": name,
            "mode": mode,
            "ok": False,
            "error": str(e),
            "mongosh_invoked": mongosh_invoked,
            "mongosh_simulated": mongosh_simulated,
        }
    finally:
        cleanup = acq.kill_owned_tree(proc)
        # ensure port free
        time.sleep(0.1)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    assert_no_forbidden_spawned([str(ACQ_PATH), "offline_test"])
    acq = load_acq()
    # Sanity: gate helpers exist; AGG pin constant untouched in module EXPECT
    assert hasattr(acq, "pre_mongosh_tunnel_gate")
    assert acq.EXPECT["agg"] == "c55217c18f88399a25f3ee3a3b2b697a44f418c7bf9b005c48c77ed42449769e"

    results = [
        run_scenario("oneshot_listener", "oneshot", acq),
        run_scenario("stable_listener", "stable", acq),
        run_scenario("early_exit", "early_exit", acq),
    ]
    all_ok = all(r.get("ok") for r in results)
    report = {
        "fase": "G2B-24",
        "offline": True,
        "railway_invoked": False,
        "mongosh_real_invoked": False,
        "all_ok": all_ok,
        "scenarios": results,
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    out_path = OUT / "g2b24_offline_result.json"
    out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    staging_copy = STAGING / "g2b24_offline_result.json"
    staging_copy.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    print("G2B24_OFFLINE", "PASS" if all_ok else "FAIL")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
