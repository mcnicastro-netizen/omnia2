# REPORT — G2B-15 Operational Path Implementation and Tests

Data: 2026-12-04  
Autorizzazione: **OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-15 — IMPLEMENTAZIONE LOCALE E TEST DEL PATH OPERATIONAL READ-ONLY — NESSUNA ACQUISIZIONE PRODUCTION**  
Verdetto step: **PASS**  
Acquisizione Production: **NON ESEGUITA** · rete/Railway/mongosh: **NON invocati**

---

## 1. Diagnosi precisa del blocco G2B-14

Runner validato: `/tmp/g2b_mongo_ro_run_v5_1_4.sh`  
SHA: `a512078682267ee463272425398280fe7dc6a00f6c549b2e1b576e019cfdc8fd` (invariato)

Causa esatta:

```bash
operational)
  die "OPERATIONAL_BLOCKED"
  ;;
```

- `G2B_MODE=operational` selezionava il branch, che terminava subito.
- Nessun backend, nessuna assert identity operational, nessun connect, nessun `load(agg)`.
- Nessun comando `railway` / `mongosh` eseguibile nel path operational.
- G2B-14 non poteva aggirare il gate senza modificare il runner → FAIL corretto.

Dipendenze mancanti a G2B-14 (ora colmate in V5.1.5, solo locale):

1. Branch operational implementato (non stub).
2. Selezione backend `mock` | `production`.
3. Gate consenso acquisizione Production separato da `G2B_MODE`.
4. Pipeline mock per test senza rete.
5. Predisposizione canale Production fail-closed (auth + network + connect + live-exec).

Meccanismo Production previsto (documentato, non eseguito):  
`railway connect MongoDB` → stdin `load(agg_v5_1_4.js)` su mongosh, DB `omnia`, scrub V5.1.4.  
Non è intercambiabile con `railway run` generico: il canale documentato resta **connect al servizio MongoDB**.

---

## 2. Architettura del nuovo percorso operational

```text
G2B_MODE=operational
  → preflight + pin hash scrub/probe/agg V5.1.4
  → scrub self-test
  → G2B_OPERATIONAL_BACKEND required
       ├─ mock
       │    → identity (omnia-api / production / MongoDB)
       │    → static RO + policy lib
       │    → mock-pipeline (marker gate + scrub; no mongosh/railway)
       │    → LOCAL_PASS iff acquisitionComplete + marker
       └─ production
            → G2B_PRODUCTION_ACQUIRE_AUTH exact match (formula futura documentata)
            → identity + static RO
            → G2B_ALLOW_NETWORK=1
            → G2B_PRODUCTION_CONNECT=1
            → G2B_LIVE_EXEC=1
            → altrimenti STOP (LIVE_EXEC_DISABLED / CONNECT_NOT_ARMED / NETWORK_DISABLED)
            → live body: ancora LIVE_EXEC_REFUSED_IN_TREE (nessun exec di rete in-tree)
```

Principi:

- `G2B_MODE=operational` **non** è consenso Founder di acquisizione.
- Consenso acquisizione = formula exact-match + arm network/connect/live (futura auth).
- Mock = unica via PASS locale in G2B-15.
- V5.1.4 runner resta `OPERATIONAL_BLOCKED` (immutato).

---

## 3. File creati (nessuna sovrascrittura V5.1.4)

| File | Ruolo |
|------|--------|
| `.tmp-v4-build/g2b_mongo_ro_run_v5_1_5.sh` → `/tmp/…` | Runner operational V5.1.5 |
| `.tmp-v4-build/g2b_mongo_ro_operational_lib_v5_1_5.py` → `/tmp/…` | Mock pipeline + policy RO |
| `.tmp-v4-build/g2b_mongo_ro_validate_g2b15.py` → `/tmp/…` | Suite isolata |
| `.tmp-v4-build/_install_g2b15_package.py` | Installer O_EXCL/replace solo file G2B-15 |
| questo report | Deliverable |

Non modificati: scrub/meta/telemetry/probe/agg V5.1.4, runner V5.1.4, report storici.

---

## 4. SHA-256 dei file

