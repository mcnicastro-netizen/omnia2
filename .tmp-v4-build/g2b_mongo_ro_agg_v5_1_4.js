// G2-B-MONGO-RO-AGG V5.1.4 aggregator — allowlist only, sequential, budgeted.
// Wired for package G2B-13. Operational acquisition NOT executed in G2B-13.
// No find/document export. No mutations. EXACT_COUNT locked false.
// DB target locked to "omnia". Partial errors => acquisitionComplete=false.

const DB_NAME = "omnia";
const CLIENT_BUDGET_MS = 30000;
const PER_CMD_MAX_TIME_MS = 5000;
const EXACT_COUNT = false; // LOCKED — do not flip without new auth + tests

// Logical focus labels (Founder brief) → physical collection names (SoT AUTH / runner V4).
// Do not invent alternate physical names; absence => present:false / STOP on complete claim.
const DOMAIN_FOCUS = Object.freeze({
  users: Object.freeze(["users"]),
  membership: Object.freeze(["memberships"]),
  CommercialCustomer: Object.freeze(["commercial_customers"]),
  wallet: Object.freeze([
    "credit_wallets",
    "credit_ledger",
    "cc_credit_wallets",
    "cc_credit_ledger",
    "credit_lots",
    "credit_allocations",
  ]),
  billing: Object.freeze([
    "subscriptions",
    "invoices",
    "payment_transactions",
    "plan_catalog_versions",
  ]),
  listing: Object.freeze(["properties", "listing_inquiries"]),
  trattative: Object.freeze(["client_requests", "deals"]),
  visite: Object.freeze(["mls_visits"]),
});

const ALLOWLIST = Object.freeze([
  "users",
  "memberships",
  "agencies",
  "commercial_customers",
  "credit_wallets",
  "credit_ledger",
  "cc_credit_wallets",
  "cc_credit_ledger",
  "credit_lots",
  "credit_allocations",
  "subscriptions",
  "invoices",
  "payment_transactions",
  "plan_catalog_versions",
  "properties",
  "clients",
  "client_requests",
  "deals",
  "mls_visits",
  "mls_chat_threads",
  "mls_chat_messages",
  "publishing_catalog",
  "security_events",
  "refresh_tokens",
  "activities",
  "leads",
  "listing_inquiries",
  "b2c_purchases",
  "notifications",
]);

/*
Budget matrix (documented; Production NOT validated in G2B-13):
| op                 | server maxTimeMS             | client limit       | on timeout/error                         |
| hello / buildInfo  | PER_CMD via runCommand       | CLIENT_BUDGET_MS   | STOP                                     |
| dbStats            | PER_CMD                      | wall               | STOP                                     |
| getCollectionNames | no native; names only        | wall               | STOP                                     |
| collStats          | PER_CMD                      | wall               | mark error; acquisitionComplete=false    |
| listIndexes        | PER_CMD when supported       | wall               | mark error; acquisitionComplete=false    |
| countDocuments     | DISABLED (EXACT_COUNT=false) | n/a                | n/a                                      |
*/

const started = Date.now();

function budgetExceeded() {
  return Date.now() - started > CLIENT_BUDGET_MS;
}

function stopBudget() {
  print(
    JSON.stringify({
      ok: false,
      acquisitionComplete: false,
      error: "CLIENT_BUDGET_EXCEEDED",
      budgetMs: CLIENT_BUDGET_MS,
      db: DB_NAME,
    })
  );
  quit(1);
}

function runCmd(dbRef, cmd) {
  if (budgetExceeded()) stopBudget();
  const payload = Object.assign({}, cmd, { maxTimeMS: PER_CMD_MAX_TIME_MS });
  try {
    return dbRef.runCommand(payload);
  } catch (e) {
    return { ok: 0, error: "cmd_failed_or_timeout" };
  }
}

function safeCollStats(d, name) {
  if (budgetExceeded()) stopBudget();
  const s = runCmd(d, { collStats: name });
  if (!s || s.ok !== 1) {
    return {
      error: "collstats_failed",
      countKind: "unavailable",
      count: null,
      size: null,
      storageSize: null,
      nindexes: null,
      totalIndexSize: null,
    };
  }
  return {
    countKind: "estimate_collstats",
    count: s.count,
    size: s.size,
    storageSize: s.storageSize,
    nindexes: s.nindexes,
    totalIndexSize: s.totalIndexSize,
  };
}

function safeIndexes(d, name) {
  if (budgetExceeded()) stopBudget();
  try {
    const li = runCmd(d, { listIndexes: name });
    if (li && li.ok === 1 && li.cursor && li.cursor.firstBatch) {
      return li.cursor.firstBatch.map(function (ix) {
        return { name: ix.name, key: ix.key, unique: !!ix.unique, sparse: !!ix.sparse };
      });
    }
  } catch (e1) {}
  try {
    return d
      .getCollection(name)
      .getIndexes()
      .map(function (ix) {
        return { name: ix.name, key: ix.key, unique: !!ix.unique, sparse: !!ix.sparse };
      });
  } catch (e) {
    return { error: "getindexes_failed" };
  }
}

