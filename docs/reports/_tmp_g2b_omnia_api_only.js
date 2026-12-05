/* G2-B-RAIL-RO local extract: ONLY serviceName === "omnia-api" from /tmp/g2b-rail/status.json */
/* No network. No Railway. No Mongo. No variables/secrets. */
const fs = require("fs");
const d = JSON.parse(fs.readFileSync("/tmp/g2b-rail/status.json", "utf8"));
const envEdges = (d.environments && d.environments.edges) || [];
if (!Array.isArray(envEdges) || envEdges.length < 1 || !envEdges[0] || !envEdges[0].node) {
  console.log("STOP: environments non isolabile");
  process.exit(3);
}
const edges =
  (envEdges[0].node.serviceInstances && envEdges[0].node.serviceInstances.edges) || null;
if (!Array.isArray(edges)) {
  console.log("STOP: struttura serviceInstances non isolabile");
  process.exit(3);
}
const hits = edges.map((e) => e && e.node).filter((n) => n && n.serviceName === "omnia-api");
if (hits.length !== 1) {
  console.log("STOP: omnia-api non isolabile con certezza, count=" + hits.length);
  process.exit(4);
}
const n = hits[0];
const ad = (n.activeDeployments || [])[0] || {};
const meta = ad.meta || {};
const gitKeys = Object.keys(meta).filter((k) => /commit|sha|repo|branch|git/i.test(k));
const out = {
  serviceName: n.serviceName,
  serviceId: n.serviceId,
  activeDeploy: {
    id: ad.id || null,
    status: ad.status || null,
    createdAt: ad.createdAt || null,
  },
  meta: {
    imageDigest: meta.imageDigest || null,
    reason: meta.reason || null,
    cliCaller: meta.cliCaller || null,
  },
};
for (const k of gitKeys) {
  out.meta[k] = meta[k];
}
const text = JSON.stringify(out, null, 2);
console.log(text);
fs.writeFileSync("/tmp/g2b-rail/omnia-api-only.json", text);
console.log("WROTE:/tmp/g2b-rail/omnia-api-only.json");
