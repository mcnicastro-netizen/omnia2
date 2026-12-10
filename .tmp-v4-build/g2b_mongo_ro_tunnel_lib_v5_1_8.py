#!/usr/bin/env python3
"""G2B-20 tunnel controller V5.1.8 — local/mock only in this STEP.

Never invokes real `railway connect` unless explicitly armed by a future auth
gate (blocked here). Provides:
- SSH dependency preflight (local filesystem / PATH only)
- CLI stderr classification (string patterns from Railway CLI 5.77.1)
- Mock tunnel lifecycle: start / readiness / cleanup of owned PIDs only
- Sanitized logging (no URI/password persistence)

G2B-20 policy: network=no, railway_remote=no, mongosh=no, acquire=no.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

PROJECT_NAME = "omnia-api"
PROJECT_ID = "1b31e62e-7ba7-4082-b643-72d221ee7fbe"
ENV_NAME = "production"
MONGO_NAME = "MongoDB"
MONGO_ID = "687fe570-6b09-40e5-957e-7fac91f5c93e"
MKOX_NAME = "MongoDB-mkOx"

# Observed G2B-19: CLI self-exited ~11.8s with ready-timeout.
# Controller wait must exceed CLI self-timeout for classification, not mask it.
DEFAULT_READY_TIMEOUT_S = 20
DEFAULT_LOCAL_PORT = 27118

CLI_ERROR_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("CLI_TUNNEL_READY_TIMEOUT", re.compile(r"Timed out waiting for the SSH tunnel to become ready", re.I)),
    ("CLI_TUNNEL_EXITED_BEFORE_READY", re.compile(r"SSH tunnel exited before it was ready", re.I)),
    ("KEY_NOT_REGISTERED", re.compile(r"isn't registered with Railway|your SSH key isn't registered", re.I)),
    ("NO_KEYS_REGISTERED", re.compile(r"No SSH keys registered with Railway|No registered SSH keys", re.I)),
    ("SSH_AUTH_FAILED", re.compile(r"SSH authentication failed|Failed to authenticate via SSH", re.I)),
    ("SSH_BINARY_MISSING", re.compile(r"ssh[`' ]? binary was not found|openssh", re.I)),
    ("SSH_HOST_UNREACHABLE", re.compile(r"could not connect to ssh\.railway\.com", re.I)),
    ("SSH_DNS_FAIL", re.compile(r"could not resolve ssh\.railway\.com", re.I)),
    ("HOST_KEY_FAIL", re.compile(r"host key verification failed", re.I)),
    ("PORT_RESERVE_FAIL", re.compile(r"Failed to reserve a local port", re.I)),
    ("PERMISSION_DENIED_PUBLICKEY", re.compile(r"permission denied \(publickey\)", re.I)),
]

SECRET_DENY = [
    re.compile(r"mongodb(?:\+srv)?:\/\/", re.I),
    re.compile(r"(?i)(password|passwd|pwd|secret|token)\s*[:=]\s*\S+"),
    re.compile(r"[^\s:@/]+:[^\s:@/]+@[^\s]+"),
]


def scrub_text(text: str) -> str:
    out = []
    for line in (text or "").splitlines():
        if any(p.search(line) for p in SECRET_DENY):
            out.append("[REDACTED_LINE]")
            continue
        line = re.sub(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            "[REDACTED_EMAIL]",
            line,
        )
        out.append(line)
    return "\n".join(out) + ("\n" if text.endswith("\n") else "")


def classify_cli_output(text: str) -> str | None:
    for code, pat in CLI_ERROR_PATTERNS:
        if pat.search(text or ""):
            return code
    return None


def tcp_connect_ok(host: str, port: int, timeout: float = 0.5) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def port_in_use(port: int) -> bool:
    return tcp_connect_ok("127.0.0.1", port, 0.2)


def ssh_preflight(home: Path | None = None) -> dict:
    home = home or Path.home()
    ssh_bin = shutil_which("ssh")
    pub = home / ".ssh" / "id_ed25519.pub"
    priv = home / ".ssh" / "id_ed25519"
    result = {
        "ssh_bin_present": bool(ssh_bin),
        "ssh_bin": ssh_bin,
        "pub_present": pub.is_file(),
        "priv_present": priv.is_file(),
        "pub_symlink": pub.is_symlink() if pub.exists() else False,
        "priv_symlink": priv.is_symlink() if priv.exists() else False,
        "priv_mode_ok": None,
        "pub_comment": None,
        "ssh_auth_sock_set": bool(os.environ.get("SSH_AUTH_SOCK")),
        "ssh_config_present": (home / ".ssh" / "config").is_file(),
        "ok": False,
        "stop": None,
    }
    if not result["ssh_bin_present"]:
        result["stop"] = "SSH_BIN_MISSING"
        return result
    if not result["pub_present"] or not result["priv_present"]:
        result["stop"] = "SSH_KEY_MISSING"
        return result
    if result["pub_symlink"] or result["priv_symlink"]:
        result["stop"] = "SSH_KEY_SYMLINK"
        return result
    mode = priv.stat().st_mode & 0o777
    result["priv_mode_ok"] = mode in (0o600, 0o400)
    if not result["priv_mode_ok"]:
        result["stop"] = "SSH_KEY_PERMS"
        return result
    try:
        # comment only (last field)
        txt = pub.read_text(encoding="utf-8", errors="replace").strip().split()
        if len(txt) >= 3:
            result["pub_comment"] = txt[-1]
    except OSError:
        result["stop"] = "SSH_KEY_UNREADABLE"
        return result
    result["ok"] = True
    return result


def shutil_which(cmd: str) -> str | None:
    from shutil import which

    return which(cmd)


def assert_target(service: str, project: str, env: str) -> str | None:
    if service == MKOX_NAME or "mkox" in service.lower():
        return "TARGET_MKOX_FORBIDDEN"
    if service != MONGO_NAME:
        return "TARGET_SERVICE_INVALID"
    if project not in (PROJECT_NAME, PROJECT_ID):
        return "TARGET_PROJECT_INVALID"
    if env != ENV_NAME:
        return "TARGET_ENV_INVALID"
    return None


def planned_tunnel_argv(
    railway_bin: str,
    *,
    project_id: str = PROJECT_ID,
    env: str = ENV_NAME,
    service: str = MONGO_NAME,
    port: int = DEFAULT_LOCAL_PORT,
) -> list[str]:
    return [
        railway_bin,
        "connect",
        service,
        "--project",
        project_id,
        "--environment",
        env,
        "--tunnel-only",
        "-P",
        str(port),
    ]


class OwnedProcess:
    """Track PIDs started by this controller; refuse foreign cleanup."""

    def __init__(self) -> None:
        self.owned: set[int] = set()
        self.proc: subprocess.Popen | None = None

    def register(self, proc: subprocess.Popen) -> None:
        self.proc = proc
        if proc.pid:
            self.owned.add(proc.pid)

    def cleanup_owned(self, pid: int | None = None) -> dict:
        target = pid if pid is not None else (self.proc.pid if self.proc else None)
        if target is None:
            return {"cleaned": False, "reason": "no_pid"}
        if target not in self.owned:
            return {"cleaned": False, "reason": "FOREIGN_PID_REFUSED", "pid": target}
        try:
            os.kill(target, signal.SIGTERM)
        except ProcessLookupError:
            self.owned.discard(target)
            return {"cleaned": True, "reason": "already_dead", "pid": target}
        except PermissionError:
            return {"cleaned": False, "reason": "PERMISSION", "pid": target}
        deadline = time.time() + 3
        while time.time() < deadline:
            try:
                os.kill(target, 0)
                time.sleep(0.05)
            except ProcessLookupError:
                self.owned.discard(target)
                return {"cleaned": True, "reason": "terminated", "pid": target}
        try:
            os.kill(target, signal.SIGKILL)
        except ProcessLookupError:
            pass
        self.owned.discard(target)
        return {"cleaned": True, "reason": "killed", "pid": target}


def _mock_listener_script(port: int, hold_s: float) -> str:
    # Pure Python listener; no railway/mongosh.
    return (
        "import socket,time\n"
        f"s=socket.socket(); s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)\n"
        f"s.bind(('127.0.0.1',{port})); s.listen(1)\n"
        f"end=time.time()+{hold_s}\n"
        "while time.time()<end:\n"
        "    s.settimeout(0.2)\n"
        "    try:\n"
        "        c,a=s.accept(); c.close()\n"
        "    except socket.timeout:\n"
        "        pass\n"
        "s.close()\n"
    )


def run_mock_tunnel(
    simulate: str,
    out_dir: Path,
    *,
    port: int = DEFAULT_LOCAL_PORT,
    ready_timeout_s: float = DEFAULT_READY_TIMEOUT_S,
    service: str = MONGO_NAME,
    project: str = PROJECT_NAME,
    env: str = ENV_NAME,
) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(out_dir, 0o700)
    owner = OwnedProcess()
    result: dict = {
        "backend": "mock",
        "simulate": simulate,
        "service": service,
        "project": project,
        "environment": env,
        "port": port,
        "ready_timeout_s": ready_timeout_s,
        "tunnel_started": False,
        "listener_ready": False,
        "tcp_ok": False,
        "classification": None,
        "owned_cleanup": None,
        "railway_invoked": False,
        "mongosh_invoked": False,
        "network": False,
        "acquired": False,
        "stdout_scrubbed": "",
        "stderr_scrubbed": "",
        "stop": None,
        "ok": False,
    }

    tgt = assert_target(service, project, env)
    if tgt:
        result["stop"] = tgt
        _write(out_dir, result)
        return result

    if simulate == "dep_missing":
        result["stop"] = "SSH_BIN_MISSING"
        result["classification"] = "SSH_BINARY_MISSING"
        _write(out_dir, result)
        return result

    if simulate == "wrong_target":
        # explicit path already covered; keep dedicated simulate
        result["stop"] = "TARGET_SERVICE_INVALID"
        _write(out_dir, result)
        return result

    if simulate == "port_busy" or (simulate == "ok" and port_in_use(port)):
        # for port_busy: ensure we report busy even if free by synthetic flag
        if simulate == "port_busy" or port_in_use(port):
            result["stop"] = "LOCAL_PORT_BUSY"
            _write(out_dir, result)
            return result

    if simulate == "secrets":
        raw = "mongodb://user:pass@127.0.0.1:27118/omnia\npassword=supersecret\n"
        result["stdout_scrubbed"] = scrub_text(raw)
        result["stderr_scrubbed"] = ""
        if "mongodb://" in result["stdout_scrubbed"].lower() or "supersecret" in result["stdout_scrubbed"]:
            result["stop"] = "SECRET_LEAK"
        else:
            result["stop"] = "SECRET_IN_OUTPUT_SCRUBBED"
            result["ok"] = False  # secrets in tunnel banner are fail-closed for persist path
        # still not a successful tunnel for acquire
        _write(out_dir, result)
        return result

    if simulate == "unexpected_output":
        result["stderr_scrubbed"] = scrub_text("weird non-cli banner\n")
        result["stop"] = "UNEXPECTED_OUTPUT"
        _write(out_dir, result)
        return result

    if simulate == "ssh_error":
        err = "SSH authentication failed. Ensure one of your keys is registered with Railway using `railway ssh keys add`.\n"
        result["stderr_scrubbed"] = scrub_text(err)
        result["classification"] = classify_cli_output(err)
        result["stop"] = result["classification"] or "SSH_ERROR"
        _write(out_dir, result)
        return result

    if simulate == "foreign_pid":
        # Refuse cleanup of a PID we do not own (use PID 1 as foreign exemplar if present)
        foreign = 1
        result["owned_cleanup"] = owner.cleanup_owned(foreign)
        result["stop"] = "FOREIGN_PID_REFUSED"
        result["ok"] = result["owned_cleanup"].get("reason") == "FOREIGN_PID_REFUSED"
        _write(out_dir, result)
        return result

    # Process-based simulates
    proc: subprocess.Popen | None = None
    stderr_extra = ""
    if simulate == "timeout":
        # child lives but never binds — mirrors "CLI waiting, no listener"
        proc = subprocess.Popen(
            [sys.executable, "-c", "import time; time.sleep(60)"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
        )
        owner.register(proc)
        result["tunnel_started"] = True
        stderr_extra = "Timed out waiting for the SSH tunnel to become ready on 127.0.0.1\n"
    elif simulate == "no_listener":
        proc = subprocess.Popen(
            [sys.executable, "-c", "import time; time.sleep(60)"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
        )
        owner.register(proc)
        result["tunnel_started"] = True
    elif simulate == "child_exit":
        proc = subprocess.Popen(
            [sys.executable, "-c", "import sys; sys.exit(1)"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            stdin=subprocess.DEVNULL,
            text=True,
        )
        owner.register(proc)
        result["tunnel_started"] = True
        try:
            _, err = proc.communicate(timeout=2)
        except Exception:
            err = ""
        result["stderr_scrubbed"] = scrub_text(err or "child exited\n")
        result["stop"] = "CHILD_EXIT_PREMATURE"
        result["owned_cleanup"] = owner.cleanup_owned()
        _write(out_dir, result)
        return result
    elif simulate in ("ok", "interrupt"):
        hold = 30.0 if simulate == "ok" else 30.0
        proc = subprocess.Popen(
            [sys.executable, "-c", _mock_listener_script(port, hold)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
        )
        owner.register(proc)
        result["tunnel_started"] = True
    else:
        result["stop"] = "SIMULATE_INVALID"
        _write(out_dir, result)
        return result

    # Readiness poll
    deadline = time.time() + ready_timeout_s
    ready = False
    tcp_ok = False
    while time.time() < deadline:
        if proc and proc.poll() is not None:
            result["stop"] = "CHILD_EXIT_PREMATURE"
            break
        if tcp_connect_ok("127.0.0.1", port, 0.3):
            ready = True
            tcp_ok = True
            break
        time.sleep(0.05)

    result["listener_ready"] = ready
    result["tcp_ok"] = tcp_ok
    if stderr_extra:
        result["stderr_scrubbed"] = scrub_text(stderr_extra)
        result["classification"] = classify_cli_output(stderr_extra)

    if simulate == "interrupt":
        result["owned_cleanup"] = owner.cleanup_owned()
        result["ok"] = bool(result["owned_cleanup"].get("cleaned")) and ready
        if not ready:
            result["stop"] = "LISTENER_ABSENT"
        else:
            result["stop"] = None
            result["ok"] = True
        # ensure down
        time.sleep(0.1)
        _write(out_dir, result)
        return result

    if simulate == "timeout":
        result["classification"] = result["classification"] or "CLI_TUNNEL_READY_TIMEOUT"
        result["stop"] = "CLI_TUNNEL_READY_TIMEOUT"
        result["owned_cleanup"] = owner.cleanup_owned()
        _write(out_dir, result)
        return result

    if simulate == "no_listener":
        result["stop"] = "LISTENER_ABSENT"
        result["owned_cleanup"] = owner.cleanup_owned()
        _write(out_dir, result)
        return result

    # ok path
    if ready and tcp_ok:
        result["ok"] = True
        result["stop"] = None
    else:
        result["stop"] = "LISTENER_ABSENT"
    result["owned_cleanup"] = owner.cleanup_owned()
    # confirm port released
    time.sleep(0.15)
    result["port_released"] = not port_in_use(port)
    _write(out_dir, result)
    return result


def _write(out_dir: Path, result: dict) -> None:
    path = out_dir / "tunnel_result.json"
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    os.chmod(path, 0o600)
    meta = out_dir / "tunnel_meta.txt"
    lines = [
        f"backend={result.get('backend')}",
        f"ok={'yes' if result.get('ok') else 'no'}",
        f"tunnel_started={'yes' if result.get('tunnel_started') else 'no'}",
        f"listener_ready={'yes' if result.get('listener_ready') else 'no'}",
        f"tcp_ok={'yes' if result.get('tcp_ok') else 'no'}",
        f"railway_invoked={'yes' if result.get('railway_invoked') else 'no'}",
        f"mongosh_invoked={'yes' if result.get('mongosh_invoked') else 'no'}",
        f"network={'yes' if result.get('network') else 'no'}",
        f"acquired={'yes' if result.get('acquired') else 'no'}",
        f"stop={result.get('stop') or 'none'}",
        f"classification={result.get('classification') or 'none'}",
    ]
    meta.write_text("\n".join(lines) + "\n", encoding="utf-8")


def cmd_preflight(_: argparse.Namespace) -> int:
    r = ssh_preflight()
    print(json.dumps(r, indent=2))
    return 0 if r.get("ok") else 1


def cmd_classify(ns: argparse.Namespace) -> int:
    text = ns.text or sys.stdin.read()
    code = classify_cli_output(text)
    print(json.dumps({"classification": code, "scrubbed": scrub_text(text)}, indent=2))
    return 0


def cmd_plan(ns: argparse.Namespace) -> int:
    argv = planned_tunnel_argv(ns.railway_bin, port=ns.port)
    print(
        json.dumps(
            {
                "argv": argv,
                "executed": False,
                "tunnel_only": True,
                "service_locked": MONGO_NAME,
                "db_client": None,
            },
            indent=2,
        )
    )
    return 0


def cmd_mock(ns: argparse.Namespace) -> int:
    out = Path(ns.out)
    r = run_mock_tunnel(
        ns.simulate,
        out,
        port=ns.port,
        ready_timeout_s=ns.timeout,
        service=ns.service,
        project=ns.project,
        env=ns.env,
    )
    print(json.dumps({"ok": r.get("ok"), "stop": r.get("stop"), "classification": r.get("classification")}, indent=2))
    if ns.simulate in ("foreign_pid",) and r.get("ok"):
        return 0
    if ns.simulate in ("ok", "interrupt") and r.get("ok"):
        return 0
    # expected-failure simulates return 0 to the suite when stop matches expectation;
    # runner treats non-ok as failure. For CLI ergonomics return 1 on !ok except suite uses JSON.
    return 0 if r.get("ok") else 2


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="G2B-20 tunnel lib V5.1.8")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("preflight")
    sp.set_defaults(func=cmd_preflight)

    sc = sub.add_parser("classify")
    sc.add_argument("--text", default="")
    sc.set_defaults(func=cmd_classify)

    spl = sub.add_parser("plan")
    spl.add_argument("--railway-bin", default="railway")
    spl.add_argument("--port", type=int, default=DEFAULT_LOCAL_PORT)
    spl.set_defaults(func=cmd_plan)

    sm = sub.add_parser("mock")
    sm.add_argument("--out", required=True)
    sm.add_argument(
        "--simulate",
        required=True,
        choices=[
            "ok",
            "timeout",
            "no_listener",
            "port_busy",
            "child_exit",
            "ssh_error",
            "dep_missing",
            "wrong_target",
            "unexpected_output",
            "interrupt",
            "foreign_pid",
            "secrets",
        ],
    )
    sm.add_argument("--port", type=int, default=DEFAULT_LOCAL_PORT)
    sm.add_argument("--timeout", type=float, default=DEFAULT_READY_TIMEOUT_S)
    sm.add_argument("--service", default=MONGO_NAME)
    sm.add_argument("--project", default=PROJECT_NAME)
    sm.add_argument("--env", default=ENV_NAME)
    sm.set_defaults(func=cmd_mock)

    ns = p.parse_args(argv)
    return int(ns.func(ns))


if __name__ == "__main__":
    raise SystemExit(main())
