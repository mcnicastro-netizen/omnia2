# EXT-001 G2-A — Evidence reconciliation · Incidente commerciale 30 novembre 2026

**Data:** 2026-12-02 Europe/Rome  
**Modalità:** READ-ONLY assoluto · nessuna operazione remota · nessun remount VeraCrypt  
**Branch verifica:** `cursor/ciclo2-deep-tenant-isolation-b894` @ `49eeb33`  
**Verdetto G2-A:** **PASS CON LIMITAZIONI** (consolidamento locale) · **G2 forensics NON CHIUSO**

---

## 0. Baseline

| Voce | Valore |
|------|--------|
| HEAD | `49eeb33` |
| Intent tip #249 | `49e38c3` (**presente** in ancestry di HEAD) |
| `#248` su main | `c342fb0` · ancestor di `49e38c3` |
| `#249` / `#250` su main | **Non** integrate |
| Auth B | PASS CON LIMITAZIONI · SoT `EXT001-A2-AUTH-B-RESULT-2026-12-02.md` |
| A3-DOC | eseguita (registry/report) |
| Seconda copia `.hc` | **Assente** |
| Toshiba | **Non toccato** in G2-A · `V:` smontato |
| Stato operativo raccomandato | **HOLD commerciale** |

Fonti locali primarie:  
`POST-INCIDENT-FORENSIC-AND-DR-PLAN.md` · `CICLO2A-BIS-COMMERCIAL-FORENSIC.md` · `CICLO2-DEEP-TENANT-ISOLATION.md` · codice `backend/server.py` / `seed.py` / `sync_engine.py` / `publishing.py` / `orphan_gc.py` / `trash.py` @ tip corrente e `49e38c3`.

**Nota:** gli ID deploy Railway (`01aebb09…`, `a6ad51cf…`, `e3b17942…`) **non** sono oggetti Git locali — sono identificativi piattaforma documentati nei report forensi.

---

## 1. Timeline cronologica

Fuso: eventi agent in **UTC** nei log; equivalenti **Europe/Rome = UTC+1** (30 nov 2026).

