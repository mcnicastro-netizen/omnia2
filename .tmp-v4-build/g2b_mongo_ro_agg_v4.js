// G2-B-MONGO-RO-AGG V4 aggregator — allowlist only, sequential, budgeted.
// NOT activated by runner V4 local path. Operational gate remains STOP.
// No find/document export. No mutations. EXACT_COUNT locked false.

const DB_NAME = "omnia";
const CLIENT_BUDGET_MS = 30000; // overall client-side wall budget for this script
const PER_CMD_MAX_TIME_MS = 5000; // server maxTimeMS where supported
const EXACT_COUNT = false; // LOCKED — do not flip without new auth + tests
Object.freeze && null; // marker for static check: EXACT_COUNT = false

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
Budget matrix (documented; Production NOT validated):
| op                 | server maxTimeMS      | client limit              | on timeout/error      | load note            |
| hello              | via runCommand maxTimeMS PER_CMD | wall CLIENT_BUDGET_MS | STOP/mark error       | low                  |
| buildInfo          | via runCommand maxTimeMS PER_CMD | wall CLIENT_BUDGET_MS | STOP/mark error       | low                  |
| db.stats           | via runCommand maxTimeMS PER_CMD | wall CLIENT_BUDGET_MS | STOP/mark error       | moderate metadata    |
| getCollectionNames | no native maxTimeMS; bounded by allowlist membership check only (names list, not scan docs) | wall | STOP | list names only |
| collStats          | runCommand maxTimeMS PER_CMD | wall | mark error, continue sequential until budget | metadata |
| getIndexes         | listIndexes maxTimeMS PER_CMD when supported | wall | mark error | metadata |
| countDocuments     | DISABLED (EXACT_COUNT=false locked) | n/a | n/a | not used |
*/

const started = Date.now();

function budgetExceeded() {
  return Date.now() - started > CLIENT_BUDGET_MS;
}

function stopBudget() {
  print(JSON.stringify({ ok: false, error: "CLIENT_BUDGET_EXCEEDED", budgetMs: CLIENT_BUDGET_MS }));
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
    return { error: "collstats_failed", countKind: "unavailable" };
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
    // Prefer listIndexes command with maxTimeMS; fallback getIndexes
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

if (EXACT_COUNT !== false) {
  print(JSON.stringify({ ok: false, error: "EXACT_COUNT_LOCK_VIOLATION" }));
  quit(1);
}

const d = db.getSiblingDB(DB_NAME);
const admin = db.getSiblingDB("admin");

const hello = runCmd(admin, { hello: 1 });
if (!hello || hello.ok !== 1) {
  print(JSON.stringify({ ok: false, error: "hello_failed" }));
  quit(1);
}
const build = runCmd(admin, { buildInfo: 1 });
if (!build || build.ok !== 1) {
  print(JSON.stringify({ ok: false, error: "buildinfo_failed" }));
  quit(1);
}
const dbStatsCmd = runCmd(d, { dbStats: 1, scale: 1 });
if (!dbStatsCmd || dbStatsCmd.ok !== 1) {
  print(JSON.stringify({ ok: false, error: "dbstats_failed" }));
  quit(1);
}

const existing = {};
try {
  if (budgetExceeded()) stopBudget();
  // list collection names only — no document reads
  d.getCollectionNames().forEach(function (n) {
    existing[n] = true;
  });
} catch (e) {
  print(JSON.stringify({ ok: false, error: "list_collections_failed" }));
  quit(1);
}

const results = [];
for (let i = 0; i < ALLOWLIST.length; i++) {
  if (budgetExceeded()) stopBudget();
  const name = ALLOWLIST[i];
  if (!existing[name]) {
    results.push({ collection: name, present: false });
    continue;
  }
  const row = { collection: name, present: true };
  row.stats = safeCollStats(d, name);
  row.exact = { countKind: "skipped_by_policy", count: null };
  row.indexes = safeIndexes(d, name);
  results.push(row);
}

print(
  JSON.stringify(
    {
      ok: true,
      policy: {
        allowlistOnly: true,
        exactCountLockedFalse: EXACT_COUNT === false,
        perCmdMaxTimeMS: PER_CMD_MAX_TIME_MS,
        clientBudgetMS: CLIENT_BUDGET_MS,
        sequential: true,
        noDocumentExport: true,
        productionLoadValidated: false,
      },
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
      elapsedMs: Date.now() - started,
    },
    null,
    2
  )
);
