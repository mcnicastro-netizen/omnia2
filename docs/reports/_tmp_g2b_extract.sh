#!/usr/bin/env bash
set -euo pipefail
R=/home/omnia/.local/share/fnm/node-versions/v26.14.0/installation/lib/node_modules/@railway/cli/bin/railway
OUT=/tmp/g2b-rail
mkdir -p "$OUT"

# Extract key lines from status (already acquired)
grep -nE 'serviceName|serviceId|imageDigest|cliCaller|"reason"|a6ad51cf|01aebb09|e3b17942|"omnia-api"|commitHash|commitMessage|branch|repo' \
  "$OUT/status.json" | head -200 > "$OUT/status-keys.txt"
echo "=== STATUS KEYS ==="
cat "$OUT/status-keys.txt"

# GraphQL deployments for API service — resolve serviceId from status via python one-file already trusted path: node
NODE=/home/omnia/.local/share/fnm/node-versions/v26.14.0/installation/bin/node
"$NODE" -e '
const fs=require("fs");
const d=JSON.parse(fs.readFileSync("/tmp/g2b-rail/status.json","utf8"));
const edges=d.environments.edges[0].node.serviceInstances.edges;
for (const e of edges){
  const n=e.node;
  const ad=(n.activeDeployments||[])[0]||{};
  const meta=ad.meta||{};
  console.log([
    n.serviceName,
    n.serviceId,
    ad.id||"",
    ad.status||"",
    ad.createdAt||"",
    meta.imageDigest||"",
    meta.reason||"",
    meta.cliCaller||"",
    Object.keys(meta).filter(k=>/commit|sha|repo|branch|git/i.test(k)).map(k=>k+"="+meta[k]).join(";")
  ].join("\t"));
}
' > "$OUT/services.tsv"
echo "=== SERVICES ==="
cat "$OUT/services.tsv"
