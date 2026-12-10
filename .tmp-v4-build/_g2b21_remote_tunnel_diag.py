#!/usr/bin/env python3
"""G2B-21B remediated remote-tunnel diagnostic script.

G2B-21B auth: local remediation + isolated tests only.
This file STILL contains a future remote path, but:
  - G2B21_OFFLINE=1 → never touches Railway/SSH/network (tests).
  - Key gate FAIL/AMBIGUOUS/LIST_FAIL → hard STOP before any tunnel.
  - No OpenSSH relay probe; no automatic host-key acceptance.
  - No keys add/remove, mongosh, query, acquire.

G2B-21 execution remains UNAUTHORIZED until Founder grants it.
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

# Paths — no mkdir at import time (G2B-21A H1).
STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
OUT_DEFAULT = Path("/tmp/g2b21-tunnel")

RAIL = Path(
    "/home/omnia/.local/share/fnm/node-versions/v26.14.0/installation/"
    "lib/node_modules/@railway/cli/bin/railway"
)
RUNNER = Path("/tmp/g2b_mongo_ro_run_v5_1_8.sh")
TUNNEL_LIB = Path("/tmp/g2b_mongo_ro_tunnel_lib_v5_1_8.py")
EXPECT_RUN = "6047fe3244f2f036d634438833b0be33413fffebd1c571a57c6fbd0c2cdd7b54"
EXPECT_TUN = "9a0ce3c84f0370619925c460973a1b244df190799a9ad64a7e237eae54d0432b"
EXPECT_CLI = "78023dc6b11713bd356b09bef2f941a1b43603d55c24da72c73c756af847bf2b"

PROJECT_ID = "1b31e62e-7ba7-4082-b643-72d221ee7fbe"
PROJECT_NAME = "omnia-api"
ENV_NAME = "production"
ENV_ID = "4d1606dc-6676-4b09-b088-7fececcd475b"
MONGO_NAME = "MongoDB"
MONGO_ID = "687fe570-6b09-40e5-957e-7fac91f5c93e"
MKOX_NAME = "MongoDB-mkOx"
LOCAL_PORT = 27118
TUNNEL_WAIT_S = 25
RELAY_HOST = "ssh.railway.com"
RELAY_PORT = 22

# Key registration decision codes (fail-closed).
KEY_REGISTERED = "REGISTERED"
KEY_UNREGISTERED = "UNREGISTERED"
KEY_AMBIGUOUS = "AMBIGUOUS"
KEY_LIST_FAILED = "LIST_FAILED"

DENY = [
    re.compile(r"(?i)(token|password|secret|authorization|api[_-]?key)\s*[:=]\s*\S+"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9\-._~+/]+=*"),
    re.compile(r"mongodb(?:\+srv)?:\/\/\S+", re.I),
    re.compile(r"(?i)RAILWAY_TOKEN\s*[:=]\s*\S+"),
    re.compile(r"eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),
    re.compile(r"(?i)\b(MONGO_URL|DATABASE_URL|MONGO_URI)\b"),
    re.compile(r"[^\s:@/]+:[^\s:@/]+@[^\s]+"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def scrub(text: str) -> str:
    lines = []
    for line in (text or "").splitlines():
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
    uri = 0
    for line in (raw or "").splitlines():
        if re.search(r"mongodb(?:\+srv)?:\/\/", line, re.I):
            uri += 1
        if any(p.search(line) for p in DENY):
            redacted += 1
    return {
        "raw_len": len(raw or ""),
        "lines": len((raw or "").splitlines()),
        "redacted_lines": redacted,
        "mongodb_uri_hits": uri,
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
        "stdout_scrubbed": scrub(out)[:12000],
        "stderr_scrubbed": scrub(err)[:6000],
        "stdout_stats": secret_stats(out),
        "stderr_stats": secret_stats(err),
        "_raw_stdout": out,
        "_raw_stderr": err,
    }


def strip_raw(commands: list[dict]) -> list[dict]:
    return [{k: v for k, v in c.items() if not k.startswith("_")} for c in commands]


def classify(text: str) -> str | None:
    if not TUNNEL_LIB.is_file():
        return None
    p = subprocess.run(
        ["python3", str(TUNNEL_LIB), "classify", "--text", text],
        text=True,
        capture_output=True,
        check=False,
    )
    try:
        return json.loads(p.stdout or "{}").get("classification")
    except json.JSONDecodeError:
        return None


def parse_json(raw: str):
    raw = (raw or "").strip()
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def tcp_ok(host: str, port: int, timeout: float = 5.0) -> dict:
    t0 = time.time()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return {"ok": True, "elapsed_s": round(time.time() - t0, 3), "error": None}
    except OSError as e:
        return {"ok": False, "elapsed_s": round(time.time() - t0, 3), "error": type(e).__name__}


def dns_lookup(host: str) -> dict:
    try:
        infos = socket.getaddrinfo(host, None)
        families = sorted({i[0].name for i in infos})
        return {"ok": True, "families": families, "addr_count": len(infos)}
    except OSError as e:
        return {"ok": False, "error": type(e).__name__}


def port_listening(port: int) -> bool:
    try:
        p = subprocess.run(["ss", "-ltn"], text=True, capture_output=True, timeout=5, check=False)
        return f":{port}" in ((p.stdout or "") + (p.stderr or ""))
    except Exception:
        return False


def decide_key_registration(
    personal_rc: int,
    personal_text: str,
    workspace_rc: int,
    workspace_text: str,
    local_comment: str,
) -> dict:
    """Fail-closed key registration decision. Pure function (unit-tested).

    REGISTERED only when evidence is clear that the local comment appears
    under a registered section and NOT under 'Local Keys (not registered)'.
    """
    if personal_rc != 0 and workspace_rc != 0:
        return {
            "status": KEY_LIST_FAILED,
            "allow_tunnel": False,
            "reason": "both_keys_list_rc_nonzero",
            "personal_rc": personal_rc,
            "workspace_rc": workspace_rc,
        }
    # Prefer personal list; workspace is supplemental. If personal fails but workspace
    # succeeds, still require unambiguous parse — else LIST_FAILED/AMBIGUOUS.
    texts: list[tuple[str, int, str]] = []
    if personal_rc == 0:
        texts.append(("personal", personal_rc, personal_text or ""))
    if workspace_rc == 0:
        texts.append(("workspace", workspace_rc, workspace_text or ""))
    if not texts:
        return {
            "status": KEY_LIST_FAILED,
            "allow_tunnel": False,
            "reason": "no_successful_keys_list",
            "personal_rc": personal_rc,
            "workspace_rc": workspace_rc,
        }

    comment = (local_comment or "").strip()
    if not comment:
        return {
            "status": KEY_AMBIGUOUS,
            "allow_tunnel": False,
            "reason": "empty_local_comment",
        }

    saw_unregistered = False
    saw_registered = False
    saw_comment = False

    non_empty = [(s, r, t) for s, r, t in texts if (t or "").strip()]
    if not non_empty:
        return {
            "status": KEY_AMBIGUOUS,
            "allow_tunnel": False,
            "reason": "empty_keys_list_output",
        }

    for _src, _rc, text in non_empty:
        if comment in text:
            saw_comment = True
        lower = text.lower()
        # Explicit not-registered section containing comment
        idx_nr = text.find("Local Keys (not registered)")
        idx_c = text.find(comment)
        if idx_nr != -1 and idx_c != -1 and idx_c > idx_nr:
            saw_unregistered = True
        # Registered headings
        if "registered ssh keys" in lower or "registered workspace" in lower:
            # If comment appears and not only after not-registered header
            if comment in text and not (idx_nr != -1 and idx_c > idx_nr):
                # Require that we are not in a "No SSH keys registered" empty state
                if re.search(r"no (ssh )?keys registered", lower):
                    pass
                else:
                    saw_registered = True
        if re.search(rf"Local Keys \(not registered\).*{re.escape(comment)}", text, re.S):
            saw_unregistered = True

    if saw_unregistered and not saw_registered:
        return {
            "status": KEY_UNREGISTERED,
            "allow_tunnel": False,
            "reason": "comment_in_not_registered_section",
            "comment_seen": saw_comment,
        }
    if saw_registered and not saw_unregistered and saw_comment:
        return {
            "status": KEY_REGISTERED,
            "allow_tunnel": True,
            "reason": "comment_in_registered_section",
            "comment_seen": True,
        }
    if not saw_comment:
        # Successful list but comment absent → treat as unregistered/absent (fail-closed)
        return {
            "status": KEY_UNREGISTERED,
            "allow_tunnel": False,
            "reason": "local_comment_not_seen_in_lists",
            "comment_seen": False,
        }
    return {
        "status": KEY_AMBIGUOUS,
        "allow_tunnel": False,
        "reason": "conflicting_or_unclear_registration_evidence",
        "comment_seen": saw_comment,
        "saw_registered": saw_registered,
        "saw_unregistered": saw_unregistered,
    }


def kill_owned_tree(proc: subprocess.Popen) -> dict:
    """Terminate the process group started with start_new_session=True only."""
    if proc.pid is None:
        return {"cleaned": False, "reason": "no_pid"}
    pgid = proc.pid  # session leader when start_new_session=True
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


def _drain_pipe(pipe, bucket: list[str]) -> None:
    try:
        while True:
            chunk = pipe.read(4096)
            if not chunk:
                break
            bucket.append(chunk)
    except Exception:
        pass


def ensure_out_dir(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    os.chmod(out, 0o700)


def offline_mode() -> bool:
    return os.environ.get("G2B21_OFFLINE", "").strip() == "1"


def main() -> int:
    out = Path(os.environ.get("G2B21_OUT", str(OUT_DEFAULT)))
    ensure_out_dir(out)

    commands: list[dict] = []
    notes: list[str] = []
    verdicts: dict[str, str] = {}
    offline = offline_mode()

    # --- integrity ---
    run_sha = sha256(RUNNER) if RUNNER.is_file() else None
    tun_sha = sha256(TUNNEL_LIB) if TUNNEL_LIB.is_file() else None
    cli_sha = sha256(RAIL) if RAIL.is_file() else None
    integrity = {
        "runner_sha": run_sha,
        "runner_ok": run_sha == EXPECT_RUN,
        "tunnel_lib_sha": tun_sha,
        "tunnel_lib_ok": tun_sha == EXPECT_TUN,
        "cli_sha": cli_sha,
        "cli_ok": cli_sha == EXPECT_CLI,
        "offline": offline,
    }
    if not offline and not all(
        [integrity["runner_ok"], integrity["tunnel_lib_ok"], integrity["cli_ok"]]
    ):
        verdicts["integrity"] = "FAIL"
        _persist(out, "FAIL", verdicts, integrity, {}, {}, {}, commands, notes, None, True)
        print("STOP:INTEGRITY_MISMATCH")
        return 10
    if offline:
        # Offline tests may skip binary presence; still record expected pins.
        verdicts["integrity"] = "PASS_OFFLINE"
    else:
        verdicts["integrity"] = "PASS"

    # local SSH preflight (filesystem only — allowed offline)
    if offline and os.environ.get("G2B21_MOCK_PREFLIGHT"):
        preflight = parse_json(os.environ["G2B21_MOCK_PREFLIGHT"]) or {}
    else:
        pf = subprocess.run(
            ["python3", str(TUNNEL_LIB), "preflight"],
            text=True,
            capture_output=True,
            check=False,
        )
        preflight = parse_json(pf.stdout) or {}
    if not preflight.get("ok"):
        verdicts["ssh_preflight"] = "FAIL"
        _persist(out, "FAIL", verdicts, integrity, preflight, {}, {}, commands, notes, None, True)
        print("STOP:SSH_PREFLIGHT")
        return 11
    verdicts["ssh_preflight"] = "PASS"
    local_comment = preflight.get("pub_comment") or ""

    if offline:
        # Offline: consume mock keys list env; never call railway/ssh/network.
        personal_rc = int(os.environ.get("G2B21_MOCK_KEYS_PERSONAL_RC", "1"))
        workspace_rc = int(os.environ.get("G2B21_MOCK_KEYS_WORKSPACE_RC", "1"))
        personal_text = os.environ.get("G2B21_MOCK_KEYS_PERSONAL_OUT", "")
        workspace_text = os.environ.get("G2B21_MOCK_KEYS_WORKSPACE_OUT", "")
        commands.append(
            {
                "name": "railway_whoami",
                "argv": ["MOCK"],
                "rc": 0,
                "note": "offline_skipped",
                "stdout_scrubbed": "",
                "stderr_scrubbed": "",
            }
        )
        verdicts["authentication"] = "PASS_OFFLINE"
    else:
        c = run_cmd("railway_whoami", [str(RAIL), "whoami"])
        commands.append(c)
        if c["rc"] != 0:
            verdicts["authentication"] = "FAIL"
            _persist(out, "FAIL", verdicts, integrity, preflight, {}, {}, commands, notes, None, True)
            print("STOP:AUTH")
            return 12
        verdicts["authentication"] = "PASS"

        c = run_cmd("railway_ssh_keys_list", [str(RAIL), "ssh", "keys", "list"])
        commands.append(c)
        c2 = run_cmd(
            "railway_ssh_keys_list_workspace",
            [
                str(RAIL),
                "ssh",
                "keys",
                "list",
                "--workspace",
                "fc9d7455-e670-4467-888d-50b75c1b7667",
            ],
            timeout=60,
        )
        commands.append(c2)
        personal_rc = c["rc"]
        workspace_rc = c2["rc"]
        personal_text = (c.get("_raw_stdout") or "") + (c.get("_raw_stderr") or "")
        workspace_text = (c2.get("_raw_stdout") or "") + (c2.get("_raw_stderr") or "")

    decision = decide_key_registration(
        personal_rc, personal_text, workspace_rc, workspace_text, local_comment
    )
    keys_state = {
        "local_comment": local_comment,
        "decision": decision,
        "keys_add_executed": False,
        "keys_remove_executed": False,
    }

    if decision["status"] == KEY_REGISTERED and decision.get("allow_tunnel"):
        verdicts["ssh_key_registration"] = "PASS"
        stop_for_key_auth = False
    else:
        verdicts["ssh_key_registration"] = f"FAIL_{decision['status']}"
        stop_for_key_auth = True
        notes.append(
            f"SSH key gate STOP: status={decision['status']} reason={decision.get('reason')}. "
            "Tunnel NOT attempted. keys add NOT executed."
        )
        # HARD STOP before relay/tunnel (G2B-21A B1).
        connection = {
            "attempted": False,
            "reason": f"KEY_GATE_{decision['status']}",
            "mongosh_invoked": False,
            "query_executed": False,
            "retry": False,
        }
        _persist(
            out,
            "PASS_WITH_LIMITATIONS" if offline else "PASS_WITH_LIMITATIONS",
            verdicts,
            integrity,
            preflight,
            keys_state,
            {"skipped": True, "reason": "key_gate_stop"},
            commands,
            notes,
            connection,
            stop_for_key_auth,
            identity=None,
            auth_request=_auth_request_21k(),
        )
        print(f"STOP:KEY_GATE:{decision['status']}")
        return 30

    # --- From here key is REGISTERED. Offline tests that need tunnel lifecycle
    # use G2B21_MOCK_TUNNEL=1 without railway.
    if offline:
        return _offline_post_key_path(
            out, verdicts, integrity, preflight, keys_state, commands, notes
        )

    # OpenSSH interactive probe removed (G2B-21A C2). DNS+TCP only.
    dns = dns_lookup(RELAY_HOST)
    tcp = tcp_ok(RELAY_HOST, RELAY_PORT, timeout=8.0)
    relay = {
        "host": RELAY_HOST,
        "port": RELAY_PORT,
        "dns": dns,
        "tcp": tcp,
        "ssh_batchmode_probe": False,
        "accept_new": False,
    }
    verdicts["relay_dns"] = "PASS" if dns.get("ok") else "FAIL"
    verdicts["relay_tcp"] = "PASS" if tcp.get("ok") else "FAIL"

    # identity
    c = run_cmd("railway_list_json", [str(RAIL), "list", "--json"])
    commands.append(c)
    listed = parse_json(c.get("_raw_stdout") or "")
    if c["rc"] != 0 or not isinstance(listed, list):
        verdicts["project"] = "FAIL"
        _persist(
            out, "FAIL", verdicts, integrity, preflight, keys_state, relay, commands, notes, None, False
        )
        print("STOP:LIST")
        return 13
    proj = next(
        (x for x in listed if x.get("id") == PROJECT_ID and x.get("name") == PROJECT_NAME),
        None,
    )
    if not proj:
        verdicts["project"] = "FAIL"
        _persist(
            out, "FAIL", verdicts, integrity, preflight, keys_state, relay, commands, notes, None, False
        )
        print("STOP:PROJECT")
        return 14
    verdicts["project"] = "PASS"
    env_id_seen = None
    for edge in ((proj.get("environments") or {}).get("edges") or []):
        node = (edge or {}).get("node") or {}
        if node.get("name") == ENV_NAME:
            env_id_seen = node.get("id")
            break

    c = run_cmd(
        "railway_status_json",
        [str(RAIL), "status", "--project", PROJECT_ID, "--environment", ENV_NAME, "--json"],
    )
    commands.append(c)
    if c["rc"] != 0:
        verdicts["environment"] = "FAIL"
        _persist(
            out, "FAIL", verdicts, integrity, preflight, keys_state, relay, commands, notes, None, False
        )
        print("STOP:ENV")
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
    services = parse_json(c.get("_raw_stdout") or "")
    if c["rc"] != 0 or not isinstance(services, list):
        verdicts["service"] = "FAIL"
        _persist(
            out, "FAIL", verdicts, integrity, preflight, keys_state, relay, commands, notes, None, False
        )
        print("STOP:SERVICE")
        return 16
    mongo = [s for s in services if s.get("name") == MONGO_NAME]
    if len(mongo) != 1 or mongo[0].get("id") != MONGO_ID:
        verdicts["service"] = "FAIL"
        _persist(
            out, "FAIL", verdicts, integrity, preflight, keys_state, relay, commands, notes, None, False
        )
        print("STOP:SERVICE_MISMATCH")
        return 17
    verdicts["service"] = "PASS"
    identity = {
        "project_name": PROJECT_NAME,
        "project_id": PROJECT_ID,
        "environment_name": ENV_NAME,
        "environment_id_seen": env_id_seen,
        "environment_id_match": env_id_seen == ENV_ID if env_id_seen else None,
        "mongo_service_name": MONGO_NAME,
        "mongo_service_id": MONGO_ID,
        "mkox_present": any(s.get("name") == MKOX_NAME for s in services),
        "mkox_selected": False,
    }
    verdicts["target"] = "PASS"

    if verdicts.get("relay_tcp") == "FAIL":
        notes.append("Relay TCP fail — tunnel skipped.")
        connection = {
            "attempted": False,
            "reason": "relay_tcp_unreachable",
            "mongosh_invoked": False,
            "query_executed": False,
            "retry": False,
        }
        # Fixed: no always-true boolean disjunction
        overall = "PASS_WITH_LIMITATIONS"
        _persist(
            out,
            overall,
            verdicts,
            integrity,
            preflight,
            keys_state,
            relay,
            commands,
            notes,
            connection,
            False,
            identity=identity,
        )
        print("STOP:RELAY_TCP")
        return 0

    if port_listening(LOCAL_PORT) or tcp_ok("127.0.0.1", LOCAL_PORT, 0.3).get("ok"):
        notes.append("local_port_busy")
        verdicts["tunnel"] = "FAIL"
        connection = {
            "attempted": False,
            "reason": "LOCAL_PORT_BUSY",
            "mongosh_invoked": False,
            "retry": False,
        }
        _persist(
            out,
            "FAIL",
            verdicts,
            integrity,
            preflight,
            keys_state,
            relay,
            commands,
            notes,
            connection,
            False,
            identity=identity,
        )
        print("STOP:LOCAL_PORT_BUSY")
        return 18

    # G2B-21 still unauthorized: refuse live tunnel unless explicitly armed.
    # G2B-21B must not create tunnels. Live connect requires G2B21_ALLOW_LIVE_TUNNEL=1
    # AND future Founder G2B-21 auth (checked by exact env formula).
    live_arm = os.environ.get("G2B21_ALLOW_LIVE_TUNNEL", "").strip()
    live_auth = os.environ.get("G2B21_LIVE_AUTH", "").strip()
    expected_live_auth = (
        "OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-21 — DIAGNOSI REMOTA E UN SOLO "
        "TENTATIVO DI CREAZIONE SSH TUNNEL RAILWAY PRODUCTION — NESSUNA QUERY, "
        "NESSUNA ACQUISIZIONE MONGODB"
    )
    if live_arm != "1" or live_auth != expected_live_auth:
        notes.append(
            "Live tunnel blocked in G2B-21B remediation binary: requires future G2B-21 auth arm."
        )
        verdicts["tunnel"] = "BLOCKED_AWAITING_G2B21_AUTH"
        connection = {
            "attempted": False,
            "reason": "G2B21_AUTH_REQUIRED",
            "mongosh_invoked": False,
            "retry": False,
        }
        _persist(
            out,
            "PASS_WITH_LIMITATIONS",
            verdicts,
            integrity,
            preflight,
            keys_state,
            relay,
            commands,
            notes,
            connection,
            False,
            identity=identity,
        )
        print("STOP:G2B21_AUTH_REQUIRED")
        return 31

    return _run_one_tunnel(
        out,
        verdicts,
        integrity,
        preflight,
        keys_state,
        relay,
        identity,
        commands,
        notes,
    )


def _offline_post_key_path(out, verdicts, integrity, preflight, keys_state, commands, notes) -> int:
    """After successful key gate in offline mode: optional mock tunnel lifecycle."""
    verdicts["target"] = "PASS_OFFLINE"
    mock = os.environ.get("G2B21_MOCK_TUNNEL", "").strip()
    if mock != "1":
        connection = {
            "attempted": False,
            "reason": "offline_no_mock_tunnel",
            "mongosh_invoked": False,
            "retry": False,
        }
        _persist(
            out,
            "PASS",
            verdicts,
            integrity,
            preflight,
            keys_state,
            {"offline": True},
            commands,
            notes,
            connection,
            False,
            identity={"offline": True},
        )
        print("OFFLINE_KEY_GATE_PASS")
        return 0

    # Mock tunnel: local listener process, exercise cleanup/process group — no railway.
    port = int(os.environ.get("G2B21_MOCK_TUNNEL_PORT", "27311"))
    hold = float(os.environ.get("G2B21_MOCK_TUNNEL_HOLD_S", "8"))
    script = (
        "import socket,time\n"
        f"s=socket.socket(); s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)\n"
        f"s.bind(('127.0.0.1',{port})); s.listen(1)\n"
        f"end=time.time()+{hold}\n"
        "while time.time()<end:\n"
        "    s.settimeout(0.2)\n"
        "    try:\n"
        "        c,a=s.accept(); c.close()\n"
        "    except socket.timeout:\n"
        "        pass\n"
        "s.close()\n"
    )
    proc = None
    buckets_out: list[str] = []
    buckets_err: list[str] = []
    try:
        proc = subprocess.Popen(
            [os.environ.get("PYTHON", "python3"), "-c", script],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            stdin=subprocess.DEVNULL,
            start_new_session=True,
        )
        t_out = threading.Thread(target=_drain_pipe, args=(proc.stdout, buckets_out), daemon=True)
        t_err = threading.Thread(target=_drain_pipe, args=(proc.stderr, buckets_err), daemon=True)
        t_out.start()
        t_err.start()
        ready = False
        deadline = time.time() + 5
        while time.time() < deadline:
            if tcp_ok("127.0.0.1", port, 0.3).get("ok"):
                ready = True
                break
            if proc.poll() is not None:
                break
            time.sleep(0.05)
        cleanup = kill_owned_tree(proc)
        t_out.join(timeout=2)
        t_err.join(timeout=2)
        verdicts["tunnel"] = "PASS" if ready and cleanup.get("cleaned") else "FAIL"
        connection = {
            "attempted": True,
            "attempts": 1,
            "retry": False,
            "method": "offline_mock_listener",
            "listener_ready": ready,
            "cleanup": cleanup,
            "mongosh_invoked": False,
            "query_executed": False,
            "railway_invoked": False,
            "stdout_stats": secret_stats("".join(buckets_out)),
            "stderr_stats": secret_stats("".join(buckets_err)),
        }
        overall = "PASS" if verdicts["tunnel"] == "PASS" else "FAIL"
        _persist(
            out,
            overall,
            verdicts,
            integrity,
            preflight,
            keys_state,
            {"offline": True},
            commands,
            notes,
            connection,
            False,
            identity={"offline": True},
        )
        print("OFFLINE_MOCK_TUNNEL_" + ("PASS" if overall == "PASS" else "FAIL"))
        return 0 if overall == "PASS" else 40
    finally:
        if proc is not None and proc.poll() is None:
            kill_owned_tree(proc)


def _run_one_tunnel(
    out, verdicts, integrity, preflight, keys_state, relay, identity, commands, notes
) -> int:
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
        t_out = threading.Thread(target=_drain_pipe, args=(proc.stdout, buckets_out), daemon=True)
        t_err = threading.Thread(target=_drain_pipe, args=(proc.stderr, buckets_err), daemon=True)
        t_out.start()
        t_err.start()
        listen_ok = False
        tcp_ready = False
        early_exit = None
        deadline = time.time() + TUNNEL_WAIT_S
        while time.time() < deadline:
            if proc.poll() is not None:
                early_exit = proc.returncode
                break
            if port_listening(LOCAL_PORT) or tcp_ok("127.0.0.1", LOCAL_PORT, 0.35).get("ok"):
                listen_ok = True
                tcp_ready = bool(tcp_ok("127.0.0.1", LOCAL_PORT, 1.5).get("ok"))
                break
            time.sleep(0.3)
        cleanup = kill_owned_tree(proc)
        t_out.join(timeout=2)
        t_err.join(timeout=2)
        raw_out = "".join(buckets_out)
        raw_err = "".join(buckets_err)
        classification = classify(raw_err + "\n" + raw_out)
        commands.append(
            {
                "name": "railway_connect_tunnel_only_ONCE",
                "argv": tunnel_argv,
                "rc": proc.returncode if proc.returncode is not None else early_exit,
                "elapsed_s": round(time.time() - t0, 3),
                "stdout_scrubbed": scrub(raw_out)[:4000],
                "stderr_scrubbed": scrub(raw_err)[:4000],
                "stdout_stats": secret_stats(raw_out),
                "stderr_stats": secret_stats(raw_err),
                "classification": classification,
                "note": "single attempt; drained pipes; process group cleanup",
            }
        )
        time.sleep(0.3)
        leftover = port_listening(LOCAL_PORT) or tcp_ok("127.0.0.1", LOCAL_PORT, 0.3).get("ok")
        connection = {
            "attempted": True,
            "attempts": 1,
            "retry": False,
            "method": "railway_connect_tunnel_only",
            "service": MONGO_NAME,
            "project_id": PROJECT_ID,
            "environment": ENV_NAME,
            "local_port": LOCAL_PORT,
            "owned_pid": proc.pid,
            "early_exit_rc": early_exit,
            "listener_ready": listen_ok,
            "tcp_ready": tcp_ready,
            "classification": classification,
            "cleanup": cleanup,
            "tunnel_left_open": bool(leftover),
            "mongosh_invoked": False,
            "query_executed": False,
            "load_agg": False,
            "acquire": False,
            "keys_add": False,
        }
        leak = bool(re.search(r"mongodb(?:\+srv)?:\/\/", json.dumps(strip_raw(commands)), re.I))
        verdicts["secrets"] = "FAIL" if leak else "PASS"
        if leftover:
            verdicts["tunnel"] = "FAIL"
            notes.append("tunnel_not_closed")
            print("STOP:TUNNEL_NOT_CLOSED")
            overall = "FAIL"
        elif listen_ok and tcp_ready:
            verdicts["tunnel"] = "PASS"
            print("TUNNEL_PASS")
            overall = "PASS"
        else:
            verdicts["tunnel"] = "FAIL"
            print("TUNNEL_FAIL")
            overall = "PASS_WITH_LIMITATIONS" if classification else "FAIL"
        verdicts["mongo_ops"] = "PASS_NONE"
        verdicts["acquire"] = "PASS_NONE"
        _persist(
            out,
            overall,
            verdicts,
            integrity,
            preflight,
            keys_state,
            relay,
            commands,
            notes,
            connection,
            False,
            identity=identity,
        )
        return 0 if overall == "PASS" else 1
    finally:
        if proc is not None and proc.poll() is None:
            kill_owned_tree(proc)


def _auth_request_21k() -> str:
    return (
        "OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-21K — REGISTRAZIONE CHIAVE SSH "
        "RAILWAY PER ACCOUNT/WORKSPACE OMNIA (COMMENTO omnia-authb-wsl) — "
        "SOLO railway ssh keys add DELLA CHIAVE LOCALE ESISTENTE — "
        "NESSUNA QUERY MONGODB — NESSUNA ACQUISIZIONE"
    )


def _persist(
    out: Path,
    overall,
    verdicts,
    integrity,
    preflight,
    keys_state,
    relay,
    commands,
    notes,
    connection,
    stop_for_key_auth,
    identity=None,
    auth_request=None,
):
    result = {
        "overall": overall,
        "fase": "G2B-21B",
        "verdicts": verdicts,
        "integrity": integrity,
        "ssh_preflight": preflight,
        "keys_state": keys_state,
        "relay": relay,
        "identity": identity,
        "connection": connection,
        "commands": strip_raw(commands),
        "notes": notes,
        "stop_before_tunnel_on_key_gate": True,
        "stop_for_key_auth": stop_for_key_auth,
        "keys_add_executed": False,
        "mongosh": False,
        "query": False,
        "acquire": False,
        "ssh_batchmode_probe": False,
        "auth_request_if_needed": auth_request,
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    text = json.dumps(result, indent=2) + "\n"
    if re.search(r"mongodb(?:\+srv)?:\/\/", text, re.I):
        text = re.sub(r"mongodb(?:\+srv)?:\/\/\S+", "[REDACTED_URI]", text, flags=re.I)
    path = out / "g2b21_result.json"
    path.write_text(text, encoding="utf-8")
    os.chmod(path, 0o600)
    # Staging copy only when not offline-unit path override
    if os.environ.get("G2B21_SKIP_STAGING_COPY", "").strip() != "1":
        try:
            STAGING.joinpath("g2b21_result.json").write_text(text, encoding="utf-8")
        except OSError:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
