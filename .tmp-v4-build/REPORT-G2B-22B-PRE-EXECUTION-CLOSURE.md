# REPORT — G2B-22B Pre-Execution Closure

Data: 2026-12-05  
Mandato: chiusura pre-esecuzione · allineamento metodo · comando PowerShell · **nessuna acquisizione**  
Baseline report G2B-22A: `fc6ce606ea5794d2e2f8d861da8f45241454a23f52662498b2fbd5ba06005ec1`

Verdetto pre-esecuzione: **NON PRONTO ALL’ESECUZIONE** finché non è chiusa la difformità `$collStats`  
Autorizzazione Founder G2B-22 (Production): **RICEVUTA · NON CONSUMATA**  
Autorizzazione implementazione codice `$collStats`: **NON ANCORA CONCESSA** (richiesta sotto)

---

## 1. Difformità `$collStats` vs comando `collStats`

### Evidenza nel codice attuale

File: `_g2b22_agg_ro.js` (SHA `7c8fb27d…`)

```javascript
function safeCollStats(d, name) {
  ...
  const s = runCmd(d, { collStats: name });  // ← comando collStats, NON stage $collStats
  ...
  return {
    countKind: "estimate_collstats",
    count: s.count,
    size: s.size,
    storageSize: s.storageSize,
    nindexes: s.nindexes,
    totalIndexSize: s.totalIndexSize,
  };
}
```

`listIndexes` è già conforme (`runCommand({ listIndexes: name })`, nessun `getIndexes`).

### Stato

| Voce | Stato |
|------|--------|
| Difformità rispetto al piano G2B-22 | **CONFERMATA** |
| Modifica applicata in G2B-22B | **NO** (attende auth implementazione) |
| Blocco esecuzione Production | **SÌ** |

### Correzione minima proposta (NON ESEGUITA)

**File 1 — `_g2b22_agg_ro.js`**  
Sostituire il corpo di `safeCollStats` con aggregazione `$collStats` via `runCommand` (evita `.aggregate(` vietato dal policy checker V5.1.8):

```javascript
function safeCollStats(d, name) {
  if (budgetExceeded()) stopBudget();
  const s = runCmd(d, {
    aggregate: name,
    pipeline: [{ $collStats: { storageStats: {} } }],
    cursor: {},
  });
  const batch =
    s && s.cursor && s.cursor.firstBatch && s.cursor.firstBatch[0]
      ? s.cursor.firstBatch[0]
      : null;
  const st = batch && batch.storageStats ? batch.storageStats : null;
  if (!s || s.ok !== 1 || !st) {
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
    countKind: "estimate_dollar_collstats",
    count: st.count,
    size: st.size,
    storageSize: st.storageSize,
    nindexes: st.nindexes,
    totalIndexSize: st.totalIndexSize,
  };
}
```

Aggiornare il commento budget matrix: `collStats` → `$collStats` (aggregation stage).

**File 2 — `_g2b22_acquire_once.py`**  
- Ricalcolare e aggiornare `EXPECT["agg"]` al nuovo SHA di `_g2b22_agg_ro.js`  
- Allineare la riga allowlist: form = `runCommand({aggregate, pipeline:[{$collStats:{storageStats:{}}}]})`

**Non toccare:** V5.1.4, V5.1.8, launcher/diag G2B-21.

### Autorizzazione ancora necessaria

```
OMNIA — AUTORIZZAZIONE ESPLICITA ALL'IMPLEMENTAZIONE — G2B-22B — ALLINEAMENTO safeCollStats A STAGE $collStats NEL SOLO FILE _g2b22_agg_ro.js (+ pin SHA in _g2b22_acquire_once.py) — NESSUNA ESECUZIONE PRODUCTION
```

Dopo tale auth: implementare → hash → poi GO esecuzione con auth G2B-22 già concessa.

---

## 2. Gate di autorizzazione (verifica statica)

### Bootstrap `_g2b22_bootstrap_run.py` (`b52969bb…`)

| Condizione | Effetto | Connessioni |
|------------|---------|-------------|
| `G2B22A_STATIC_ACCEPTANCE=1` | exit **90** (prima di ogni altra logica) | nessuna |
| `G2B22_EXECUTE` ≠ `1` | exit **91** | nessuna |
| Entrambi assenti / solo ALLOW | non parte (manca EXECUTE) | nessuna |
| `G2B22_EXECUTE=1` | arma ALLOW + formula G2B-22 + chiama acquire | solo dopo |

### Acquire `require_auth()` (`e847135d…`)

Ordine fail-closed:

1. `G2B22A_STATIC_ACCEPTANCE=1` → STOP  
2. `G2B22_EXECUTE≠1` → STOP  
3. `G2B22_ALLOW_ACQUIRE≠1` → STOP  
4. `G2B22_LIVE_AUTH` ≠ formula Founder G2B-22 esatta → STOP  

Modalità statica **non** può raggiungere Railway/mongosh: i gate precedono identity/tunnel.

Formula attesa (letterale nello script):

> OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-22 — ACQUISIZIONE CONTROLLATA DI SOLE AGGREGAZIONI READ-ONLY SU MONGODB RAILWAY PRODUCTION — DATABASE omnia — SOLO CONTEGGI, INDICI E METADATI — NESSUNA LETTURA DOCUMENTI, NESSUNA SCRITTURA, NESSUN DUMP/RESTORE, NESSUNA MODIFICA O DEPLOY

