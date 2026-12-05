#!/usr/bin/env python3
import json
from pathlib import Path

d = json.loads(Path("/tmp/g2b18-railway-identity/g2b18_identity_result.json").read_text(encoding="utf-8"))
for k in ("overall", "verdicts", "integrity", "auth_probe", "identity", "expected"):
    print("====", k)
    print(json.dumps(d[k], indent=2))
print("==== commands")
for c in d["commands"]:
    print(c["name"], "rc=", c["rc"], "argv=", c["argv"])
print("mongo_ops", d.get("mongo_ops"))
print("railway_connect_mongo", d.get("railway_connect_mongo"))
print("mongosh", d.get("mongosh"))
# ensure no secrets in file
text = Path("/tmp/g2b18-railway-identity/g2b18_identity_result.json").read_text(encoding="utf-8")
for needle in ("mongodb://", "RAILWAY_TOKEN=", "Bearer ", "password="):
    print("leak_check", needle, needle.lower() in text.lower())
