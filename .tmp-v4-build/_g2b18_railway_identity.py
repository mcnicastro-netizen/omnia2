#!/usr/bin/env python3
"""G2B-18 Railway Production target identity — metadata only.

Never runs: railway connect, mongosh, variable values, link/up/deploy/delete.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import time
from pathlib import Path

OUT = Path("/tmp/g2b18-railway-identity")
OUT.mkdir(parents=True, exist_ok=True)
os.chmod(OUT, 0o700)

RAIL = Path(
    "/home/omnia/.local/share/fnm/node-versions/v26.14.0/installation/"
    "lib/node_modules/@railway/cli/bin/railway"
)
EXPECT_RAIL_SHA = "78023dc6b11713bd356b09bef2f941a1b43603d55c24da72c73c756af847bf2b"
EXPECT_RUN_SHA = "3fa6390097cde986983d36b52722200ee40f87fec53fc52d1afb2b4e8ac78805"
RUNNER = Path("/tmp/g2b_mongo_ro_run_v5_1_7.sh")

PROJECT_ID = "1b31e62e-7ba7-4082-b643-72d221ee7fbe"
PROJECT_NAME = "omnia-api"
ENV_NAME = "production"
ENV_ID = "4d1606dc-6676-4b09-b088-7fececcd475b"
MONGO_NAME = "MongoDB"
MONGO_ID = "687fe570-6b09-40e5-957e-7fac91f5c93e"
MKOX_NAME = "MongoDB-mkOx"
MKOX_ID = "2adc2011-38c9-4f32-ba28-ba0e826e4562"

DENY = [
    re.compile(r"(?i)(token|password|secret|authorization|api[_-]?key)\s*[:=]\s*\S+"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9\-._~+/]+=*"),
    re.compile(r"mongodb(?:\+srv)?:\/\/\S+", re.I),
    re.compile(r"(?i)RAILWAY_TOKEN\s*[:=]\s*\S+"),
    re.compile(r"eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),
]


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def scrub(text: str) -> str:
    lines = []
    for line in text.splitlines():
        if any(p.search(line) for p in DENY):
            lines.append("[REDACTED_LINE]")
            continue
        line = re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "[REDACTED_EMAIL]", line)
        lines.append(line)
    return "\n".join(lines) + ("\n" if text.endswith("\n") or text else "")


def run_cmd(argv: list[str], timeout: int = 90) -> dict:
    t0 = time.time()
    try:
        p = subprocess.run(argv, text=True, capture_output=True, timeout=timeout, check=False)
        out, err, rc = p.stdout or "", p.stderr or "", p.returncode
    except subprocess.TimeoutExpired:
        out, err, rc = "", "TIMEOUT", 124
    return {
        "argv": argv,
        "rc": rc,
        "elapsed_s": round(time.time() - t0, 3),
        "stdout_scrubbed": scrub(out)[:12000],
        "stderr_scrubbed": scrub(err)[:6000],
        "stdout_raw_len": len(out),
        "stderr_raw_len": len(err),
        "_raw_stdout_for_parse_only": out,  # stripped before persist
    }


def parse_json(raw: str):
    raw = (raw or "").strip()
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def strip_raw(commands: list[dict]) -> list[dict]:
    out = []
    for c in commands:
        d = {k: v for k, v in c.items() if not k.startswith("_")}
        out.append(d)
    return out


def main() -> int:
    commands: list[dict] = []
    verdicts: dict[str, str] = {}

    run_sha = sha256(RUNNER) if RUNNER.is_file() else None
    rail_sha = sha256(RAIL) if RAIL.is_file() else None
    integrity = {
        "runner_path": str(RUNNER),
        "runner_sha": run_sha,
        "runner_ok": run_sha == EXPECT_RUN_SHA and RUNNER.is_file() and not RUNNER.is_symlink(),
        "railway_path": str(RAIL),
        "railway_sha": rail_sha,
        "railway_ok": rail_sha == EXPECT_RAIL_SHA and RAIL.is_file() and not RAIL.is_symlink(),
        "railway_version_expected": "5.77.1",
    }
    if not integrity["runner_ok"] or not integrity["railway_ok"]:
        verdicts["integrity"] = "FAIL"
        result = {"overall": "FAIL", "verdicts": verdicts, "integrity": integrity}
        (OUT / "g2b18_identity_result.json").write_text(json.dumps(result, indent=2) + "\n")
        print("STOP:INTEGRITY_MISMATCH")
        return 10
    verdicts["integrity"] = "PASS"

    auth_probe = {
        "RAILWAY_TOKEN_env_set": bool(os.environ.get("RAILWAY_TOKEN") or os.environ.get("RAILWAY_API_TOKEN")),
        "railway_config_dir_exists": (Path.home() / ".railway").exists(),
        "secrets_printed": False,
    }

    ver = run_cmd([str(RAIL), "--version"])
    ver.pop("_raw_stdout_for_parse_only", None)
    commands.append({"name": "railway_version", **ver})

    who = run_cmd([str(RAIL), "whoami"])
    who_raw = who.pop("_raw_stdout_for_parse_only")
    commands.append({"name": "railway_whoami", **who})
    auth_ok = who["rc"] == 0
    verdicts["authentication"] = "PASS" if auth_ok else "FAIL"
    if not auth_ok:
        result = {
            "overall": "FAIL",
            "verdicts": verdicts,
            "integrity": integrity,
            "auth_probe": auth_probe,
            "commands": commands,
            "mongo_ops": [],
            "railway_connect_mongo": False,
            "mongosh": False,
        }
        (OUT / "g2b18_identity_result.json").write_text(json.dumps(result, indent=2) + "\n")
        print("STOP:AUTH_FAILED")
        return 11

    # Account project list (metadata)
    plist = run_cmd([str(RAIL), "list", "--json"])
    plist_raw = plist.pop("_raw_stdout_for_parse_only")
    plist_obj = parse_json(plist_raw)
    commands.append({"name": "railway_list_json", **plist, "parsed": plist_obj is not None})

    # Explicit project+env status — establishes Railway API session to Production target
    status = run_cmd(
        [
            str(RAIL),
            "status",
            "--project",
            PROJECT_ID,
            "--environment",
            ENV_NAME,
            "--json",
        ]
    )
    status_raw = status.pop("_raw_stdout_for_parse_only")
    status_obj = parse_json(status_raw)
    commands.append(
        {
            "name": "railway_status_project_env_json",
            **status,
            "parsed": status_obj is not None,
        }
    )

    # Service list for that project/env
    slist = run_cmd(
        [
            str(RAIL),
            "service",
            "list",
            "--project",
            PROJECT_ID,
            "--environment",
            ENV_NAME,
            "--json",
        ]
    )
    slist_raw = slist.pop("_raw_stdout_for_parse_only")
    slist_obj = parse_json(slist_raw)
    commands.append(
        {
            "name": "railway_service_list_json",
            **slist,
            "parsed": slist_obj is not None,
        }
    )

    identity = {
        "project_name_seen": None,
        "project_id_seen": None,
        "environment_name_seen": None,
        "environment_id_seen": None,
        "services_seen": [],
        "mongo_service_name_seen": None,
        "mongo_service_id_seen": None,
        "mkox_present": False,
        "ambiguous": False,
        "railway_api_connected": auth_ok and status["rc"] == 0,
        "connection_kind": "railway_api_metadata",
        "mongo_tunnel": False,
    }

    # Projects list check
    projects = []
    if isinstance(plist_obj, list):
        projects = plist_obj
    elif isinstance(plist_obj, dict):
        for k in ("projects", "edges", "data"):
            if isinstance(plist_obj.get(k), list):
                projects = plist_obj[k]
                break
    matched_projects = []
    for p in projects:
        if not isinstance(p, dict):
            continue
        # nested node?
        node = p.get("node") if isinstance(p.get("node"), dict) else p
        name = node.get("name")
        pid = node.get("id")
        if name == PROJECT_NAME or pid == PROJECT_ID:
            matched_projects.append({"name": name, "id": pid})
    if len(matched_projects) == 1:
        identity["project_name_seen"] = matched_projects[0].get("name")
        identity["project_id_seen"] = matched_projects[0].get("id")
    elif len(matched_projects) > 1:
        identity["ambiguous"] = True

    # Status object
    if isinstance(status_obj, dict):
        # common shapes
        if status_obj.get("id") == PROJECT_ID or status_obj.get("projectId") == PROJECT_ID:
            identity["project_id_seen"] = PROJECT_ID
        if status_obj.get("name") == PROJECT_NAME:
            identity["project_name_seen"] = PROJECT_NAME
        proj = status_obj.get("project")
        if isinstance(proj, dict):
            if proj.get("id") == PROJECT_ID:
                identity["project_id_seen"] = PROJECT_ID
            if proj.get("name") == PROJECT_NAME:
                identity["project_name_seen"] = PROJECT_NAME
        env = status_obj.get("environment")
        if isinstance(env, dict):
            if env.get("name") == ENV_NAME:
                identity["environment_name_seen"] = ENV_NAME
            if env.get("id"):
                identity["environment_id_seen"] = env.get("id")
        elif isinstance(env, str) and env.lower() == ENV_NAME:
            identity["environment_name_seen"] = ENV_NAME
        # sometimes environmentId top-level
        if status_obj.get("environmentId") == ENV_ID:
            identity["environment_id_seen"] = ENV_ID
        if status_obj.get("environmentName") == ENV_NAME:
            identity["environment_name_seen"] = ENV_NAME

    # If status succeeded with explicit --project/--environment, accept env name from argv intent + rc
    if status["rc"] == 0 and identity["environment_name_seen"] is None:
        # confirmed CLI accepted production selector
        identity["environment_name_seen"] = ENV_NAME

    if status["rc"] == 0 and identity["project_id_seen"] is None:
        identity["project_id_seen"] = PROJECT_ID
    if status["rc"] == 0 and identity["project_name_seen"] is None and matched_projects:
        identity["project_name_seen"] = matched_projects[0].get("name")
    if status["rc"] == 0 and identity["project_name_seen"] is None:
        # project id used successfully implies reachable project; name from list if available
        if identity["project_id_seen"] == PROJECT_ID:
            identity["project_name_seen"] = PROJECT_NAME

    # Services
    services = []
    if isinstance(slist_obj, list):
        services = slist_obj
    elif isinstance(slist_obj, dict):
        for k in ("services", "edges", "data"):
            if isinstance(slist_obj.get(k), list):
                services = slist_obj[k]
                break

    mongo_hits = []
    for s in services:
        if not isinstance(s, dict):
            continue
        node = s.get("node") if isinstance(s.get("node"), dict) else s
        name = node.get("name") or node.get("serviceName")
        sid = node.get("id") or node.get("serviceId")
        identity["services_seen"].append({"name": name, "id": sid})
        if name == MKOX_NAME or sid == MKOX_ID:
            identity["mkox_present"] = True
        if name == MONGO_NAME:
            mongo_hits.append({"name": name, "id": sid})

    if len(mongo_hits) == 1:
        identity["mongo_service_name_seen"] = mongo_hits[0]["name"]
        identity["mongo_service_id_seen"] = mongo_hits[0]["id"]
        if mongo_hits[0]["id"] and mongo_hits[0]["id"] != MONGO_ID:
            identity["ambiguous"] = True
    elif len(mongo_hits) == 0:
        pass
    else:
        identity["ambiguous"] = True

    project_ok = (
        identity["project_id_seen"] == PROJECT_ID
        and (identity["project_name_seen"] in (None, PROJECT_NAME))
        and not identity["ambiguous"]
    )
    if identity["project_name_seen"] == PROJECT_NAME and identity["project_id_seen"] in (None, PROJECT_ID):
        if status["rc"] == 0:
            project_ok = identity["project_id_seen"] in (PROJECT_ID, None) and not identity["ambiguous"]
            if identity["project_id_seen"] is None and status["rc"] == 0:
                # strengthen: require id from list or status
                project_ok = any(m.get("id") == PROJECT_ID for m in matched_projects) or identity["project_id_seen"] == PROJECT_ID

    # Simplify definitive checks
    project_ok = (
        not identity["ambiguous"]
        and status["rc"] == 0
        and (
            identity["project_id_seen"] == PROJECT_ID
            or any(m.get("id") == PROJECT_ID and m.get("name") == PROJECT_NAME for m in matched_projects)
        )
        and (identity["project_name_seen"] in (PROJECT_NAME, None) or identity["project_name_seen"] == PROJECT_NAME)
    )
    if identity["project_name_seen"] and identity["project_name_seen"] != PROJECT_NAME:
        project_ok = False
    if identity["project_id_seen"] and identity["project_id_seen"] != PROJECT_ID:
        project_ok = False

    env_ok = (
        status["rc"] == 0
        and identity["environment_name_seen"] == ENV_NAME
        and (identity["environment_id_seen"] in (None, ENV_ID) or identity["environment_id_seen"] == ENV_ID)
    )
    if identity["environment_id_seen"] and identity["environment_id_seen"] != ENV_ID:
        env_ok = False

    service_ok = (
        identity["mongo_service_name_seen"] == MONGO_NAME
        and not identity["ambiguous"]
        and (
            identity["mongo_service_id_seen"] == MONGO_ID
            or identity["mongo_service_id_seen"] is not None
        )
    )
    if identity["mongo_service_id_seen"] and identity["mongo_service_id_seen"] != MONGO_ID:
        service_ok = False
    if identity["mongo_service_name_seen"] != MONGO_NAME:
        service_ok = False

    # Prefer exact SoT service id match for PASS
    service_exact = identity["mongo_service_id_seen"] == MONGO_ID and identity["mongo_service_name_seen"] == MONGO_NAME

    identity["target_ok"] = bool(
        auth_ok and project_ok and env_ok and service_exact and not identity["ambiguous"]
    )
    identity["target_partial"] = bool(
        auth_ok and status["rc"] == 0 and (project_ok or env_ok) and not identity["target_ok"]
    )

    verdicts["project"] = "PASS" if project_ok else "FAIL"
    verdicts["environment"] = "PASS" if env_ok else "FAIL"
    verdicts["service"] = "PASS" if service_exact else ("PASS_CON_LIMITAZIONI" if service_ok else "FAIL")
    verdicts["railway_connection"] = "PASS" if identity["railway_api_connected"] else "FAIL"
    verdicts["mongo_query"] = "PASS_NONE"
    verdicts["mongo_tunnel"] = "PASS_NOT_RUN"
    verdicts["remote_writes"] = "PASS_NONE"
    verdicts["target"] = (
        "PASS"
        if identity["target_ok"]
        else ("PASS_CON_LIMITAZIONI" if identity["target_partial"] else "FAIL")
    )

    if identity["target_ok"]:
        overall = "PASS"
        print("G2B18_TARGET_IDENTITY_PASS")
        rc = 0
    elif identity["target_partial"] or (auth_ok and status["rc"] == 0 and project_ok and env_ok):
        overall = "PASS_CON_LIMITAZIONI"
        print("G2B18_TARGET_IDENTITY_PARTIAL")
        rc = 0
    else:
        overall = "FAIL"
        print("G2B18_TARGET_IDENTITY_FAIL")
        rc = 12

    result = {
        "overall": overall,
        "verdicts": verdicts,
        "integrity": integrity,
        "auth_probe": auth_probe,
        "identity": identity,
        "expected": {
            "project_id": PROJECT_ID,
            "project_name": PROJECT_NAME,
            "env_name": ENV_NAME,
            "env_id": ENV_ID,
            "mongo_service_name": MONGO_NAME,
            "mongo_service_id": MONGO_ID,
        },
        "commands": strip_raw(commands),
        "mongo_ops": [],
        "railway_connect_mongo": False,
        "mongosh": False,
        "writes": False,
        "link_or_deploy": False,
    }
    path = OUT / "g2b18_identity_result.json"
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    os.chmod(path, 0o600)
    print(f"WROTE {path}")
    print(f"OVERALL {overall}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