function domainForCollection(name) {
  const hits = [];
  const keys = Object.keys(DOMAIN_FOCUS);
  for (let i = 0; i < keys.length; i++) {
    const k = keys[i];
    if (DOMAIN_FOCUS[k].indexOf(name) !== -1) hits.push(k);
  }
  return hits;
}

if (EXACT_COUNT !== false) {
  print(JSON.stringify({ ok: false, acquisitionComplete: false, error: "EXACT_COUNT_LOCK_VIOLATION" }));
  quit(1);
}

if (DB_NAME !== "omnia") {
  print(JSON.stringify({ ok: false, acquisitionComplete: false, error: "DB_NAME_LOCK_VIOLATION", db: DB_NAME }));
  quit(1);
}

const d = db.getSiblingDB(DB_NAME);
const admin = db.getSiblingDB("admin");

const hello = runCmd(admin, { hello: 1 });
if (!hello || hello.ok !== 1) {
  print(JSON.stringify({ ok: false, acquisitionComplete: false, error: "hello_failed", db: DB_NAME }));
  quit(1);
}
const build = runCmd(admin, { buildInfo: 1 });
if (!build || build.ok !== 1) {
  print(JSON.stringify({ ok: false, acquisitionComplete: false, error: "buildinfo_failed", db: DB_NAME }));
  quit(1);
}
const dbStatsCmd = runCmd(d, { dbStats: 1, scale: 1 });
if (!dbStatsCmd || dbStatsCmd.ok !== 1) {
  print(JSON.stringify({ ok: false, acquisitionComplete: false, error: "dbstats_failed", db: DB_NAME }));
  quit(1);
}

const existing = {};
try {
  if (budgetExceeded()) stopBudget();
  d.getCollectionNames().forEach(function (n) {
    existing[n] = true;
  });
} catch (e) {
  print(JSON.stringify({ ok: false, acquisitionComplete: false, error: "list_collections_failed", db: DB_NAME }));
  quit(1);
}

const results = [];
const partialErrors = [];
let missingAllowlist = 0;

for (let i = 0; i < ALLOWLIST.length; i++) {
  if (budgetExceeded()) stopBudget();
  const name = ALLOWLIST[i];
  if (!existing[name]) {
    missingAllowlist += 1;
    results.push({
      collection: name,
      present: false,
      domainFocus: domainForCollection(name),
    });
    continue;
  }
  const row = {
    collection: name,
    present: true,
    domainFocus: domainForCollection(name),
  };
  row.stats = safeCollStats(d, name);
  row.exact = { countKind: "skipped_by_policy", count: null };
  row.indexes = safeIndexes(d, name);
  if (row.stats && row.stats.error) {
    partialErrors.push({ collection: name, kind: "collstats", error: row.stats.error });
  }
  if (row.indexes && row.indexes.error) {
    partialErrors.push({ collection: name, kind: "indexes", error: row.indexes.error });
  }
  results.push(row);
}

// Focus completeness: every physical name under DOMAIN_FOCUS must be present
// and free of partial errors to claim acquisitionComplete.
const focusMissing = [];
const focusError = [];
const focusKeys = Object.keys(DOMAIN_FOCUS);
for (let fi = 0; fi < focusKeys.length; fi++) {
  const label = focusKeys[fi];
  const names = DOMAIN_FOCUS[label];
  for (let ni = 0; ni < names.length; ni++) {
    const cn = names[ni];
    if (!existing[cn]) {
      focusMissing.push({ domain: label, collection: cn });
      continue;
    }
    for (let ri = 0; ri < results.length; ri++) {
      const r = results[ri];
      if (r.collection !== cn) continue;
      if (r.stats && r.stats.error) focusError.push({ domain: label, collection: cn, kind: "collstats" });
      if (r.indexes && r.indexes.error) focusError.push({ domain: label, collection: cn, kind: "indexes" });
    }
  }
}

const acquisitionComplete =
  partialErrors.length === 0 && focusMissing.length === 0 && focusError.length === 0;

print(
  JSON.stringify(
    {
      ok: true,
      acquisitionComplete: acquisitionComplete,
      policy: {
        allowlistOnly: true,
        exactCountLockedFalse: EXACT_COUNT === false,
        dbNameLocked: DB_NAME,
        perCmdMaxTimeMS: PER_CMD_MAX_TIME_MS,
        clientBudgetMS: CLIENT_BUDGET_MS,
        sequential: true,
        noDocumentExport: true,
        productionLoadValidated: false,
        partialNeverMeansComplete: true,
      },
      domainFocus: DOMAIN_FOCUS,
      mongo: {
        version: build.version,
        setName: hello.setName === undefined ? null : hello.setName,
        isWritablePrimary: hello.isWritablePrimary,
      },
      db: DB_NAME,
      dbStats: {
        collections: dbStatsCmd.collections,
        objects: dbStatsCmd.objects,
        dataSize: dbStatsCmd.dataSize,
        storageSize: dbStatsCmd.storageSize,
        indexes: dbStatsCmd.indexes,
        indexSize: dbStatsCmd.indexSize,
      },
      collections: results,
      completeness: {
        missingAllowlistCount: missingAllowlist,
        focusMissing: focusMissing,
        focusError: focusError,
        partialErrors: partialErrors,
      },
      elapsedMs: Date.now() - started,
    },
    null,
    2
  )
);