| Path | SHA-256 |
|------|---------|
| `/tmp/g2b_mongo_ro_run_v5_1_5.sh` | `577f776d13e30aa3e4c42b7559721cbb48c45e7e4ed4d2dc143cfa126ad1d312` |
| `/tmp/g2b_mongo_ro_operational_lib_v5_1_5.py` | `48d5deb6d46e8fccc9c1fd5eaceb371fbaf52e858b76c95da59b134b61ec4b02` |
| `/tmp/g2b_mongo_ro_validate_g2b15.py` | `9ee7ce76fd1ae8bc43d16542bb5d6b4616d76954532c9a0a1dcd4e42cddb6502` |
| `/tmp/g2b_mongo_ro_run_v5_1_4.sh` (controllo) | `a512078682267ee463272425398280fe7dc6a00f6c549b2e1b576e019cfdc8fd` |
| scrub V5.1.4 | `ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced` |
| probe JS V5.1.4 | `2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d` |
| agg V5.1.4 | `02e0680279ec12ae4cddd3abe66786811e05861c490dddc068f73874a5dccb8f` |

OUT: `/tmp/g2b-mongo-v5-1-5`

---

## 5. Matrice dipendenze e versioni

| Dipendenza | Versione | Uso |
|------------|----------|-----|
| scrub | V5.1.4 pin | emit + mock scrub |
| probe JS | V5.1.4 pin | hash gate (no exec mongosh) |
| agg | V5.1.4 pin | static RO + futuro load |
| static check | V5.1.4 | preflight |
| identity | V4 | target Railway |
| op lib | V5.1.5 | mock + policy |
| V5.1.2 / V5.1.3 | — | rifiutati nei path |

---

## 6. Matrice comandi ammessi / vietati

| Comando / forma | Esito policy |
|-----------------|--------------|
| `hello` / `buildInfo` / `dbStats` / `collStats` / `listIndexes` (+ `maxTimeMS`) | ammesso (agg V5.1.4) |
| `getCollectionNames` (solo nomi) | ammesso in agg |
| `insert*` / `update*` / `delete*` / `replace*` / `findAndModify` | vietato |
| `find` / `findOne` / `aggregate` / `$sample` / `$out` / `$merge` | vietato |
| `createIndex*` / `dropIndex*` / `reIndex` / `collMod` / `dropDatabase` | vietato |
| `mongodump` / `mongorestore` / `mapReduce` | vietato |
| `railway connect` / `mongosh` live | predisposti ma **non eseguibili** senza gate futuri; in-tree `LIVE_EXEC_REFUSED` |

Verifica: static check + `operational_lib check-agg` + sample `verify-sample` (non solo nome funzione).

---

## 7. Matrice test / evidenza / verdetto (sintesi)

Suite: `python3 /tmp/g2b_mongo_ro_validate_g2b15.py`  
Dettaglio: `/tmp/g2b-mongo-v5-1-5/g2b15_suite_results.tsv`

Aree coperte: modi non-op; backend assente; auth assente/mismatch; network/connect/live gates; mock PASS; wrong project/env/service/mkOx/ambiguous; DB override; argv injection; RO/write/find/admin samples; helper alterato; symlink; marker assente; stderr-only; rc≠0; incomplete; connect_error; timeout; secrets scrubbed; dep mancante; env contraddittorie; backend invalid; V5.1.4 immutabile; no railway/mongosh in suite.

---

## 8. Risultato suite completa

| Metrica | Valore |
|---------|--------|
| PASS | **50** |
| FAIL | **0** |
| Exit code | **0** |

---

## 9. Verifica integrazione V5.1.4

| Controllo | Esito |
|-----------|--------|
| Hash scrub/probe/agg invariati | PASS |
| Runner V5.1.4 ancora `OPERATIONAL_BLOCKED` | PASS |
| Nuovo runner pinna gli stessi SHA | PASS |
| Helper V5.1.4 non modificati | PASS |
| Gate marker scrubbed (`G2B_STDIN_PROBE_OK`) nel mock | PASS |
| Exit ≠0 / marker missing / incomplete → STOP/FAIL | PASS |
| STOP codes tenuti <32 charset per non triggerare entropy-redact scrub | PASS (fix post-prima suite) |

---

## 10. Dimostrazione assenza accesso Production

| Prova | Esito |
|-------|--------|
| Suite senza subprocess `railway` / `mongosh` | PASS |
| Runner senza linee exec unguarded `railway`/`mongosh` | PASS |
| Meta mock: `mongosh_invoked=no` `railway_invoked=no` `network=no` | PASS |
| Backend production senza auth/network/live → STOP prima di connect | PASS |
| Nessuna acquisizione aggregata reale | PASS |

