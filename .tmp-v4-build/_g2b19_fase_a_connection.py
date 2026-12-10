#!/usr/bin/env python3
"""G2B-19 FASE A — Railway/MongoDB Production technical connection verify.

Allowed: identity re-check + railway connect --tunnel-only + local TCP listen/connect.
Forbidden: mongosh, MongoDB queries/commands, load(agg), dump, vars values,
link/up/deploy, secret persistence, FASE B acquisition.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import socket
import subprocess
import time
from pathlib import Path

OUT = Path("/tmp/g2b19-fase-a")
OUT.mkdir(parents=True, exist_ok=True)
os.chmod(OUT, 0o700)

STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")

RAIL = Path(
    "/home/omnia/.local/share/fnm/node-versions/v26.14.0/installation/"
    "lib/node_modules/@railway/cli/bin/railway"
)
EXPECT_RAIL_SHA = "78023dc6b11713bd356b09bef2f941a1b43603d55c24da72c73c756af847bf2b"
EXPECT_RUN_SHA = "3fa6390097cde986983d36b52722200ee40f87fec53fc52d1afb2b4e8ac78805"
RUNNER = Path("/tmp/g2b_mongo_ro_run_v5_1_7.sh")
SCRUB = Path("/tmp/g2b_mongo_ro_scrub_v5_1_4.py")
EXPECT_SCRUB_SHA = "ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced"

HISTORIC = {
    "/tmp/g2b_mongo_ro_run_v5_1_4.sh": "a512078682267ee463272425398280fe7dc6a00f6c549b2e1b576e019cfdc8fd",
    "/tmp/g2b_mongo_ro_run_v5_1_5.sh": "577f776d13e30aa3e4c42b7559721cbb48c45e7e4ed4d2dc143cfa126ad1d312",
    "/tmp/g2b_mongo_ro_run_v5_1_6.sh": "cc5c4929009221de7ada0a34ee41326548f6f6fceab8d947b877700b835ceb0e",
    "/tmp/g2b_mongo_ro_run_v5_1_7.sh": EXPECT_RUN_SHA,
}

PROJECT_ID = "1b31e62e-7ba7-4082-b643-72d221ee7fbe"
PROJECT_NAME = "omnia-api"
ENV_NAME = "production"
ENV_ID = "4d1606dc-6676-4b09-b088-7fececcd475b"
MONGO_NAME = "MongoDB"
MONGO_ID = "687fe570-6b09-40e5-957e-7fac91f5c93e"
MKOX_NAME = "MongoDB-mkOx"
LOCAL_TUNNEL_PORT = 27118
TUNNEL_WAIT_S = 45

DENY = [
    re.compile(r"(?i)(token|password|secret|authorization|api[_-]?key)\s*[:=]\s*\S+"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9\-._~+/]+=*"),
    re.compile(r"mongodb(?:\+srv)?:\/\/\S+", re.I),
    re.compile(r"(?i)RAILWAY_TOKEN\s*[:=]\s*\S+"),
    re.compile(r"eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),
    re.compile(r"(?i)\b(MONGO_URL|DATABASE_URL|MONGO_URI)\b"),
    re.compile(r"[^\s:@/]+:[^\s:@/]+@[^\s]+"),
]


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def scrub(text: str) -> str:
    lines = []
    for line in text.splitlines():
        if any(p.search(line) for p in DENY):
            lines.append("[REDACTED_LINE]")
            continue
        line = re.sub(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            "[REDACTED_EMAIL]",
            line,
        )
        lines.append(line)
    return "\n".join(lines) + ("\n" if text.endswith("\n") or text else "")


def secret_stats(raw: str) -> dict:
    redacted = 0
    uri_hits = 0
    for line in (raw or "").splitlines():
        if re.search(r"mongodb(?:\+srv)?:\/\/", line, re.I):
            uri_hits += 1
        if any(p.search(line) for p in DENY):
            redacted += 1
    return {
        "raw_len": len(raw or ""),
        "line_count": len((raw or "").splitlines()),
        "redacted_line_count": redacted,
        "mongodb_uri_pattern_hits": uri_hits,
        "raw_discarded": True,
    }


def run_cmd(name: str, argv: list[str], timeout: int = 90) -> dict:
    t0 = time.time()
    try:
        p = subprocess.run(argv, text=True, capture_output=True, timeout=timeout, check=False)
        out, err, rc = p.stdout or "", p.stderr or "", p.returncode
    except subprocess.TimeoutExpired:
        out, err, rc = "", "TIMEOUT", 124
    return {
        "name": name,
        "argv": argv,
        "rc": rc,
        "elapsed_s": round(time.time() - t0, 3),
        "stdout_scrubbed": scrub(out)[:8000],
        "stderr_scrubbed": scrub(err)[:4000],
        "stdout_stats": secret_stats(out),
        "stderr_stats": secret_stats(err),
        "_raw_stdout_for_parse_only": out,
    }


def strip_raw(commands: list[dict]) -> list[dict]:
    out = []
    for c in commands:
        d = {k: v for k, v in c.items() if not k.startswith("_")}
        out.append(d)
    return out


def port_listening(port: int) -> bool:
    # Prefer ss; fall back to bind-probe of connect success later.
    try:
        p = subprocess.run(
            ["ss", "-ltn"],
            text=True,
            capture_output=True,
            timeout=5,
            check=False,
        )
        text = (p.stdout or "") + "\n" + (p.stderr or "")
        return re.search(rf":{port}\\b", text) is not None or f":{port}" in text
    except Exception:
        return False


def tcp_connect_ok(port: int, timeout: float = 3.0) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=timeout):
            return True
    except OSError:
        return False


def parse_json(raw: str):
    raw = (raw or "").strip()
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def kill_proc(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    try:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


def main() -> int:
    commands: list[dict] = []
    verdicts: dict[str, str] = {}
    notes: list[str] = []

    # --- Integrity ---
    run_sha = sha256(RUNNER) if RUNNER.is_file() else None
    rail_sha = sha256(RAIL) if RAIL.is_file() else None
    scrub_sha = sha256(SCRUB) if SCRUB.is_file() else None
    historic = {}
    historic_ok = True
    for path, expect in HISTORIC.items():
        p = Path(path)
        if not p.is_file():
            historic[path] = {"present": False, "ok": False}
            historic_ok = False
            continue
        got = sha256(p)
        ok = got == expect and not p.is_symlink()
        historic[path] = {"present": True, "sha": got, "ok": ok}
        if not ok:
            historic_ok = False

    integrity = {
        "runner_path": str(RUNNER),
        "runner_sha": run_sha,
        "runner_ok": run_sha == EXPECT_RUN_SHA and RUNNER.is_file() and not RUNNER.is_symlink(),
        "railway_path": str(RAIL),
        "railway_sha": rail_sha,
        "railway_ok": rail_sha == EXPECT_RAIL_SHA and RAIL.is_file() and not RAIL.is_symlink(),
        "scrub_path": str(SCRUB),
        "scrub_sha": scrub_sha,
        "scrub_ok": scrub_sha == EXPECT_SCRUB_SHA and SCRUB.is_file() and not SCRUB.is_symlink(),
        "historic": historic,
        "historic_ok": historic_ok,
        "railway_version_expected": "5.77.1",
        "mongosh_present": Path("/usr/bin/mongosh").is_file(),
        "mongosh_invoked": False,
    }
    if not (integrity["runner_ok"] and integrity["railway_ok"] and integrity["historic_ok"]):
        verdicts["integrity"] = "FAIL"
        result = {
            "overall": "FAIL",
            "fase_a": "FAIL",
            "fase_b": "NOT_AUTHORIZED_NOT_RUN",
            "verdicts": verdicts,
            "integrity": integrity,
        }
        (OUT / "g2b19_fase_a_result.json").write_text(json.dumps(result, indent=2) + "\n")
        print("STOP:INTEGRITY_MISMATCH")
        return 10
    verdicts["integrity"] = "PASS"
    verdicts["helpers_scrub"] = "PASS" if integrity["scrub_ok"] else "FAIL"

    # --- Auth / identity (metadata) ---
    auth_env = {
        "RAILWAY_TOKEN_env_set": bool(os.environ.get("RAILWAY_TOKEN")),
        "railway_config_dir_exists": Path.home().joinpath(".railway").exists(),
        "secrets_printed": False,
    }

    c = run_cmd("railway_version", [str(RAIL), "--version"])
    commands.append(c)
    if c["rc"] != 0 or "5.77.1" not in (c.get("stdout_scrubbed") or ""):
        verdicts["cli_version"] = "FAIL"
        print("STOP:CLI_VERSION")
        return 11
    verdicts["cli_version"] = "PASS"

    c = run_cmd("railway_whoami", [str(RAIL), "whoami"])
    commands.append(c)
    if c["rc"] != 0:
        verdicts["authentication"] = "FAIL"
        print("STOP:AUTH_ABSENT")
        return 12
    verdicts["authentication"] = "PASS"

    c = run_cmd("railway_list_json", [str(RAIL), "list", "--json"])
    commands.append(c)
    listed = parse_json(c.get("_raw_stdout_for_parse_only") or "")
    if c["rc"] != 0 or not isinstance(listed, list):
        verdicts["project"] = "FAIL"
        print("STOP:LIST_FAIL")
        return 13

    target_proj = None
    for item in listed:
        if item.get("id") == PROJECT_ID and item.get("name") == PROJECT_NAME:
            target_proj = item
            break
    if not target_proj:
        verdicts["project"] = "FAIL"
        print("STOP:PROJECT_MISMATCH")
        return 14
    verdicts["project"] = "PASS"

    # Environment ID from list edges if present
    env_id_seen = None
    for edge in ((target_proj.get("environments") or {}).get("edges") or []):
        node = (edge or {}).get("node") or {}
        if node.get("name") == ENV_NAME:
            env_id_seen = node.get("id")
            break

    c = run_cmd(
        "railway_status_project_env_json",
        [
            str(RAIL),
            "status",
            "--project",
            PROJECT_ID,
            "--environment",
            ENV_NAME,
            "--json",
        ],
    )
    commands.append(c)
    if c["rc"] != 0:
        verdicts["environment"] = "FAIL"
        print("STOP:ENV_STATUS_FAIL")
        return 15
    verdicts["environment"] = "PASS"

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
    services = parse_json(c.get("_raw_stdout_for_parse_only") or "")
    if c["rc"] != 0 or not isinstance(services, list):
        verdicts["service"] = "FAIL"
        print("STOP:SERVICE_LIST_FAIL")
        return 16

    mongo = [s for s in services if s.get("name") == MONGO_NAME]
    mkox = [s for s in services if s.get("name") == MKOX_NAME]
    if len(mongo) != 1 or mongo[0].get("id") != MONGO_ID:
        verdicts["service"] = "FAIL"
        print("STOP:SERVICE_MISMATCH")
        return 17
    if any(s.get("id") == MONGO_ID and s.get("name") == MKOX_NAME for s in services):
        verdicts["service"] = "FAIL"
        print("STOP:SERVICE_AMBIGUOUS")
        return 18
    verdicts["service"] = "PASS"
    verdicts["target"] = "PASS"

    identity = {
        "project_name": PROJECT_NAME,
        "project_id": PROJECT_ID,
        "environment_name": ENV_NAME,
        "environment_id_seen": env_id_seen,
        "environment_id_sot": ENV_ID,
        "environment_id_match": (env_id_seen == ENV_ID) if env_id_seen else None,
        "mongo_service_name": MONGO_NAME,
        "mongo_service_id": MONGO_ID,
        "mkox_present": bool(mkox),
        "mkox_selected": False,
        "ambiguous": False,
        "mongo_replicas_running": (mongo[0].get("replicas") or {}).get("running"),
        "mongo_status": mongo[0].get("status"),
    }

    # --- Technical connection: tunnel-only, no mongosh ---
    # Ensure port free
    if port_listening(LOCAL_TUNNEL_PORT) or tcp_connect_ok(LOCAL_TUNNEL_PORT, 0.5):
        verdicts["connection"] = "FAIL"
        notes.append("local_port_busy")
        print("STOP:LOCAL_PORT_BUSY")
        result = _finalize(
            "FAIL",
            verdicts,
            integrity,
            auth_env,
            identity,
            commands,
            notes,
            connection=None,
        )
        return 19

    tunnel_argv = [
        str(RAIL),
        "connect",
        MONGO_NAME,  # explicit MongoDB, never mkOx
        "--project",
        PROJECT_ID,
        "--environment",
        ENV_NAME,
        "--tunnel-only",
        "-P",
        str(LOCAL_TUNNEL_PORT),
    ]
    t0 = time.time()
    proc = subprocess.Popen(
        tunnel_argv,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        stdin=subprocess.DEVNULL,
    )
    listen_ok = False
    tcp_ok = False
    early_exit = None
    poll_deadline = time.time() + TUNNEL_WAIT_S
    while time.time() < poll_deadline:
        if proc.poll() is not None:
            early_exit = proc.returncode
            break
        if port_listening(LOCAL_TUNNEL_PORT):
            listen_ok = True
            tcp_ok = tcp_connect_ok(LOCAL_TUNNEL_PORT, 2.0)
            break
        # Also try TCP even if ss parse missed
        if tcp_connect_ok(LOCAL_TUNNEL_PORT, 0.4):
            listen_ok = True
            tcp_ok = True
            break
        time.sleep(0.4)

    # Capture whatever tunnel printed so far without persisting raw
    # Stop process first to avoid hanging read forever.
    kill_proc(proc)
    try:
        out_rem, err_rem = proc.communicate(timeout=8)
    except Exception:
        out_rem, err_rem = "", ""
    # If pipes already partially drained, communicate returns remaining.
    stdout_raw = out_rem or ""
    stderr_raw = err_rem or ""

    elapsed = round(time.time() - t0, 3)
    tunnel_cmd = {
        "name": "railway_connect_tunnel_only",
        "argv": tunnel_argv,
        "rc": proc.returncode if proc.returncode is not None else early_exit,
        "elapsed_s": elapsed,
        "stdout_scrubbed": scrub(stdout_raw)[:4000],
        "stderr_scrubbed": scrub(stderr_raw)[:4000],
        "stdout_stats": secret_stats(stdout_raw),
        "stderr_stats": secret_stats(stderr_raw),
        "note": "raw stdout/stderr discarded after scrub; no URI persisted",
    }
    commands.append(tunnel_cmd)

    # Post-kill: port should close; do not leave tunnel open
    time.sleep(0.5)
    leftover = port_listening(LOCAL_TUNNEL_PORT) or tcp_connect_ok(LOCAL_TUNNEL_PORT, 0.3)

    connection = {
        "method": "railway_connect_tunnel_only",
        "service_requested": MONGO_NAME,
        "project_id": PROJECT_ID,
        "environment": ENV_NAME,
        "local_port": LOCAL_TUNNEL_PORT,
        "tunnel_process_started": True,
        "tunnel_early_exit_rc": early_exit,
        "local_port_listening": listen_ok,
        "tcp_connect_localhost": tcp_ok,
        "mongosh_invoked": False,
        "mongo_query_executed": False,
        "mongo_command_executed": False,
        "load_agg_executed": False,
        "tunnel_left_open": bool(leftover),
        "raw_output_persisted": False,
        "channel": "railway_ssh_tunnel_local_port",
    }

    # Evidence leak check on persisted scrubbed fields
    persisted_blob = json.dumps(strip_raw(commands))
    leak = bool(
        re.search(r"mongodb(?:\+srv)?:\/\/", persisted_blob, re.I)
        or re.search(r"(?i)password\s*[:=]\s*\S+", persisted_blob)
    )
    auth_env["secrets_printed"] = leak
    if leak:
        verdicts["secrets"] = "FAIL"
        verdicts["connection"] = "FAIL"
        print("STOP:SECRET_EXPOSURE")
        _finalize(
            "FAIL",
            verdicts,
            integrity,
            auth_env,
            identity,
            commands,
            notes + ["secret_pattern_in_persisted_evidence"],
            connection,
        )
        return 20
    verdicts["secrets"] = "PASS"

    if leftover:
        notes.append("tunnel_port_still_listening_after_kill")
        verdicts["connection"] = "FAIL"
        print("STOP:TUNNEL_NOT_CLOSED")
        _finalize("FAIL", verdicts, integrity, auth_env, identity, commands, notes, connection)
        return 21

    if early_exit is not None and not (listen_ok and tcp_ok):
        notes.append(f"tunnel_exited_early_rc={early_exit}")
        verdicts["connection"] = "FAIL"
        print("STOP:TUNNEL_FAILED")
        _finalize("FAIL", verdicts, integrity, auth_env, identity, commands, notes, connection)
        return 22

    if not (listen_ok and tcp_ok):
        notes.append("tunnel_port_not_ready_within_timeout")
        verdicts["connection"] = "FAIL"
        print("STOP:TUNNEL_TIMEOUT")
        _finalize("FAIL", verdicts, integrity, auth_env, identity, commands, notes, connection)
        return 23

    verdicts["connection"] = "PASS"
    verdicts["mongo_ops"] = "PASS_NONE"
    verdicts["remote_writes"] = "PASS_NONE"
    verdicts["fase_b"] = "NOT_AUTHORIZED_NOT_RUN"

    overall = "PASS"
    print("FASE_A_PASS")
    _finalize(overall, verdicts, integrity, auth_env, identity, commands, notes, connection)
    return 0


def _finalize(overall, verdicts, integrity, auth_env, identity, commands, notes, connection):
    result = {
        "overall_fase_a": overall,
        "fase_b": "NOT_AUTHORIZED_NOT_RUN",
        "acquisition_executed": False,
        "verdicts": verdicts,
        "integrity": integrity,
        "auth_probe": auth_env,
        "identity": identity,
        "connection": connection,
        "commands": strip_raw(commands),
        "mongo_ops": [],
        "mongosh": False,
        "railway_connect_client": False,
        "railway_connect_tunnel_only": True if connection else False,
        "writes": False,
        "link_or_deploy": False,
        "notes": notes,
        "checkpoint_required": (
            "OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-19B — UNA SOLA ACQUISIZIONE "
            "AGGREGATA MONGODB PRODUCTION READ-ONLY CON RUNNER V5.1.7 — "
            "TARGET OMNIA-API / PRODUCTION / MONGODB"
        ),
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    text = json.dumps(result, indent=2) + "\n"
    # Final secret scan of result itself
    if re.search(r"mongodb(?:\+srv)?:\/\/", text, re.I):
        # Hard scrub file content
        text = re.sub(r"mongodb(?:\+srv)?:\/\/\S+", "[REDACTED_URI]", text, flags=re.I)
        result["verdicts"]["secrets"] = "FAIL"
        result["overall_fase_a"] = "FAIL"
        text = json.dumps(result, indent=2) + "\n"
        print("STOP:SECRET_IN_RESULT")
    out_path = OUT / "g2b19_fase_a_result.json"
    out_path.write_text(text, encoding="utf-8")
    os.chmod(out_path, 0o600)
    staging = STAGING / "g2b19_fase_a_result.json"
    staging.write_text(text, encoding="utf-8")
    return result


if __name__ == "__main__":
    raise SystemExit(main())
