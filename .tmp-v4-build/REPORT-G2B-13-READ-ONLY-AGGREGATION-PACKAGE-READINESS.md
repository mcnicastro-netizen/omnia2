# REPORT — G2B-13 Read-Only Aggregation Package Readiness

Data: 2026-12-04  
Autorizzazione: **STEP G2B-13 — READ-ONLY AGGREGATION PACKAGE FINALIZATION**  
Verdetto step: **PASS CON LIMITAZIONI**  
Acquisizione Production: **NON ESEGUITA** · **NON AUTORIZZATA** in questo step

---

## 1. Baseline e stato di partenza

| Evidenza | SHA-256 | Stato |
|----------|---------|-------|
| REPORT V5.1.4 probe (PASS) | `2618724bb5e8d54ff251a46d8408b361463df09e7a96b1a65ca51afbfb240539` | invariato |
| REPORT V5.1.3 probe (FAIL) | `77e9d896a36af8924a5368118ff020d1f82b949132fbb5ecefa470226579c972` | invariato |
| REPORT V5.1.2 probe (FAIL) | `b342a83dc233a81f8cc7a1ed13d5bedee0f76b3dff7c38382e860ba900feab2e` | invariato |
| Scrub V5.1.4 | `ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced` | riusato, non modificato |
| Probe JS V5.1.4 | `2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d` | riusato, non modificato |
| Meta I/O V5.1.4 | `dbb56219e21b41065539f90f2a7147c820a462122c9a4d08f12a04fed4d8b64f` | riusato, non modificato |
| Telemetry V5.1.4 | `4ecc9d7d6dd3f0586dc48b61fa3e6f16b9882939ba3d82457bb14cee2af9485f` | riusato, non modificato |

Baseline funzionale confermata dai report G2B-11 / G2B-12:

- exit 0 ∧ marker `G2B_STDIN_PROBE_OK` in stdout scrubbed ∧ `PROBE_DEBUG_PASS`
- zero retry sulla probe V5.1.4
- gate invariato (nessun successo alternativo)

Report originari G2-B-MONGO-RO-AGG usati come mappa:

- `docs/reports/EXT001-G2B-MONGO-RO-AGG-LOCAL-RUNNER-2026-12-02.md` (runner v2)
- `docs/reports/EXT001-G2B-MONGO-RO-AGG-REMEDIATION-V3-2026-12-03.md` (V3)
- artefatti V4 in `/tmp` + staging `.tmp-v4-build/` (`g2b_mongo_ro_run_v4.sh`, `g2b_mongo_ro_agg_v4.js`)
- `docs/ops/FOUNDER-AUTH-REQUEST-EXT001-G2B-MONGO-RO-AGG.md` (perimetro dati / nomi fisici)

---

## 2. Mappa del flusso effettivo

Flusso **identificato** (non inventato) e portato a V5.1.4:

```text
runner (/tmp/g2b_mongo_ro_run_v5_1_4.sh)
  → preflight + pin hash scrub/probe V5.1.4
  → scrub self-test (sanitize, no raw persist)
  → probe gate (package: sintetico con framing "> " ; local mongosh: NON armato in G2B-13)
  → identity assert (fixture status JSON → MongoDB service, non mkOx)
  → static check agg (forbid write/find/docs)
  → [FUTURO, non armato] connect Production → mongosh load(agg)
       → DB omnia locked
       → allowlist collections
       → collStats / listIndexes (no documents)
       → scrub output
       → JSON aggregato con acquisitionComplete fail-closed
       → report
```

Gap pre-G2B-13 (chiuso in questo step): il runner aggregato reale era ancora **V4** (`scrub_v4` + `probe_v4`), disallineato dalla probe V5.1.4 validata.

---

## 3. Matrice componente / versione / hash / utilizzo

