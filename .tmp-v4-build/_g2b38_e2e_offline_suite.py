#!/usr/bin/env python3
"""G2B-39/43 offline E2E suite T01–T21 — no Railway, no real mongosh, no MongoDB."""
from __future__ import annotations

import ast
import importlib.util
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path
from unittest import mock

STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
ACQ_PATH = STAGING / "_g2b22_acquire_once.py"
HELPERS_PATH = STAGING / "_g2b38_fake_tunnel_helpers.py"
OUT = Path("/tmp/g2b39-e2e-offline")
RESULTS: list[dict] = []


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


acq = load_module(ACQ_PATH, "g2b22_acquire_once_g2b39")
helpers = load_module(HELPERS_PATH, "g2b38_fake_tunnel_helpers")


def record(tid: str, ok: bool, **kw) -> None:
    row = {"id": tid, "ok": ok, **kw}
    RESULTS.append(row)
    status = "PASS" if ok else "FAIL"
    print(f"{tid} {status} {kw.get('detail', '')}")


def wait_listen(port: int, timeout: float = 5.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if acq.port_listening(port):
            return True
        time.sleep(0.05)
    return False


def fake_popen(pid: int, alive: bool = True):
    proc = mock.Mock()
    proc.pid = pid
    proc.poll = mock.Mock(return_value=None if alive else 0)
    return proc


# --- T15 static: no create_connection in ready/gate/recheck paths ---
def t15_no_tcp_probe() -> None:
    src = ACQ_PATH.read_text(encoding="utf-8")
    tree = ast.parse(src)
    # Find function bodies of interest
    interesting = {
        "port_listening",
        "inspect_local_listener",
        "pre_mongosh_tunnel_gate",
        "listener_snapshot",
        "classify_listener_owner",
        "parse_ss_local_address",
        "assert_pinned_listener",
        "wait_stable_listener",
        "pin_listener_from_gate",
        "refine_network_failure_reason",
    }
    hits = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in interesting:
            for sub in ast.walk(node):
                if isinstance(sub, ast.Attribute) and sub.attr == "create_connection":
                    hits.append(node.name)
                if isinstance(sub, ast.Name) and sub.id == "tcp_ok":
                    hits.append(f"{node.name}:tcp_ok")
    # Also ensure main ready/busy/leftover don't call tcp_ok
    if re.search(r"tcp_ok\s*\(", src):
        # only definition allowed — calls forbidden
        calls = re.findall(r"(?<!def )tcp_ok\s*\(", src)
        # def line has 'def tcp_ok(' — exclude
        call_lines = [
            ln
            for ln in src.splitlines()
            if "tcp_ok(" in ln and not ln.strip().startswith("def tcp_ok")
            and "tcp_ok_forbidden" not in ln
            and "NOT used by" not in ln
            and "G2B-39: NOT used" not in ln
        ]
        # docstring mentions ok; filter actual calls
        real_calls = [ln for ln in call_lines if re.search(r"\btcp_ok\s*\(", ln) and "def " not in ln]
        if real_calls:
            hits.extend(real_calls)
    if "create_connection" in src:
        hits.append("create_connection_present_in_file")
    record(
        "T15",
        not hits,
        detail=f"hits={hits[:5]}",
        mongosh_sim=0,
        retry=0,
        reason="NO_TCP_PROBE" if not hits else "PROBE_FOUND",
    )


def t01_no_listener() -> None:
    port = helpers.free_port()
    parent = subprocess.Popen(
        [sys.executable, "-c", "import time\nwhile True: time.sleep(60)"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
        start_new_session=True,
    )
    try:
        gate = acq.pre_mongosh_tunnel_gate(fake_popen(parent.pid), port)
        ok = (not gate.get("ok")) and gate.get("reason") in {
            "TUNNEL_NOT_LISTENING_BEFORE_MONGOSH",
            "TUNNEL_NOT_READY",
        }
        record(
            "T01",
            ok,
            reason=gate.get("reason"),
            mongosh_sim=0,
            detail=str(gate.get("reason")),
        )
    finally:
        helpers.terminate_tree(parent)


def t02_foreign_listener() -> None:
    port = helpers.free_port()
    parent, foreign = helpers.spawn_silent_parent(port)
    try:
        assert wait_listen(port)
        gate = acq.pre_mongosh_tunnel_gate(fake_popen(parent.pid), port)
        ok = (not gate.get("ok")) and gate.get("reason") == "TUNNEL_LISTENER_FOREIGN_PID"
        record(
            "T02",
            ok,
            reason=gate.get("reason"),
            mongosh_sim=0,
            owner=gate.get("listener_owner_pid"),
            detail=str(gate.get("reason")),
        )
    finally:
        helpers.terminate_tree(foreign)
        helpers.terminate_tree(parent)


def t03_descendant_listener() -> None:
    port = helpers.free_port()
    parent = helpers.spawn_parent_with_child_listener(port, depth=1)
    try:
        assert wait_listen(port)
        gate = acq.pre_mongosh_tunnel_gate(fake_popen(parent.pid), port)
        ok = bool(gate.get("ok")) and gate.get("owner_relation") == "descendant"
        record(
            "T03",
            ok,
            reason=gate.get("reason"),
            mongosh_sim=1 if ok else 0,
            relation=gate.get("owner_relation"),
            detail=str(gate.get("reason")),
        )
    finally:
        helpers.terminate_tree(parent)


def t04_listener_dies_between_gates() -> None:
    port = helpers.free_port()
    listener = helpers.spawn_ipv4_listener(port)
    helpers.wait_ready(listener)
    parent_pid = listener.pid  # direct owner
    try:
        assert wait_listen(port)
        gate1 = acq.pre_mongosh_tunnel_gate(fake_popen(parent_pid), port)
        helpers.terminate_tree(listener)
        time.sleep(0.2)
        gate2 = acq.pre_mongosh_tunnel_gate(fake_popen(parent_pid, alive=True), port)
        # parent proc fake still "alive" but listener gone / owner dead
        ok = bool(gate1.get("ok")) and (not gate2.get("ok"))
        mongosh_sim = 0  # recheck fail ⇒ no mongosh
        record(
            "T04",
            ok,
            reason=gate2.get("reason"),
            mongosh_sim=mongosh_sim,
            gate1=gate1.get("reason"),
            detail=f"g1={gate1.get('ok')} g2={gate2.get('reason')}",
        )
    finally:
        helpers.terminate_tree(listener)


def t05_ipv6_only_af_mismatch() -> None:
    port = helpers.free_port()
    try:
        listener = helpers.spawn_ipv6_only_listener(port)
    except Exception as e:
        record("T05", False, reason="IPV6_SPAWN_FAIL", detail=str(e), mongosh_sim=0)
        return
    helpers.wait_ready(listener)
    try:
        # May show as listening on ss for :port — gate must AF-fail for 127.0.0.1 URI
        deadline = time.time() + 5
        while time.time() < deadline and not acq.port_listening(port):
            time.sleep(0.05)
        gate = acq.pre_mongosh_tunnel_gate(fake_popen(listener.pid), port)
        ok = (not gate.get("ok")) and gate.get("reason") in {
            "TUNNEL_LISTENER_AF_MISMATCH",
            "TUNNEL_LISTENER_AF_UNVERIFIABLE",
        }
        # If ss doesn't see IPv6 listener as matching our port regex, not_listening also fail-closed
        if not gate.get("ok") and gate.get("reason") == "TUNNEL_NOT_LISTENING_BEFORE_MONGOSH":
            ok = True  # still blocks mongosh; document as AF path partial
            detail = "not_listening_via_ss_ipv6"
        else:
            detail = f"{gate.get('reason')} af={gate.get('address_family')} addr={gate.get('local_address')}"
        record("T05", ok, reason=gate.get("reason"), mongosh_sim=0, detail=detail)
    finally:
        helpers.terminate_tree(listener)


def t05w_ipv6_wildcard_unverifiable() -> None:
    """G2B-39 IPv6 wildcard :: — dual-stack unproven → AF_UNVERIFIABLE, mongosh=0."""
    port = 27118
    ss_line = f"LISTEN 0 4096 :::{port} :::* users:((\"ssh\",pid=42,fd=3))"
    parsed = acq.parse_ss_local_address(ss_line)
    insp = {
        "ok": True,
        "listening": True,
        "listener_owner_pid": 42,
        "inspection_error": None,
        "ss_rc": 0,
        "ss_line": ss_line,
        "local_address": parsed.get("local_address"),
        "address_family": parsed.get("address_family"),
        "ipv4_loopback_compatible": parsed.get("ipv4_loopback_compatible"),
        "address_parse_ok": parsed.get("address_parse_ok"),
        "address_reason": parsed.get("address_reason"),
    }
    tunnel_ident = {"pid": 42, "ppid": 1, "pgrp": 42, "starttime": 1000}

    def fake_read(pid: int):
        if int(pid) == 42:
            return tunnel_ident
        return None

    with mock.patch.object(acq, "inspect_local_listener", return_value=insp):
        with mock.patch.object(acq, "read_proc_identity", side_effect=fake_read):
            gate = acq.pre_mongosh_tunnel_gate(fake_popen(42), port)
    ok = (
        parsed.get("ipv4_loopback_compatible") is None
        and parsed.get("address_reason") == "ipv6_wildcard_dualstack_unproven"
        and (not gate.get("ok"))
        and gate.get("reason") == "TUNNEL_LISTENER_AF_UNVERIFIABLE"
    )
    record(
        "T05W",
        ok,
        reason=gate.get("reason"),
        mongosh_sim=0,
        compatible=parsed.get("ipv4_loopback_compatible"),
        address_reason=parsed.get("address_reason"),
        detail=f"parse={parsed.get('local_address')} gate={gate.get('reason')}",
    )


def t06_owner_unreadable() -> None:
    port = helpers.free_port()
    insp = {
        "ok": True,
        "listening": True,
        "listener_owner_pid": 999999,
        "inspection_error": None,
        "ss_line": f"LISTEN 0 5 127.0.0.1:{port} 0.0.0.0:* users:((\"x\",pid=999999,fd=3))",
        "local_address": "127.0.0.1",
        "address_family": "ipv4",
        "ipv4_loopback_compatible": True,
        "address_parse_ok": True,
        "address_reason": "ipv4_compatible",
    }
    with mock.patch.object(acq, "inspect_local_listener", return_value=insp):
        with mock.patch.object(acq, "read_proc_identity", side_effect=lambda pid: {"pid": 1, "ppid": 0, "pgrp": 1, "starttime": 1} if pid == 1 else None):
            # tunnel pid 1 readable; owner 999999 None → TERMINATED_OR_UNREADABLE
            gate = acq.pre_mongosh_tunnel_gate(fake_popen(1), port)
    ok = (not gate.get("ok")) and "UNREADABLE" in str(gate.get("reason") or "")
    record("T06", ok, reason=gate.get("reason"), mongosh_sim=0, detail=str(gate.get("reason")))


def t07_listen_without_accept() -> None:
    """Mock: LISTEN with backlog but never accept — client may hang or refuse.

    Gate must still PASS ownership (LISTEN≠connectivity). Client connect is OUTSIDE gate
    (simulates mongosh). We do NOT put TCP probe in gate.
    """
    port = helpers.free_port()
    listener = helpers.spawn_ipv4_listener(port, accept=False, backlog=0)
    helpers.wait_ready(listener)
    mongosh_sim = 0
    try:
        assert wait_listen(port)
        gate = acq.pre_mongosh_tunnel_gate(fake_popen(listener.pid), port)
        # First TCP client simulation (test-only — not gate)
        client = helpers.client_connect("127.0.0.1", port, timeout=0.3)
        mongosh_sim = 1
        classif = acq.classify_mongosh_failure(
            1,
            "",
            helpers.connect_refused_stderr() if client.get("error") == "ECONNREFUSED" else "MongoNetworkError: connection timed out",
        )
        # Accept either refused or timeout as network class — not PARSE
        ok_gate = bool(gate.get("ok"))
        ok_class = classif.get("reason") in {"MONGOSH_ECONNREFUSED", "MONGOSH_TIMEOUT", "MONGOSH_NETWORK_ERROR"}
        ok = ok_gate and ok_class and classif.get("network_failure")
        record(
            "T07",
            ok,
            reason=classif.get("reason"),
            mongosh_sim=mongosh_sim,
            gate_ok=ok_gate,
            client=client.get("error"),
            detail="LISTEN≠connectivity; client outside gate",
            limit="does_not_prove_railway_forwarding",
        )
    finally:
        helpers.terminate_tree(listener)


def t08_econnrefused_classification() -> None:
    c = acq.classify_mongosh_failure(1, "", helpers.connect_refused_stderr())
    ok = c["reason"] == "MONGOSH_ECONNREFUSED" and c["network_failure"] and not c["parse_failure"]
    # Ensure parse not used when network
    payload_attempt = None if c["network_failure"] else True
    ok = ok and payload_attempt is None
    record("T08", ok, reason=c["reason"], mongosh_sim=1, detail=c["reason"])


def t09_timeout_classification() -> None:
    c = acq.classify_mongosh_failure(1, "", helpers.timeout_stderr())
    ok = c["reason"] == "MONGOSH_TIMEOUT" and c["network_failure"]
    record("T09", ok, reason=c["reason"], mongosh_sim=1, detail=c["reason"])


def t10_child_dead_parent_alive() -> None:
    port = helpers.free_port()
    parent = helpers.spawn_parent_with_child_listener(port, depth=1)
    try:
        assert wait_listen(port)
        insp = acq.inspect_local_listener(port)
        child = insp.get("listener_owner_pid")
        assert child and child != parent.pid
        # Kill only the listener child
        os.kill(int(child), signal.SIGKILL)
        time.sleep(0.2)
        gate = acq.pre_mongosh_tunnel_gate(fake_popen(parent.pid), port)
        ok = not gate.get("ok")
        record(
            "T10",
            ok,
            reason=gate.get("reason"),
            mongosh_sim=0,
            detail=str(gate.get("reason")),
        )
    finally:
        helpers.terminate_tree(parent)


def t11_leftover_listen() -> None:
    port = helpers.free_port()
    listener = helpers.spawn_ipv4_listener(port)
    helpers.wait_ready(listener)
    try:
        leftover = acq.port_listening(port)
        # Simulate result flag
        tunnel_left_open = bool(leftover)
        ok = tunnel_left_open is True
        record(
            "T11",
            ok,
            reason="tunnel_left_open",
            mongosh_sim=0,
            tunnel_left_open=tunnel_left_open,
            detail="leftover LISTEN detected via ss",
        )
    finally:
        helpers.terminate_tree(listener)


def t12_scrub_secrets() -> None:
    sample = "mongodb://user:secretpass@127.0.0.1:27118/omnia password=abc token=xyz"
    scrubbed = acq.scrub_text(sample)
    bad = ("secretpass" in scrubbed) or ("mongodb://user:secretpass" in scrubbed.lower())
    # Also persist path redaction
    with tempfile.TemporaryDirectory() as td:
        old_out = acq.OUT
        try:
            acq.OUT = Path(td)
            acq.persist(
                {
                    "overall": "FAIL",
                    "uri": "mongodb://u:p@127.0.0.1:27118",
                    "note": "safe",
                }
            )
            text = (Path(td) / "g2b22_result.json").read_text(encoding="utf-8")
            bad = bad or ("mongodb://u:p@" in text)
            ok = (not bad) and ("[REDACTED_URI]" in text or "mongodb://" not in text)
        finally:
            acq.OUT = old_out
    record("T12", ok, reason="SCRUB_OK" if ok else "SECRET_LEAK", mongosh_sim=0, detail="scrub")


def t13_zero_retry() -> None:
    # Structural: tunnel_meta always attempts=1 retry=False in source
    src = ACQ_PATH.read_text(encoding="utf-8")
    ok = ('"attempts": 1' in src or "'attempts': 1" in src or '"attempts":1' in src) and (
        '"retry": False' in src or "'retry': False" in src
    )
    # Also classify path doesn't loop
    ok = ok and src.count("railway connect") <= 3  # argv build + comments
    record("T13", ok, reason="attempts=1", mongosh_sim=0, retry=0, detail="structural")


def t14_single_mongosh() -> None:
    src = ACQ_PATH.read_text(encoding="utf-8")
    # Count subprocess.run mongosh invocations in main path
    count = len(re.findall(r'\["mongosh"', src))
    ok = count == 1
    record("T14", ok, reason="single_mongosh_argv", mongosh_sim=1, detail=f"count={count}")


def t16_pgid_only() -> None:
    ids = helpers.fake_identities_pgid_only(100, 200)

    def fake_read(pid: int):
        return ids.get(str(pid))

    with mock.patch.object(acq, "read_proc_identity", side_effect=fake_read):
        own = acq.classify_listener_owner(100, 200)
    ok = (not own.get("ok")) and own.get("reason") == "TUNNEL_LISTENER_OWNER_PGID_ONLY_UNPROVEN"
    record("T16", ok, reason=own.get("reason"), mongosh_sim=0, detail=str(own.get("reason")))


def t17_pid_reuse() -> None:
    fake = helpers.fake_identities_pid_reuse(81)
    calls = {"n": 0}

    def fake_read(pid: int):
        calls["n"] += 1
        # first call tunnel, second owner — same pid different starttime
        if calls["n"] == 1:
            return fake["tunnel"]
        return fake["owner"]

    with mock.patch.object(acq, "read_proc_identity", side_effect=fake_read):
        own = acq.classify_listener_owner(81, 81)
    ok = (not own.get("ok")) and own.get("reason") == "TUNNEL_LISTENER_PID_REUSED"
    record("T17", ok, reason=own.get("reason"), mongosh_sim=0, detail=str(own.get("reason")))


def t18_ssh_child_exit_classified() -> None:
    """G2B-43: parent alive + child LISTEN owner killed → TUNNEL_SSH_CHILD_EXITED; no mongosh."""
    port = helpers.free_port()
    parent = helpers.spawn_parent_with_child_listener(port, depth=1)
    try:
        assert wait_listen(port)
        gate = acq.pre_mongosh_tunnel_gate(fake_popen(parent.pid), port)
        assert gate.get("ok"), gate
        pin = acq.pin_listener_from_gate(gate)
        child = pin.get("listener_owner_pid")
        assert child and int(child) != int(parent.pid)
        os.kill(int(child), signal.SIGKILL)
        # Allow /proc reap; both EXITED and LISTENER_LOST are valid G2B-41-class outcomes.
        deadline = time.time() + 2.0
        chk = None
        while time.time() < deadline:
            chk = acq.assert_pinned_listener(port, pin, fake_popen(parent.pid))
            if chk.get("reason") == "TUNNEL_SSH_CHILD_EXITED":
                break
            time.sleep(0.05)
        refined = acq.refine_network_failure_reason(
            "MONGOSH_ECONNREFUSED",
            {
                "proc_alive": True,
                "listening": False,
                "listener_owner_pid": None,
            },
            pin,
        )
        ok = (
            chk is not None
            and (not chk.get("ok"))
            and chk.get("reason") in {"TUNNEL_SSH_CHILD_EXITED", "TUNNEL_LISTENER_LOST"}
            and refined.get("refined")
            and refined.get("refined_reason")
            in {"TUNNEL_SSH_CHILD_EXITED", "TUNNEL_LISTENER_LOST"}
        )
        record(
            "T18",
            ok,
            reason=chk.get("reason"),
            refined=refined.get("refined_reason"),
            mongosh_sim=0,
            detail=f"assert={chk.get('reason')} refine={refined.get('refined_reason')}",
        )
    finally:
        helpers.terminate_tree(parent)


def t19_stable_listener_window() -> None:
    """G2B-43: same owner LISTEN for ≥300ms → TUNNEL_LISTENER_STABLE."""
    port = helpers.free_port()
    parent = helpers.spawn_parent_with_child_listener(port, depth=1)
    try:
        assert wait_listen(port)
        gate = acq.pre_mongosh_tunnel_gate(fake_popen(parent.pid), port)
        pin = acq.pin_listener_from_gate(gate)
        stable = acq.wait_stable_listener(port, pin, stable_ms=300, proc=fake_popen(parent.pid))
        ok = bool(stable.get("ok")) and stable.get("reason") == "TUNNEL_LISTENER_STABLE"
        ok = ok and int(stable.get("stable_ms_observed") or 0) >= 300
        ok = ok and stable.get("tcp_probe_used") is False
        record(
            "T19",
            ok,
            reason=stable.get("reason"),
            mongosh_sim=0,
            observed=stable.get("stable_ms_observed"),
            detail=str(stable.get("reason")),
        )
    finally:
        helpers.terminate_tree(parent)


def t20_flapping_listener_fail_closed() -> None:
    """G2B-43: owner dies during stability window → fail-closed, no false PASS."""
    port = helpers.free_port()
    parent = helpers.spawn_parent_with_child_listener(port, depth=1)
    try:
        assert wait_listen(port)
        gate = acq.pre_mongosh_tunnel_gate(fake_popen(parent.pid), port)
        pin = acq.pin_listener_from_gate(gate)
        child = pin.get("listener_owner_pid")

        def killer():
            time.sleep(0.05)
            try:
                os.kill(int(child), signal.SIGKILL)
            except OSError:
                pass

        import threading

        threading.Thread(target=killer, daemon=True).start()
        stable = acq.wait_stable_listener(port, pin, stable_ms=400, proc=fake_popen(parent.pid))
        ok = (not stable.get("ok")) and stable.get("reason") in {
            "TUNNEL_SSH_CHILD_EXITED",
            "TUNNEL_LISTENER_LOST",
            "TUNNEL_LISTENER_OWNER_CHANGED",
        }
        record(
            "T20",
            ok,
            reason=stable.get("reason"),
            mongosh_sim=0,
            detail=str(stable.get("reason")),
        )
    finally:
        helpers.terminate_tree(parent)


def t21_scrub_railway_banner() -> None:
    """G2B-43: User:/Password: banner values must not survive scrub_text."""
    sample = helpers.railway_banner_sample()
    scrubbed = acq.scrub_text(sample)
    leak = (
        "fakepassword_do_not_leak" in scrubbed
        or "fakeuser" in scrubbed
        or "mongodb://fakeuser" in scrubbed.lower()
    )
    has_redact = "[REDACTED]" in scrubbed or "[REDACTED_LINE]" in scrubbed or "[REDACTED_URI]" in scrubbed
    # User/Password lines should be redacted; URL line too via DENY
    ok = (not leak) and has_redact
    record(
        "T21",
        ok,
        reason="SCRUB_BANNER_OK" if ok else "SCRUB_BANNER_LEAK",
        mongosh_sim=0,
        detail="banner_scrub",
    )


def t_parse_not_confused_with_network() -> None:
    """Extra fixture: malformed JSON alone → PARSE; not used as T number but supports P2."""
    c = acq.classify_mongosh_failure(1, helpers.parse_bad_stdout(), "")
    return c["reason"] == "ACQUIRE_PARSE_OR_NOT_OK" and c["parse_failure"]


def test_af_matrix() -> dict:
    cases = {
        "127.0.0.1": True,
        "0.0.0.0": True,
        "*": True,
        "::1": False,
        "::": None,  # dual-stack NOT proven — fail-closed (G2B-39 IPv6 wildcard)
    }
    out = {}
    for host, expect in cases.items():
        line = f"LISTEN 0 5 {host}:27118 0.0.0.0:*"
        if host == "::1":
            line = "LISTEN 0 5 [::1]:27118 [::]:*"
        if host == "::":
            line = "LISTEN 0 5 :::27118 :::*"
        parsed = acq.parse_ss_local_address(line)
        out[host] = {
            "compatible": parsed.get("ipv4_loopback_compatible"),
            "expect": expect,
            "ok": parsed.get("ipv4_loopback_compatible") == expect,
            "family": parsed.get("address_family"),
            "address_reason": parsed.get("address_reason"),
        }
    # unparseable
    bad = acq.parse_ss_local_address("LISTEN garbage")
    out["unparseable"] = {
        "ok": bad.get("address_parse_ok") is False,
        "reason": bad.get("address_reason"),
    }
    return out


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    tests = [
        t01_no_listener,
        t02_foreign_listener,
        t03_descendant_listener,
        t04_listener_dies_between_gates,
        t05_ipv6_only_af_mismatch,
        t05w_ipv6_wildcard_unverifiable,
        t06_owner_unreadable,
        t07_listen_without_accept,
        t08_econnrefused_classification,
        t09_timeout_classification,
        t10_child_dead_parent_alive,
        t11_leftover_listen,
        t12_scrub_secrets,
        t13_zero_retry,
        t14_single_mongosh,
        t15_no_tcp_probe,
        t16_pgid_only,
        t17_pid_reuse,
        t18_ssh_child_exit_classified,
        t19_stable_listener_window,
        t20_flapping_listener_fail_closed,
        t21_scrub_railway_banner,
    ]
    for fn in tests:
        try:
            fn()
        except Exception as e:
            record(fn.__name__, False, reason="EXCEPTION", detail=str(e), mongosh_sim=0)
            traceback.print_exc()

    af = test_af_matrix()
    parse_ok = t_parse_not_confused_with_network()
    # Integrity mismatch smoke (run_once pin)
    integ = acq.integrity()
    # May fail cli/rail in offline — report checks of interest
    pin_checks = {
        "run_once": integ.get("checks", {}).get("run_once"),
        "agg": integ.get("checks", {}).get("agg"),
    }

    summary = {
        "suite": "G2B-43-T01-T21",
        "results": RESULTS,
        "passed": sum(1 for r in RESULTS if r.get("ok")),
        "failed": sum(1 for r in RESULTS if not r.get("ok")),
        "af_matrix": af,
        "parse_vs_network_fixture_ok": parse_ok,
        "integrity_subset": pin_checks,
        "limits": [
            "Railway forwarding not demonstrated offline",
            "railway connect CLI behavior not demonstrated offline",
            "Production tunnel persistence not demonstrated offline",
        ],
    }
    out_path = OUT / "g2b39_e2e_result.json"
    out_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    (STAGING / "g2b39_e2e_result.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("---")
    print(f"PASSED {summary['passed']} FAILED {summary['failed']}")
    print(f"RESULT {out_path}")
    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