---

## 11. Dipendenze ancora non risolte (documentate)

1. **Live Production connect** richiede futura auth Founder + `G2B_ALLOW_NETWORK=1` + `G2B_PRODUCTION_CONNECT=1` + `G2B_LIVE_EXEC=1`, e oggi termina comunque con `LIVE_EXEC_REFUSED_IN_TREE` finché un passo autorizzato non abilita l’exec di rete in modo controllato.
2. Status Railway Production reale (non fixture) non acquisito in G2B-15.
3. Credenziali/tunnel reali non usati (corretto).

Queste non impediscono la validazione locale del path operational (mock).

---

## 12. Comando esatto per futura acquisizione (NON eseguito)

Formula di consenso acquisizione (da emettere dal Founder in auth futura; exact match):

```text
OMNIA — AUTORIZZAZIONE ESPLICITA — G2-B-MONGO-RO-AGG — UNA SOLA ACQUISIZIONE PRODUCTION
```

Comando previsto (non eseguito in G2B-15):

```bash
G2B_MODE=operational \
G2B_OPERATIONAL_BACKEND=production \
G2B_PRODUCTION_ACQUIRE_AUTH='OMNIA — AUTORIZZAZIONE ESPLICITA — G2-B-MONGO-RO-AGG — UNA SOLA ACQUISIZIONE PRODUCTION' \
G2B_STATUS_FIXTURE=/path/to/railway_status_production.json \
G2B_ALLOW_NETWORK=1 \
G2B_PRODUCTION_CONNECT=1 \
G2B_LIVE_EXEC=1 \
bash /tmp/g2b_mongo_ro_run_v5_1_5.sh
```

Nota: con il binario attuale, anche con tutti i flag, l’exec live resta rifiutato (`LIVE_EXEC_REFUSED_IN_TREE`) finché un successivo step autorizzato non arma l’implementazione di rete. G2B-15 consegna il path, i gate e il mock; non l’acquisizione.

Validazione locale mock (consentita in suite; non rieseguire post-report come acquisizione):

```bash
G2B_MODE=operational \
G2B_OPERATIONAL_BACKEND=mock \
G2B_STATUS_FIXTURE=/tmp/g2b-mongo-fixtures-g2b13/ok.json \
bash /tmp/g2b_mongo_ro_run_v5_1_5.sh
```

---

## 13. Condizioni per richiedere la successiva autorizzazione Founder

1. Review di questo report e degli hash V5.1.5.  
2. Decisione se armare `LIVE_EXEC` / connect Railway in uno step dedicato (modifica controllata del solo tratto live, con auth esplicita).  
3. Disponibilità di status Production assertabile (MongoDB, non mkOx).  
4. Nuova formula Founder di **una sola acquisizione** (come §12).  
5. Divieti invariati: no documenti, no dump, no write, scrub V5.1.4, `acquisitionComplete` fail-closed.

G2B-15 **non** autorizza G2B-16 né alcun accesso Production.

---

## 14. Criteri di accettazione

| Criterio | Esito |
|----------|--------|
| Blocco operational risolto in implementazione locale | **PASS** (V5.1.5 + mock) |
| Runner distinto e versionato | **PASS** |
| Gate fail-closed | **PASS** |
| Target vincolato | **PASS** |
| Solo operazioni RO | **PASS** |
| V5.1.4 integra senza alterazioni | **PASS** |
| Suite completa PASS | **PASS** (50/50, exit 0) |
| Futura esecuzione predisposta ma non attivata | **PASS** |
| Nessuna connessione/acquisizione Production | **PASS** |

### Verdetto complessivo

**PASS**

Limitazione residua documentata (§11): exec live Production ancora rifiutato in-tree — intenzionale per G2B-15.

---

## 15. SHA-256 di questo report

SHA-256 del contenuto report **esclusa** la riga hash di §15 (LF): `56633bf8d4224c8ebe94fbf298f36ddbe0ba6dae07eb961ed88381c45b1ee153`

---

## 16. STOP FINALE

- Nuovo runner operational **non** rieseguito post-suite come acquisizione.  
- Nessun Railway / MongoDB / mongosh.  
- Nessuna acquisizione.  
- Nessun avanzamento automatico a G2B-16.

STOP — attendere nuova decisione Founder.