| Componente | Path | SHA-256 | Utilizzo G2B-13 |
|------------|------|---------|-----------------|
| Runner pacchetto | `/tmp/g2b_mongo_ro_run_v5_1_4.sh` | `a512078682267ee463272425398280fe7dc6a00f6c549b2e1b576e019cfdc8fd` | effettivo |
| Aggregatore | `/tmp/g2b_mongo_ro_agg_v5_1_4.js` | `02e0680279ec12ae4cddd3abe66786811e05861c490dddc068f73874a5dccb8f` | effettivo (static + futuro load) |
| Static check | `/tmp/g2b_mongo_ro_agg_static_check_v5_1_4.py` | `45d1585eb6f1e7fab0a9b1b747374067abc4affa245294a2434c476288b0b55a` | effettivo |
| Suite isolata | `/tmp/g2b_mongo_ro_package_validate_g2b13.py` | `5d4dd0f812072c70a22fd1148b02f2712213c0a8eba045893fe9cfe5a9434a80` | effettivo |
| Scrub V5.1.4 | `/tmp/g2b_mongo_ro_scrub_v5_1_4.py` | `ebd61f36…` | effettivo (pin hash) |
| Probe JS V5.1.4 | `/tmp/g2b_mongo_ro_stdin_probe_v5_1_4.js` | `2fc7023d…` | effettivo (pin hash) |
| Identity V4 | `/tmp/g2b_mongo_ro_identity_assert_v4.py` | `f4150ab48d933bb1463e37c7386d979fb7d34a977bd5ad96a1f2a1cc3ad5ab0b` | riusato (perimetro Railway) |
| Runner V4 (storico) | `/tmp/g2b_mongo_ro_run_v4.sh` | invariato | **non** usato dal pacchetto V5.1.4 |
| Agg V4 (storico) | `/tmp/g2b_mongo_ro_agg_v4.js` | invariato | **non** usato |

OUT package: `/tmp/g2b-mongo-v5-1-4-pkg` (separato da OUT probe `/tmp/g2b-mongo-v5-1-4`).

---

## 4. Difetti individuati e correzioni applicate

| Difetto | Correzione |
|---------|------------|
| Runner aggregato V4 dipendeva da scrub/probe V4 | Nuovo runner V5.1.4 con path + pin hash scrub/probe V5.1.4 |
| Nessun flag di completezza aggregata | `acquisitionComplete` + `completeness.*` fail-closed in agg |
| Mapping logico→fisico non esplicitato nell’agg | `DOMAIN_FOCUS` congelato (SoT auth request) |
| DB target non difeso strutturalmente | `DB_NAME="omnia"` + guard `DB_NAME_LOCK_VIOLATION` + static check |
| Static check V4 incompleto su mutazioni indici/DB | Esteso: createIndexes/dropIndexes/reIndex/collMod/dropDatabase/mapReduce |
| Modalità local invocava mongosh | In G2B-13: `package` (sintetico) default; `local` → `STOP:LOCAL_MONGOSH_NOT_ARMED` |
| Operational poteva essere confuso con “pronto a connettere” | Resta `STOP:OPERATIONAL_BLOCKED`; meta `operational_armed=no` |

Nessuna modifica a report storici, helper V5.1.4 installati, runner/agg V4.

---

## 5. Matrice test / evidenza / verdetto

Suite: `python3 /tmp/g2b_mongo_ro_package_validate_g2b13.py`  
Risultato: **61 PASS / 0 FAIL / exit 0**  
Transcript: `/tmp/g2b-mongo-v5-1-4-pkg/g2b13_suite_results.tsv`

