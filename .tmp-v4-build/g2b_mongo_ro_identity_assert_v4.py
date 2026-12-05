#!/usr/bin/env python3
"""G2-B-MONGO-RO-AGG V4 identity assert — environment-first, fail-closed."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

EXPECTED_PROJECT_ID = "1b31e62e-7ba7-4082-b643-72d221ee7fbe"
EXPECTED_PROJECT_NAME = "omnia-api"
EXPECTED_ENV_NAME = "production"
EXPECTED_ENV_ID = "4d1606dc-6676-4b09-b088-7fececcd475b"
EXPECTED_SERVICE_NAME = "MongoDB"
EXPECTED_SERVICE_ID = "687fe570-6b09-40e5-957e-7fac91f5c93e"
FORBIDDEN_API_SERVICE_ID = "b68b446c-46de-429e-b762-c98b1f88a7c3"
FORBIDDEN_MKOX_SERVICE_ID = "2adc2011-38c9-4f32-ba28-ba0e826e4562"
FORBIDDEN_SERVICE_NAME = "MongoDB-mkOx"


def _fail(errors: list[str], **extra: Any) -> dict:
    out = {
        "ok": False,
        "errors": errors,
        "projectId": extra.get("projectId"),
        "projectName": extra.get("projectName"),
        "environmentId": None,
        "environmentName": EXPECTED_ENV_NAME,
        "mongoService": None,
        "mkOxPresent": bool(extra.get("mkOxPresent")),
        "mkOxSelected": False,
        "notes": {
            "api_service_id_not_used": FORBIDDEN_API_SERVICE_ID,
            "mkox_service_id_not_used": FORBIDDEN_MKOX_SERVICE_ID,
            "mongo_service_id_source": "G2-B status.json historical",
            "env_analysis": "environment_nodes_first",
        },
    }
    return out


def _as_list_edges(container: Any, key: str) -> tuple[list | None, str | None]:
    if not isinstance(container, dict):
        return None, f"{key}_parent_not_object"
    node = container.get(key)
    if node is None:
        return None, f"{key}_missing"
    if not isinstance(node, dict):
        return None, f"{key}_not_object"
    edges = node.get("edges")
    if edges is None:
        return None, f"{key}_edges_missing"
    if not isinstance(edges, list):
        return None, f"{key}_edges_not_list"
    return edges, None


def assert_identity(status: dict) -> dict:
    errors: list[str] = []
    if not isinstance(status, dict):
        return _fail(["status_not_object"])

    pid = status.get("id")
    pname = status.get("name")
    if pid != EXPECTED_PROJECT_ID:
        errors.append("project_id_mismatch")
    if pname != EXPECTED_PROJECT_NAME:
        errors.append("project_name_mismatch")

    env_edges, env_err = _as_list_edges(status, "environments")
    if env_err:
        errors.append(env_err)
        return _fail(errors, projectId=pid, projectName=pname)

    env_nodes: list[dict] = []
    env_ids_seen: set[str] = set()
    for e in env_edges:
        if not isinstance(e, dict):
            errors.append("environment_edge_not_object")
            continue
        node = e.get("node")
        if not isinstance(node, dict):
            errors.append("environment_node_not_object")
            continue
        eid = node.get("id")
        ename = node.get("name")
        if not isinstance(eid, str) or not eid:
            errors.append("environment_id_invalid")
            continue
        if not isinstance(ename, str) or not ename:
            errors.append("environment_name_invalid")
            continue
        if eid in env_ids_seen:
            errors.append("environment_id_duplicate")
        env_ids_seen.add(eid)
        env_nodes.append(node)

    # Uniqueness of production across ALL environment nodes (even empty)
    prod_nodes = [n for n in env_nodes if n.get("name") == EXPECTED_ENV_NAME]
    if len(prod_nodes) == 0:
        errors.append("environment_missing")
    elif len(prod_nodes) > 1:
        errors.append("environment_ambiguous")
    else:
        prod = prod_nodes[0]
        if prod.get("id") != EXPECTED_ENV_ID:
            errors.append("environment_id_mismatch")

    selected_mongo = None
    mkox_present = False

    if len(prod_nodes) == 1 and prod_nodes[0].get("id") == EXPECTED_ENV_ID:
        prod = prod_nodes[0]
        si_edges, si_err = _as_list_edges(prod, "serviceInstances")
        if si_err:
            # empty/missing serviceInstances is a hard fail for Mongo selection
            errors.append(si_err)
        else:
            services: list[dict] = []
            for si in si_edges:
                if not isinstance(si, dict):
                    errors.append("service_edge_not_object")
                    continue
                sn = si.get("node")
                if not isinstance(sn, dict):
                    errors.append("service_node_not_object")
                    continue
                sname = sn.get("serviceName")
                sid = sn.get("serviceId")
                iid = sn.get("id")
                if not isinstance(sname, str) or not sname:
                    errors.append("service_name_invalid")
                    continue
                if not isinstance(sid, str) or not sid:
                    errors.append("service_id_invalid")
                    continue
                services.append(
                    {
                        "environmentName": EXPECTED_ENV_NAME,
                        "environmentId": EXPECTED_ENV_ID,
                        "serviceName": sname,
                        "serviceId": sid,
                        "instanceId": iid if isinstance(iid, str) else None,
                    }
                )

            mkox_present = any(
                s["serviceName"] == FORBIDDEN_SERVICE_NAME
                or s["serviceId"] == FORBIDDEN_MKOX_SERVICE_ID
                for s in services
            )

            # Never select API as Mongo
            for s in services:
                if s["serviceId"] == FORBIDDEN_API_SERVICE_ID and s["serviceName"] == EXPECTED_SERVICE_NAME:
                    errors.append("api_service_id_mislabelled_as_mongodb")

            mongo = [
                s
                for s in services
                if s["serviceName"] == EXPECTED_SERVICE_NAME
            ]
            if len(mongo) == 0:
                errors.append("mongodb_service_missing")
            elif len(mongo) > 1:
                errors.append("mongodb_service_ambiguous")
            else:
                selected_mongo = mongo[0]
                if selected_mongo["serviceId"] != EXPECTED_SERVICE_ID:
                    errors.append("mongodb_service_id_mismatch")
                if selected_mongo["serviceId"] == FORBIDDEN_API_SERVICE_ID:
                    errors.append("api_service_confused_as_mongodb")
                if selected_mongo["serviceId"] == FORBIDDEN_MKOX_SERVICE_ID:
                    errors.append("mkox_service_confused_as_mongodb")
                if selected_mongo["serviceName"] == FORBIDDEN_SERVICE_NAME:
                    errors.append("forbidden_service_selected")

    mkox_selected = bool(
        selected_mongo
        and (
            selected_mongo.get("serviceName") == FORBIDDEN_SERVICE_NAME
            or selected_mongo.get("serviceId") == FORBIDDEN_MKOX_SERVICE_ID
        )
    )
    if mkox_selected:
        errors.append("mkox_selected")

    ok = len(errors) == 0 and selected_mongo is not None and not mkox_selected
    return {
        "ok": ok,
        "errors": errors,
        "projectId": pid,
        "projectName": pname,
        "environmentName": EXPECTED_ENV_NAME,
        "environmentId": EXPECTED_ENV_ID if (len(prod_nodes) == 1 and prod_nodes[0].get("id") == EXPECTED_ENV_ID) else None,
        "mongoService": selected_mongo if ok else (selected_mongo if len(errors) and selected_mongo else None),
        "mkOxPresent": mkox_present,
        "mkOxSelected": mkox_selected,
        "notes": {
            "api_service_id_not_used": FORBIDDEN_API_SERVICE_ID,
            "mkox_service_id_not_used": FORBIDDEN_MKOX_SERVICE_ID,
            "mongo_service_id_source": "G2-B status.json historical",
            "env_analysis": "environment_nodes_first",
            "production_env_nodes": len(prod_nodes),
            "total_env_nodes": len(env_nodes),
        },
    }


def main() -> int:
    if len(sys.argv) != 2:
        print(json.dumps({"ok": False, "errors": ["usage"], "mongoService": None}))
        return 2
    path = Path(sys.argv[1])
    try:
        raw = path.read_text(encoding="utf-8")
        status = json.loads(raw)
    except json.JSONDecodeError:
        print(json.dumps({"ok": False, "errors": ["malformed_json"], "mongoService": None}, indent=2))
        return 10
    except OSError:
        print(json.dumps({"ok": False, "errors": ["unreadable_file"], "mongoService": None}, indent=2))
        return 10
    if not isinstance(status, dict) or not status:
        print(json.dumps({"ok": False, "errors": ["incomplete_identity"], "mongoService": None}, indent=2))
        return 10
    if status.get("id") is None or status.get("name") is None:
        print(json.dumps({"ok": False, "errors": ["incomplete_identity"], "mongoService": None}, indent=2))
        return 10
    result = assert_identity(status)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["ok"] else 10


if __name__ == "__main__":
    raise SystemExit(main())
