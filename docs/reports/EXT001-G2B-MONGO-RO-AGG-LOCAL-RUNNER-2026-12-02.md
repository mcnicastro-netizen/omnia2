# EXT-001 G2-B-MONGO-RO-AGG — Local runner v2 (prep only)

**Data:** 2026-12-02 Europe/Rome  
**Auth:** `OMNIA — AUTORIZZAZIONE ESPLICITA G2-B-MONGO-RO-AGG — LOCAL RUNNER`  
**Verdetto:** **PASS** (preparazione locale)  
**Operativo production:** **NON ESEGUITO** · **NON AUTORIZZATO** in questo mandato

---

## 1. Ambito

| Voce | Stato |
|------|-------|
| Nuovo runner | `/tmp/g2b_mongo_ro_run_v2.sh` (**creato**) |
| Script originale | `/tmp/g2b_mongo_ro_run.sh` (**non modificato**) |
| `g2b_mongo_ro_agg.js` | **conservato** invariato |
| Railway / tunnel / Mongo dati | **nessun** accesso |
| Toshiba | **non** toccato |
| Commit / push | **no** |

---

## 2. Artefatti creati in `/tmp`

| Path | Ruolo |
|------|--------|
| `g2b_mongo_ro_run_v2.sh` | Runner locale-safe; operational stubbed |
| `g2b_mongo_ro_identity_assert.py` | Assert project/env/service da status JSON |
| `g2b_mongo_ro_scrub.py` | Deny-list scrubber log |
| `g2b_mongo_ro_stdin_probe.js` | Probe stdin/load senza DB |
| `g2b_mongo_ro_local_tests.sh` | Suite test locali |
| `g2b-mongo-fixtures/status_*.json` | Fixture identity (ok / mkox_only / ambiguous / wrong_project) |
| `g2b-mongo-v2/` | Output test (mode 700) |

---

## 3. Tre punti tecnici — risoluzione

### 3.1 Compatibilità stdin / mongosh

**Dimostrata in locale** con `mongosh --nodb`:

1. `--file` sul probe → marker `G2B_STDIN_PROBE_OK`  
2. `printf 'load("…")\n' | mongosh --nodb` → stesso marker  

Path operativo futuro (non eseguito): `railway connect MongoDB …` alimentato via **stdin load(agg.js)**, senza costruire URI in argv del runner.

### 3.2 Log sicuri

- Nessun `tunnel.log` / `mongosh.url` nel v2.  
- Scrubber deny-list: URI Mongo, user:pass@, password/token/secret, `MONGO_URL`.  
- Linee non sicure → `[REDACTED_LINE]` (drop contenuto).  
- Self-test nel preflight runner.

### 3.3 Identità target

Assert obbligatori su fixture/status JSON:

- project id `1b31e62e-…`  
- project name `omnia-api`  
- env `production`  
- **esattamente 1** `serviceName == MongoDB`  
- `MongoDB-mkOx` può coesistere ma **non** è selezionabile  
- STOP se ambiguo / assente / progetto errato (es. staging)

---

## 4. Matrice test-evidenza-verdetto

| Controllo | Evidenza | Verdetto |
|-----------|----------|----------|
| `bash -n` run_v2 | exit 0 | **PASS** |
| `bash -n` local_tests | exit 0 | **PASS** |
| Identity ok fixture | assert exit 0 | **PASS** |
| Identity mkox_only | reject | **PASS** |
| Identity ambiguous (2× MongoDB) | reject | **PASS** |
| Identity wrong project (staging id) | reject | **PASS** |
| Scrub URI/password | no leak in output | **PASS** |
| Kill processo innocuo (`sleep`) | terminato | **PASS** |
| Runner local + ok fixture | `LOCAL_PASS` | **PASS** |
| Runner local + mkox_only | STOP | **PASS** |
| Operational senza token | STOP | **PASS** |
| Operational con token stub | STOP (no remote) | **PASS** |
| Old runner preservato | file presente | **PASS** |
| agg.js preservato | file presente | **PASS** |
| Suite aggregata | **16 PASS / 0 FAIL** | **PASS** |
| Accesso Railway/Mongo dati | non invocato | **PASS** (assenza) |

---

## 5. Comportamento operational (futuro)

Anche con `G2B_MODE=operational` e token placeholder, il v2 esegue **`operational_blocked`** → STOP.  
Nessun `railway status/connect` è presente come comando attivo nel path eseguibile corrente.

Sblocco remoto richiederà: (1) firma operativa Founder distinta; (2) implementazione connect dietro gate; (3) identity da status **già** assertabile.

---

## 6. Attestazioni

- File originali `/tmp/g2b_mongo_ro_run.sh` e `g2b_mongo_ro_agg.js` **non** sovrascritti.  
- Nessun accesso Railway (neppure RO).  
- Nessun tunnel.  
- Nessuna query Mongo su dati.  
- Nessuna lettura/stampa credenziali reali.  
- Nessun commit/push/deploy.  
- HOLD commerciale invariato.

---

## 7. Prossimo passo (non eseguito)

Firma separata **G2-B-MONGO-RO-AGG operativa** per aggregati production, solo dopo review Founder di questo runner.