| Area | Esempi controllo | Verdetto |
|------|------------------|----------|
| Integrità V5.1.4 + storici | hash scrub/meta/tele/probe + hist 5.1.2/3/4 | PASS |
| Wiring runner | scrub/probe V5.1.4 default; no railway cmds | PASS |
| Static RO | reject insertOne / find / wrong DB; agg ok | PASS |
| Domain map | 8 chiavi focus presenti | PASS |
| Scrub gate | `"> G2B_STDIN_PROBE_OK"` sopravvive; secret redatti | PASS |
| Marker assente | stderr-only / no marker → fail gate | PASS |
| Identity | ok / mkOx-only / wrong project / ambiguous | PASS |
| Completezza | incompleto ≠ `acquisitionComplete=true` | PASS |
| Runner package | `LOCAL_PASS`, `mongosh_invoked=no` | PASS |
| Operational / local / unknown | STOP dedicati | PASS |
| Scrub non-V5.1.4 | `STOP:SCRUB_HASH_MISMATCH` | PASS |
| No raw / no secret persist | OUT senza `*.err` e senza needle sintetici | PASS |

---

## 6. Prova dei vincoli read-only

| Vincolo | Prova |
|---------|-------|
| No scritture / update / delete / index mutativi | static forbid list + reject-sample |
| No lettura documenti (`find` / `findOne` / `$sample` / aggregate) | static forbid + reject-sample |
| No dump/export | nessun mongodump/mongorestore; runner senza connect |
| DB solo `omnia` (+ `admin` per hello/buildInfo) | lock + static sibling-db check |
| No raw sensibile persistito | mktemp scrub-then-rm; suite `no_raw_err` / `no_synth_secret` |
| Fail-closed su scrub / hash / identity | STOP codes verificati |
| Parziale ≠ completo | `acquisitionComplete=false` con focusMissing/partialErrors |
| Corrispondenza risultato↔collection | ogni row ha `collection` (+ `domainFocus`) |

---

## 7. Prova dell'integrazione V5.1.4

| Controllo | Esito |
|-----------|-------|
| Default `SCRUB_PY` = `/tmp/g2b_mongo_ro_scrub_v5_1_4.py` | PASS |
| Default `PROBE_JS` = `/tmp/g2b_mongo_ro_stdin_probe_v5_1_4.js` | PASS |
| Pin SHA scrub/probe = hash G2B-11/12 | PASS |
| Framing `"> G2B_STDIN_PROBE_OK"` → marker scrubbed | PASS (stesso framing della probe PASS) |
| Inject scrub non pinato | `STOP:SCRUB_HASH_MISMATCH` |
| Dipendenze operative V5.1.2/V5.1.3 | assenti nei default path |

---

## 8. Collection e metadati previsti (senza dati reali)

Perimetro futuro: Railway `omnia-api` / `production` / servizio **MongoDB** (non mkOx) / DB **`omnia`**.

### Mapping logico → fisico (SoT auth; non inventato)

| Focus Founder | Collection fisiche previste |
|---------------|-----------------------------|
| users | `users` |
| membership | `memberships` |
| CommercialCustomer | `commercial_customers` |
| wallet | `credit_wallets`, `credit_ledger`, `cc_credit_wallets`, `cc_credit_ledger`, `credit_lots`, `credit_allocations` |
| billing | `subscriptions`, `invoices`, `payment_transactions`, `plan_catalog_versions` |
| listing | `properties`, `listing_inquiries` |
| trattative | `client_requests`, `deals` |
| visite | `mls_visits` |

Allowlist aggregatore include anche correlate SoT già presenti in V4 (`agencies`, `publishing_catalog`, chat MLS, ecc.).  
Se un nome fisico risulta assente in Production → `present:false` / focusMissing; **non** si inventa un sostituto.

Metadati ammessi per collection presente: `collStats` (count stimato, size, storageSize, nindexes, totalIndexSize), indici (`name`/`key`/`unique`/`sparse`), più `dbStats` aggregati.  
`countDocuments` / exact count: **LOCKED false**.

---

## 9. Limiti ancora aperti

| Limite | Impatto |
|--------|---------|
| Path **operational non armato** | Nessuna acquisizione Production possibile finché non arriva auth distinta + unlock |
| Connect Railway / tunnel **non implementato** nel runner V5.1.4 | Prossimo step autorizzato dovrà armare il canale RO |
| Nomi fisici Production **non ri-verificati live** | Mapping da SoT; assenza reale → STOP/complete=false |
| Baseline pre-incidente counts | Spesso IMPOSSIBILE (come da auth request) |
| Probe mongosh --nodb locale | Non rieseguita in G2B-13 (divieto); affidata a G2B-12 PASS |
| Chiusura G2-B prodotto | **non** dichiarata |

