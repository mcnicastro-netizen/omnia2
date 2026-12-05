#!/usr/bin/env python3
"""Generate V4 identity fixtures under /tmp/g2b-mongo-fixtures-v4."""
from __future__ import annotations

import json
from pathlib import Path

OUT = Path("/tmp/g2b-mongo-fixtures-v4")
OUT.mkdir(parents=True, exist_ok=True)

PID = "1b31e62e-7ba7-4082-b643-72d221ee7fbe"
PNAME = "omnia-api"
EID = "4d1606dc-6676-4b09-b088-7fececcd475b"
ENAME = "production"
SID = "687fe570-6b09-40e5-957e-7fac91f5c93e"
SNAME = "MongoDB"
API_SID = "b68b446c-46de-429e-b762-c98b1f88a7c3"
MKOX_SID = "2adc2011-38c9-4f32-ba28-ba0e826e4562"


def env_node(eid, ename, services):
    nodes = []
    for s in services:
        nodes.append(
            {
                "node": {
                    "id": s.get("instanceId", "inst"),
                    "serviceId": s["serviceId"],
                    "serviceName": s["serviceName"],
                }
            }
        )
    return {
        "node": {
            "id": eid,
            "name": ename,
            "serviceInstances": {"edges": nodes},
        }
    }


def wrap(env_edges, pid=PID, pname=PNAME):
    return {"id": pid, "name": pname, "environments": {"edges": env_edges}}


def write(name, obj):
    (OUT / name).write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


write(
    "ok.json",
    wrap(
        [
            env_node(
                EID,
                ENAME,
                [
                    {"serviceId": SID, "serviceName": SNAME, "instanceId": "inst-mongo"},
                    {"serviceId": MKOX_SID, "serviceName": "MongoDB-mkOx", "instanceId": "inst-mkox"},
                    {"serviceId": API_SID, "serviceName": "omnia-api", "instanceId": "inst-api"},
                ],
            )
        ]
    ),
)
write(
    "project_wrong.json",
    wrap(
        [env_node(EID, ENAME, [{"serviceId": SID, "serviceName": SNAME}])],
        pid="23ad930c-5061-4d8a-924c-30796f6d80d2",
        pname="omnia-api-staging",
    ),
)
write(
    "env_name_wrong.json",
    wrap([env_node(EID, "staging", [{"serviceId": SID, "serviceName": SNAME}])]),
)
write(
    "env_id_wrong.json",
    wrap([env_node("00000000-0000-0000-0000-000000000000", ENAME, [{"serviceId": SID, "serviceName": SNAME}])]),
)
write(
    "service_id_wrong.json",
    wrap([env_node(EID, ENAME, [{"serviceId": API_SID, "serviceName": SNAME}])]),
)
write(
    "service_name_wrong.json",
    wrap([env_node(EID, ENAME, [{"serviceId": SID, "serviceName": "MongoDB-mkOx"}])]),
)
write(
    "mkox_only.json",
    wrap([env_node(EID, ENAME, [{"serviceId": MKOX_SID, "serviceName": "MongoDB-mkOx"}])]),
)
write(
    "two_mongodb.json",
    wrap(
        [
            env_node(
                EID,
                ENAME,
                [
                    {"serviceId": SID, "serviceName": SNAME, "instanceId": "a"},
                    {"serviceId": "other-mongo", "serviceName": SNAME, "instanceId": "b"},
                ],
            )
        ]
    ),
)
# two production envs both with services
write(
    "two_production_envs.json",
    wrap(
        [
            env_node(EID, ENAME, [{"serviceId": SID, "serviceName": SNAME, "instanceId": "i1"}]),
            env_node(
                "eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee",
                ENAME,
                [{"serviceId": SID, "serviceName": SNAME, "instanceId": "i2"}],
            ),
        ]
    ),
)
# CRITICAL V4: production empty + production with Mongo
write(
    "two_production_one_empty.json",
    wrap(
        [
            {
                "node": {
                    "id": "ffffffff-ffff-ffff-ffff-ffffffffffff",
                    "name": ENAME,
                    "serviceInstances": {"edges": []},
                }
            },
            env_node(EID, ENAME, [{"serviceId": SID, "serviceName": SNAME, "instanceId": "i1"}]),
        ]
    ),
)
write(
    "production_empty_only.json",
    wrap(
        [
            {
                "node": {
                    "id": EID,
                    "name": ENAME,
                    "serviceInstances": {"edges": []},
                }
            }
        ]
    ),
)
write("no_service.json", wrap([env_node(EID, ENAME, [{"serviceId": "api", "serviceName": "omnia-api"}])]))
write("no_environment.json", {"id": PID, "name": PNAME, "environments": {"edges": []}})
write("missing_fields.json", {"id": PID})
write("incomplete.json", {"id": None, "name": PNAME})
write(
    "env_edges_wrong_type.json",
    {"id": PID, "name": PNAME, "environments": {"edges": "not-a-list"}},
)
write(
    "service_instances_missing.json",
    {
        "id": PID,
        "name": PNAME,
        "environments": {"edges": [{"node": {"id": EID, "name": ENAME}}]},
    },
)
write(
    "duplicate_env_id.json",
    wrap(
        [
            env_node(EID, ENAME, [{"serviceId": SID, "serviceName": SNAME, "instanceId": "a"}]),
            env_node(EID, "staging", [{"serviceId": "x", "serviceName": "omnia-api", "instanceId": "b"}]),
        ]
    ),
)
write(
    "unexpected_nested_types.json",
    {
        "id": PID,
        "name": PNAME,
        "environments": {
            "edges": [
                {
                    "node": {
                        "id": EID,
                        "name": ENAME,
                        "serviceInstances": {
                            "edges": [{"node": ["not", "an", "object"]}]
                        },
                    }
                }
            ]
        },
    },
)
(OUT / "malformed.json").write_text("{not-json\n", encoding="utf-8")
print("fixtures_ok", len(list(OUT.glob("*.json"))))