Bootstrap, se lanciato con EXECUTE=1, imposta da sé ALLOW + AUTH + EXECUTE nell’env del figlio (non richiede export manuale di AUTH).

---

## 3. Comando definitivo (Windows PowerShell → WSL)

**Non eseguire finché `$collStats` non è implementato e ri-hashato.**

Copia-incolla PowerShell (variabili impostate **dentro** WSL; evita mix `$env:` + path Linux):

```powershell
wsl.exe -e bash -lc 'export G2B22_EXECUTE=1; python3 /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_g2b22_bootstrap_run.py; echo EXIT:$?'
```

Verifica statica del comando:

| Check | Esito |
|-------|--------|
| Un solo bootstrap | sì |
| Nessun retry/fallback nel comando | sì |
| Non tocca artefatti G2B-21 | sì |
| Gate Founder via bootstrap (`EXECUTE=1` + AUTH interna) | sì |
| Non imposta `G2B22A_STATIC_ACCEPTANCE` | sì |
| Sintassi PowerShell → `wsl -e bash -lc '…'` | sì |

SHA bootstrap da verificare prima del run: `b52969bbce930f041702cba7c640f26793cfafc610930a7dc897e954654984da`  
(dopo patch `$collStats` cambieranno solo SHA di `_g2b22_agg_ro.js` e `_g2b22_acquire_once.py`)

---

## 4. Preparazione operativa (conferma statica)

| Elemento | Stato codice attuale |
|----------|----------------------|
| Target omnia-api / production / MongoDB / omnia | pin hardcoded + verify identity |
| Un solo tunnel `--tunnel-only -P 27118` | sì · attempts=1 · no retry |
| Una sola sessione mongosh | sì · `mongosh_identity_and_load_agg_ONCE` |
| Allowlist | hello, buildInfo, dbStats, getCollectionNames, **collStats cmd (da sostituire)**, listIndexes |
| Cleanup `killpg` + porta libera | sì |
| Redazione URI/segreti | sì · DENY + `[REDACTED_URI]` |
| Output `g2b22_result.json` + report G2B-22 | previsti in acquire / post-run |
| Artefatti G2B-21 invariati | sì (SHA launcher/diag sotto) |

### Allowlist target post-patch (prevista)

1. `$collStats` via `aggregate`+`pipeline` (conteggi/storage)  
2. `listIndexes`  
3. Metadati stretti: hello, buildInfo, dbStats, getCollectionNames, identity `getName()`

Nessun find / dump / write.

---

## 5. Hash artefatti (osservati ora)

| Artefatto | SHA-256 |
|-----------|---------|
| `_g2b22_bootstrap_run.py` | `b52969bbce930f041702cba7c640f26793cfafc610930a7dc897e954654984da` |
| `_g2b22_acquire_once.py` | `e847135d0771fdebea4afd0154b136f0e1d5fca8bd87776ddef77939196bba51` |
| `_g2b22_agg_ro.js` | `7c8fb27d39aada9d661077d8bc351cd9b5db37cdf2f300d234b272fc54c6d9b9` |
| `_g2b22_run_once.sh` | `114540e6cb58386b984eff6bbc2ef660c3098a2ae6e8d38f1440ea8184999c24` |
| `_g2b21e_launcher_lf.sh` | `69b0823a791e6adf036765f3114014387adf910a1541e722c6cce06efe4c0223` |
| `_g2b21_remote_tunnel_diag.py` | `447e50ac6e28b27a726ac408dfc7491952d444b2a83223ecd0ca4f14115b9fb8` |
| `g2b_mongo_ro_agg_v5_1_4.js` | `02e0680279ec12ae4cddd3abe66786811e05861c490dddc068f73874a5dccb8f` |

---

## 6. Matrice controlli G2B-22B

| ID | Controllo | Esito |
|----|-----------|--------|
| B1 | Difformità `$collStats` individuata | **PASS** (trovata) |
| B2 | Difformità risolta nel codice | **BLOCKED** (attende auth implementazione) |
| B3 | Gate STATIC / EXECUTE / AUTH | **PASS** |
| B4 | Comando PowerShell corretto predisposto | **PASS** |
| B5 | Prep operativa (tunnel/sessione/cleanup/redact) | **PASS** (statica) |
| B6 | Esecuzione Production | **NON ESEGUITA** |
| B7 | Auth G2B-22 consumata | **NO** |

---

## 7. Decisioni e prossimi passi

1. **Ora:** Founder concede auth implementazione G2B-22B (`$collStats`) oppure decide di accettare eccezione sul comando `collStats` (sconsigliato dal tuo vincolo).  
2. **Poi:** Cursor applica solo la patch minima → nuovi SHA → conferma statica breve.  
3. **Infine:** Founder lancia il comando PowerShell §3 (consuma G2B-22) → acquisizione reale.

---

## 8. STOP

Nessun bootstrap. Nessun tunnel. Nessun Railway/SSH/MongoDB.  
Nessuna modifica a `_g2b22_agg_ro.js` in questo STEP.  
Auth G2B-22 Production: **ancora valida, non consumata**.

---

## 9. SHA-256 di questo report

SHA-256 del contenuto report **esclusa** la riga hash di §9 (LF): `REPORT_BODY_SHA_PLACEHOLDER`  
(usare `_g2b22a_hash_print_only.py` adattato, o equivalente print-only, in STEP successivo se richiesto)