---

## 10. Comando esatto per successiva autorizzazione (NON eseguito)

Pacchetto locale già validato (eseguibile oggi, senza Mongo remoti):

```bash
G2B_MODE=package \
G2B_STATUS_FIXTURE=/tmp/g2b-mongo-fixtures-g2b13/ok.json \
bash /tmp/g2b_mongo_ro_run_v5_1_4.sh
```

Comando **futuro** di acquisizione aggregata (richiede nuova auth Founder; oggi → `STOP:OPERATIONAL_BLOCKED`):

```bash
G2B_MODE=operational \
G2B_MONGO_OPERATIONAL_AUTH='OMNIA — AUTORIZZAZIONE ESPLICITA G2-B-MONGO-RO-AGG' \
G2B_STATUS_FIXTURE=/path/to/railway_status_production.json \
bash /tmp/g2b_mongo_ro_run_v5_1_4.sh
```

Nota onesta: anche con la formula sopra, l’attuale binario risponde `OPERATIONAL_BLOCKED` finché un passo autorizzato non arma connect+load(agg). Il pacchetto è pronto come base locale; l’armamento Production è deliberatamente fuori G2B-13.

---

## 11. Condizioni necessarie per la futura acquisizione aggregata

1. Nuova **autorizzazione esplicita Founder** G2-B-MONGO-RO-AGG operativa (formula distinta da G2B-13).  
2. Unlock/implementazione del path `operational` (connect RO al servizio MongoDB, non mkOx).  
3. Status/identity Production assertabile (stessi ID progetto/env/service già nel identity assert).  
4. Conferma canale (tunnel/console) senza stampare URI/secret.  
5. Esecuzione unica di `load(agg_v5_1_4.js)` con scrub V5.1.4 e gate marker invariato.  
6. Accettazione esplicita di `acquisitionComplete=false` se collection focus mancanti o errori parziali.  
7. Nessun exact count / nessun document read / nessun dump.  
8. Report risultato dedicato post-run (non questo readiness report).

---

## 12. Criteri di accettazione G2B-13

| Criterio | Esito |
|----------|-------|
| Runner effettivo identificato | **PASS** (`run_v5_1_4.sh`) |
| Flusso coerente con V5.1.4 | **PASS** |
| Vincoli read-only verificati | **PASS** |
| Test isolati tutti PASS | **PASS** (61/61, exit 0) |
| Nessun accesso remoto | **PASS** |
| Pacchetto concreto per auth successiva | **PASS CON LIMITAZIONI** (operational non armato — intenzionale) |
| Report verificabile | **PASS** (questo documento) |

### Verdetto complessivo step

**PASS CON LIMITAZIONI**

Limitazione unica materiale: il path di acquisizione Production resta **non armato** (`OPERATIONAL_BLOCKED`). È coerente con i divieti di G2B-13 e con la riserva Founder sull’accesso Mongo Production. Il pacchetto locale è validato e utilizzabile come base dello step successivo.

---

## 13. Conferme operative G2B-13

- MongoDB Production / Railway connect: **non** eseguiti  
- mongosh: **non** eseguito  
- Runner aggregato operational: **non** eseguito  
- Credenziali reali: **non** usate  
- Commit / push / deploy: **nessuno**  
- Probe V5.1.4: **non** reinstallata / **non** rieseguita  
- Storici V5.1.2 / V5.1.3 / V5.1.4 report: **invariati**

---

## 14. STOP

STOP — acquisizione MongoDB non eseguita.  
STOP — nessuna ulteriore attività senza nuova decisione Founder.  
La futura acquisizione G2-B-MONGO-RO-AGG richiede nuova autorizzazione esplicita.