| # | UTC | Europe/Rome | Evento | ID / dettaglio | Fonte | Attendibilità | Conseguenza dimostrata |
|---|-----|-------------|--------|----------------|-------|---------------|------------------------|
| 1 | 09:33:40 | 10:33:40 | `railway link` commerciale | project `omnia-api` · env production · service `omnia-api` | log agent / POST-INCIDENT | **Alta (PROVATO)** | Contesto CLI agganciato al commerciale |
| 2 | 09:33:41 | 10:33:41 | `railway up --detach --ci` | deploy `01aebb09-0b29-4776-ab87-50d3f8eecf62` · reason=`deploy` | log/GraphQL snapshot | **Alta (PROVATO)** | Deploy creato; stato finale **REMOVED** |
| 3 | ~09:33 | ~10:33 | Intent HEAD | Git tip **`49e38c3`** (RBAC #249) | transcript agent | **Alta sull’intent** · **Media** su uguaglianza runtime | Non prova SHA runtime |
| 4 | ~09:34 | ~10:34 | Tentativi cancel / redeploy “previous good” | — | transcript | **Intent PROVATO** · esito CLI **NON VERIFICATO** | Indeterminato |
| 5 | 09:34:45 | 10:34:45 | Deploy SUCCESS attivo | `a6ad51cf-d302-4298-864e-97a56612980d` · reason=`redeploy` · digest `sha256:7025abf6…` · cliCaller `cursor` | GraphQL snapshot 2A / 2A-bis | **Alta (PROVATO)** | Runtime commerciale **cambiato** |
| 6 | 09:34:13+ | 10:34+ | Relink + deploy staging | deploy `d22253a3…` · progetto **distinto** · digest `sha256:0aa38b67…` | report Ciclo 2 | **Alta (PROVATO)** | Staging toccato; non = commerciale |
| 7 | post | post | OpenAPI commerciale == tip staging (sha256) | HTTP fingerprint | 2A-bis | **Alta (PROVATO)** | Superficie API allineata al tip; **≠** stessa immagine |
| 8 | post | post | Digest commerciale ≠ staging | `7025abf6…` vs `0aa38b67…` | GraphQL | **Alta (PROVATO)** | OpenAPI uguale **non** implica stesso container |
| 9 | — | ~11:26+ | UI Founder | deploy ATTIVO via CLI · storia RIMOSSO | screenshot Founder | **Alta (PROVATO)** | Conferma umana UI |
| 10 | — | post-Auth B 2026-12-02 | Copia Mode B off-box | SHA archive Auth B | Auth B result | **Alta** | Copia **post**-incidente · **non** PIT al 30-nov |

### Contraddizioni / trappole logiche esplicite

| Affermazione errata da evitare | Correzione |
|-------------------------------|------------|
| Intent `49e38c3` = SHA runtime | **NON DIMOSTRATO** (`commitHash` assente / digest↔commit NON VERIFICATO) |
| OpenAPI == staging ⇒ stessa immagine | **Negato** (digest diversi) |
| Deploy SUCCESS ⇒ danno CRM | **Non segue** — prova solo cambio runtime |
| Auth B ⇒ fotografia al momento incidente | **No** — Mode B giorni dopo |

---

## 2. Matrice evento-evidenza-verdetto

| Evento | Evidenza | Verdetto |
|--------|----------|----------|
| Link/up commerciale non intenzionale (intent staging) | log agent + deploy SUCCESS | **PROVATO** come evento |
| Codice commerciale ≠ baseline Nov-17 | digest nuovo ≠ `41fc7f88…` | **PROVATO** |
| Superficie OpenAPI tipo tip #249/staging | fingerprint HTTP | **PROVATO** (superficie) |
| Identità bit-a-bit immagine = `49e38c3` | manca attestazione | **NON VERIFICATO** |
| Mutazione wallet/CRM | nessuna prova positiva locale | **NON VERIFICATO** |
| Wipe automatico CRM al boot | codice boot **non** chiama wipe | **NON DIMOSTRATO** come avvenuto |
| Integrità dati commerciali | — | **NON DICHIARABILE** |

---

## 3. Percorsi di codice potenzialmente eseguiti

Analisi su **`49e38c3`** (intent) e tip corrente (ancestry include intent). Boot SoT: `backend/server.py` `lifespan`.

| Operazione | In intent `49e38c3`? | Eseguibile al boot? | Condizione | Esecuzione commerciale dimostrata? | Può mutare dati commerciali? | Reversibile? |
|------------|----------------------|---------------------|------------|------------------------------------|------------------------------|--------------|
| `Database.connect` | Sì | Sempre | — | **PROBABILE** (health db=ok) | No (connect) | N/A |
| `ensure_indexes` | Sì | Sempre | — | **PROBABILE** se boot ok | Sì (indici; tipicamente additivo) | Difficile (drop indice) |
| `seed_admin` | Sì | Se `ADMIN_EMAIL`+`ADMIN_PASSWORD` settati | env | **PROBABILE** se env presenti | Sì (`users` insert/update, possibile rewrite password_hash) | Parziale |
| `_ensure_demo_agency` via seed | Sì in codice | Se flag seed demo | tipicamente **off** in prod | **PROBABILE non eseguito** | Sì se on | Parziale |
| `load_holds_into_circuit` | Sì | Best-effort | — | NON VERIFICATO | Flags/circuit | Sì |
| `seed_publishing_catalog` | Sì | Sempre (try/except) | — | **PROBABILE/PROVATO** se log `update=15` è commerciale | Sì · **solo** `publishing_catalog` | Sì (re-seed) |
| `start_scheduler` | Sì | Se APScheduler ok | — | **PROBABILE** | Indiretto (abilita job) | Stop processo |
| `reap_stale_jobs` | Sì | Al boot | job staging stale | **PROBABILE** | Status job VS → failed | Limitata |
| HAL `ingest_corpus(force=False)` | Sì | Best-effort | — | NON VERIFICATO | knowledge chunks | Parziale |
| Private listing match (`next_run_time=now`) | Sì | Subito dopo scheduler | — | **PROBABILE** | match/notif | Parziale |
| `trash_purge_daily` 04:15 UTC | Sì | Cron | retention | **NON VERIFICATO** se già corso post-boot | **Hard-delete** cestino | Difficile |
| `orphan_gc_daily` 04:30 UTC | Sì | Cron | `ORPHAN_GC_DRY_RUN` | **NON VERIFICATO** env | Delete blob se non dry-run | Difficile |
| Wallet/ledger spend | Non nel lifespan diretto | Via API/job billing | — | **NON VERIFICATO** come effetto incidente | Sì se invocato | Audit-dipendente |
| Wipe CRM Ops | Endpoint esiste (policy post-#248) | Solo chiamata Ops esplicita | body | **NON DIMOSTRATO** al boot | Sì se chiamato | Alto rischio |
| RBAC role/suspend (#249) | **Sì** in `49e38c3` | Solo se API chiamata | auth | Superficie **PROBABILE** in OpenAPI | Sì se usata | Dipende |

**Distinzione vincolante:** codice in tip intent ≠ codice attestato nel digest `7025abf6…` ≠ mutazione dati dimostrata.

---

## 4. Impatto per dominio

| Dominio | Mutazione dimostrata | Rischio | Prova mancante |
|---------|----------------------|---------|----------------|
| Users/Admin | **No** (solo possibile via seed) | Medio | log `Admin already exists` / `password updated` |
| Membership/RBAC | **No** come scrittura dati; superficie API **probabile** | Medio-Alto | OpenAPI live oggi + log chiamate role/suspend |
| CommercialCustomer | **No** | Medio | aggregati count/status |
| Wallet/Ledger | **No** | Alto se mutato | count ledger, last txs, log billing |
| Subscription/Billing | **No** | Medio | subscription docs sample aggregato |
| Persona/Incarico | **No** | Medio | counts clients/activities |
| Listing | **No** | Medio | counts properties + status |
| Richiesta/Trattativa | **No** | Medio | deals/requests counts |
| Visita/Chat | **No** | Medio | visits/threads counts |
| Publishing catalog | **PROBABILE/PROVATO** (metadati portali) | Basso su CRM | log seed commerciale confermato |
| Indici/collezioni | **PROBABILE** ensure_indexes | Basso-Medio | `db.collection.getIndexes` RO |
| Trash/Orphan GC | **Non verificato** | Alto **se** eseguito | log job + `ORPHAN_GC_DRY_RUN` nome |

**Non dichiarato integro:** wallet, CRM, billing.

---

## 5. Prove mancanti (priorità)

| Prio | Prova | Chiude |
|------|-------|--------|
| P0 | Log Railway `omnia-api` da **10:33 CET 2026-11-30** (error, ensure_indexes, seed, wipe, catalog) | Boot effettivamente eseguito / messaggi admin |
| P0 | Digest immagine **attiva oggi** vs `7025abf6…` | Drift post-incidente |
| P0 | Attestazione digest↔commit (se esiste) | SHA runtime |
| P1 | Deploy history UI: recuperabilità `e3b17942` / `41fc7f88…` | Fattibilità rollback |
| P1 | Nomi variabili `OMNIA_SEED_*`, `ORPHAN_GC_*`, `ADMIN_*` (no valori) | Condizioni seed/GC |
| P1 | Aggregati Mongo RO (counts) su users/properties/wallets/ledger | Impatto dati |
| P2 | Utilità backup Railway ~16g | Alternativa forense |
| P2 | Ruolo `MongoDB-mkOx` | Falso senso di backup |
| P2 | Cancel/redeploy esito dettagliato | Timeline completa |

---

## 6. Piano acquisizioni read-only (auth separate — **non eseguite in G2-A**)

### A. Railway (proposta auth `G2-B-RAIL-RO`)

| Acquisizione | Sorgente | Finestra | Modalità | Escludere | Chiusura controllo |
|--------------|----------|----------|----------|-----------|-------------------|
| Log servizio | UI/API Railway `omnia-api` | 2026-11-30 10:30–12:00 CET (+ coda) | Export RO | secret, URI, password | Match stringhe seed/indexes/wipe |
| Deploy history | UI | Nov-17 → oggi | Screenshot/export | token | Lista id/digest/status |
| Digest attivo | Deploy attivo | now | Copia digest | — | Confronto `7025abf6…` |
| Cancel/redeploy | UI events | 10:33–10:40 | RO | — | Esito tentativi |
| Variabili | UI Names only | now | **solo nomi** | **tutti i valori** | Condizioni seed/GC |

### B. MongoDB (proposta auth `G2-B-MONGO-RO-AGG`)

| Acquisizione | Modalità | Escludere | Chiusura |
|--------------|----------|-----------|----------|
| `db.stats` / counts per collection critiche | aggregati only | documenti, PII, URI | Trend anomalo vs atteso |
| Indici su users/properties/wallets | `getIndexes` | — | Lista |
| **No** scan documenti wallet/CRM | — | — | — |

Richiede auth esplicita · preferibilmente Founder console · mai dump completo in G2.

### C. Backup Railway (proposta auth `G2-B-BAK-UI`)

| Acquisizione | Chiusura |
|--------------|----------|
| Cronologia backup ~16g · retention · wipe-risk docs | Capire se utile forense |
| Conferma non confondere con Mode B Auth B | Separazione evidenze |

---

## 7. Decisione tecnica HOLD / rollback

| Opzione | Valutazione G2-A |
|---------|------------------|
| **HOLD** (no deploy/restart/rollback/var mutate) | **RACCOMANDATO** — unica posizione coerente con evidenze attuali + unica copia `.hc` |
| Rollback a `e3b17942` / digest `41fc7f88…` | **NON raccomandato ora** — recuperabilità **NON VERIFICATA**; schema/compat **NON VERIFICATI**; rischio secondo incidente; Auth B è post-evento e non-PIT |
| Restore commerciale da Auth B | **VIETATO** senza Auth dedicatissima · non è forense del 30-nov |
| Fix correttivi senza rollback | Solo dopo G2-B + seconda copia · caso per caso |

**Condizioni minime per anche solo valutare rollback:** seconda copia `.hc` · digest candidato recuperabile in UI · log boot compresi · compatibilità schema dichiarata · auth EXT-004 esplicita.

---

## 8. Prossimo ciclo breve (G2-B prep)

1. Founder firma auth **G2-B-RAIL-RO** (log + digest + history + nomi var).  
2. Acquisizione UI/export · consegna artefatti scrubbati.  
3. G2-B: riconciliazione · aggiornamento matrici dominio · conferma HOLD o condizioni rollback.  
4. In parallelo (altro auth): **A3-COPY** seconda copia Toshiba.  
5. Solo dopo: Auth C / EXT-007 / merge decisions.

---

## 9. Dichiarazioni G2-A

- Nessun Railway CLI/link/tunnel in questo ciclo.  
- Nessun accesso Mongo.  
- Nessun remount/copia Toshiba.  
- Nessun commit/push richiesto da questo documento (file creato solo come report G2-A).  
- **Nessuna falsa certezza** su integrità commerciale.

**Verdetto G2-A:** consolidamento locale **PASS CON LIMITAZIONI**.  
**Incidente:** **non chiuso**.  
**HOLD:** confermato.
