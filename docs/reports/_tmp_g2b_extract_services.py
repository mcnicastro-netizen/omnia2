#!/usr/bin/env python3
import json
from pathlib import Path

d = json.loads(Path("/tmp/g2b-rail/status.json").read_text(encoding="utf-8"))
edges = d["environments"]["edges"][0]["node"]["serviceInstances"]["edges"]
for e in edges:
    n = e["node"]
    ad = (n.get("activeDeployments") or [None])[0]
    meta = (ad or {}).get("meta") or {}
    print("SERVICE:", n.get("serviceName"))
    print("  serviceId:", n.get("serviceId"))
    print("  instanceId:", n.get("id"))
    print("  activeDeploy:", (ad or {}).get("id"))
    print("  status:", (ad or {}).get("status"))
    print("  createdAt:", (ad or {}).get("createdAt"))
    print("  imageDigest:", meta.get("imageDigest"))
    print("  reason:", meta.get("reason"))
    print("  cliCaller:", meta.get("cliCaller"))
    print("  image:", meta.get("image") or (n.get("source") or {}).get("image"))
    print("  canRedeploy latest:", (n.get("latestDeployment") or {}).get("canRedeploy"))
    # commit-like keys
    for k in sorted(meta.keys()):
        if any(x in k.lower() for x in ("commit", "sha", "repo", "branch", "git")):
            print(f"  meta.{k}:", meta.get(k))
    print()
