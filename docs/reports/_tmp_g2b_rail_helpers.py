#!/usr/bin/env python3
"""Temporary G2-B-RAIL-RO helpers. Do not commit secrets. Scrub outputs."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REDACT_PATTERNS = [
    (re.compile(r"(?i)(mongodb(?:\+srv)?://)[^\s\"']+"), r"\1[REDACTED]"),
    (re.compile(r"(?i)(password|passwd|pwd|secret|token|api[_-]?key|authorization|bearer)\s*[:=]\s*\S+"), r"\1=[REDACTED]"),
    (re.compile(r"(?i)(ADMIN_PASSWORD|MONGO_URL|DATABASE_URL|JWT_SECRET|REDIS_URL)\s*[:=]\s*\S+"), r"\1=[REDACTED]"),
    (re.compile(r"(?i)eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"), "[REDACTED_JWT]"),
]


def scrub(text: str) -> str:
    out = text
    for pat, repl in REDACT_PATTERNS:
        out = pat.sub(repl, out)
    return out


def cmd_projects(path: str) -> None:
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    projects = []
    if isinstance(d, list):
        projects = d
    elif isinstance(d, dict):
        if "projects" in d:
            projects = d["projects"]
        elif "edges" in d:
            projects = [e.get("node", e) for e in d["edges"]]
        else:
            for v in d.values():
                if isinstance(v, list):
                    for item in v:
                        if isinstance(item, dict) and "projects" in item:
                            projects.extend(item["projects"])
                        elif isinstance(item, dict) and {"id", "name"} <= item.keys():
                            projects.append(item)
    for p in projects:
        if isinstance(p, dict) and "name" in p:
            print(f"{p.get('id')} | {p.get('name')}")
    if not projects and isinstance(d, dict):
        print("TOP_KEYS:", sorted(d.keys()))


def cmd_status(path: str) -> None:
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    # Print identity fields only
    keep = ["id", "name", "projectId", "environmentId", "serviceId"]
    def slim(obj, depth=0):
        if depth > 4:
            return "..."
        if isinstance(obj, dict):
            out = {}
            for k, v in obj.items():
                lk = k.lower()
                if any(s in lk for s in ("token", "secret", "password", "key", "url", "uri", "value")):
                    continue
                if k in keep or k in ("services", "environments", "deployments", "status", "createdAt", "updatedAt"):
                    out[k] = slim(v, depth + 1)
                elif isinstance(v, (dict, list)) and k in ("project", "environment", "service", "edge", "node"):
                    out[k] = slim(v, depth + 1)
            return out
        if isinstance(obj, list):
            return [slim(x, depth + 1) for x in obj[:50]]
        return obj
    print(json.dumps(slim(d), indent=2, default=str)[:8000])


def cmd_deployments(path: str) -> None:
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    items = d if isinstance(d, list) else d.get("deployments") or d.get("edges") or []
    if isinstance(items, dict):
        items = items.get("edges") or [items]
    rows = []
    for it in items:
        node = it.get("node", it) if isinstance(it, dict) else {}
        if not isinstance(node, dict):
            continue
        rows.append(
            {
                "id": node.get("id"),
                "status": node.get("status"),
                "createdAt": node.get("createdAt"),
                "updatedAt": node.get("updatedAt") or node.get("completedAt"),
                "meta": {
                    k: node.get(k)
                    for k in (
                        "staticUrl",
                        "url",
                        "canRedeploy",
                        "canRollback",
                        "projectId",
                        "environmentId",
                        "serviceId",
                        "meta",
                    )
                    if k in node
                },
            }
        )
        # imageDigest / meta nested
        meta = node.get("meta") if isinstance(node.get("meta"), dict) else {}
        for k in ("imageDigest", "image", "buildOnly", "configFile", "commitHash", "commitMessage", "repo", "branch", "reason", "cliCaller", "serviceManifest", "fileServiceManifest"):
            if k in node:
                rows[-1][k] = node.get(k)
            if k in meta:
                rows[-1].setdefault("meta_fields", {})[k] = meta.get(k)
        # catch nested imageDigest
        for k, v in node.items():
            if "digest" in k.lower() or k.lower() in ("commit", "commithash", "sha"):
                rows[-1][k] = v
    print(json.dumps(rows, indent=2, default=str)[:50000])


def cmd_scrub_logs(path: str) -> None:
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    print(scrub(text))


def main() -> None:
    if len(sys.argv) < 3:
        print("usage: helper <projects|status|deployments|scrub-logs> <path>", file=sys.stderr)
        sys.exit(2)
    op, path = sys.argv[1], sys.argv[2]
    if op == "projects":
        cmd_projects(path)
    elif op == "status":
        cmd_status(path)
    elif op == "deployments":
        cmd_deployments(path)
    elif op == "scrub-logs":
        cmd_scrub_logs(path)
    else:
        sys.exit(2)


if __name__ == "__main__":
    main()
