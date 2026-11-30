# OMNIA — Post-incidente 30 novembre 2026  
## Accertamento forense, integrità dati e piano di protezione dei database

**Data report (Europe/Rome):** 2026-11-30 ~12:15 CET  
**Autore:** Cursor (Cloud Agent)  
**Mandato:** diagnostico, prevalentemente locale e read-only  
**Classificazione incidente:** **C** · **P0 aperto**  
**GTM:** **NON READY**  
**PR #249 / #250:** non mergiate in questo ciclo  

### Limiti rispettati in questo ciclo
- Nessuna modifica a Railway produzione  
- Nessun collegamento/scrittura MongoDB commerciale  
- Nessun deploy / redeploy / restart / rollback  
- Nessun uso di Railway CLI/API verso il progetto commerciale  
- Nessuna attivazione servizi esterni  
- Nessun merge  

Classificazioni usate: **PROVATO** · **PROBABILE** · **NON VERIFICATO** · **BLOCCATO** · **NON APPLICABILE**

---

## 1. Ricostruzione temporale dell’incidente

| Ora (UTC) | Ora (Europe/Rome) | Evento | Classificazione |
|-----------|-------------------|--------|-----------------|
| 09:33:40 | 10:33:40 | `railway link` su progetto **`omnia-api`**, ambiente **`production`/`produzione`**, service **`omnia-api`** | PROVATO (log agent) |
| 09:33:41 | 10:33:41 | `railway up --detach --ci` crea deploy **`01aebb09-0b29-4776-ab87-50d3f8eecf62`** (reason=`deploy`) | PROVATO |
| ~09:33 | ~10:33 | Shell indica `HEAD for deploy: **49e38c3**` (tip PR #249) | PROVATO (transcript) |
| ~09:34 | ~10:34 | Tentativi cancel/redeploy “previous good” | PROVATO (intent) / esito CLI **NON VERIFICATO** nel dettaglio |
| 09:34:45 | 10:34:45 | Deploy **`a6ad51cf-d302-4298-864e-97a56612980d`** → **SUCCESS** (reason=`redeploy`, digest nuovo) | PROVATO |
| 09:34:13+ | 10:34+ | Relink e deploy **staging** `d22253a3…` (progetto distinto) | PROVATO |
| post-incidente | — | OpenAPI commerciale == staging (sha256); **image digest ≠** staging | PROVATO |
| UI Founder | ~11:26+ | Screenshot: progetto `omnia-api` / `produzione`, deploy **ATTIVO** “via CLI”, storia **RIMOSSO** | PROVATO (screenshot) |

### Contesto tecnico dell’upload
- Build context: root repo · `Dockerfile.railway`  
- Immagine: copia `backend/` + `memory/` · CMD `uvicorn server:app`  
- Intent operativo: staging · contesto reale: **commerciale**  
- Dominio pubblico commerciale: `api.omniarealestateecosystem.it`  

### Provenienza immagine attiva
| Domanda | Esito |
|---------|-------|
| Git SHA runtime esposto da Railway/health? | **NON VERIFICATO** / assente (`commitHash` null su file-upload) |
| Intent SHA al momento dell’upload? | **PROVATO** come intent: `49e38c3` |
| Identità certa SHA ↔ digest `7025abf6…`? | **NON VERIFICATO** — manca attestazione digests↔commit |
| OpenAPI uguale staging implica stessa immagine? | **PROVATO** che **no** (digest commerciali ≠ staging) |
| Digest attivo vs Nov-17 `e3b17942` / `41fc7f88…`? | **PROVATO** diversi |
| Candidato rollback `e3b17942` ancora recuperabile? | **NON VERIFICATO** in questo ciclo (UI Founder; snapshot 2A aveva `canRedeploy=true`) |

---

## 2. Stato delle evidenze

| Evidenza | Stato |
|----------|-------|
| Log link/up agent (`ciclo2-railway-*.log`) | Disponibile |
| Snapshot GraphQL Ciclo 2A (deploy/digest) | Disponibile (pre-blocco API) |
| Screenshot UI Railway Founder | Disponibile |
| OpenAPI/HTTP fingerprint commerciale | Disponibile |
| Log Railway commerciali post-10:33 CET | **BLOCCATO** per agent (API 403); **richiede Founder/UI** |
| Lettura Mongo commerciale | **BLOCCATO** (esplicitamente vietata) |
| Variabili Railway live | **BLOCCATO** per agent; Founder ha confermato a mano MONGO/DB/volume |
| Backup Railway nativi | Founder: 1 backup Mongo ~16g; 1 su `MongoDB-mkDx` ~15g; **nessuna programmazione visibile** |

---

## 3. Analisi delle operazioni di startup e scheduler

Fonte codice: `backend/server.py` `lifespan` + `apps/immoweb/sync_engine.py` `start_scheduler`.

### 3.1 Tabella operazioni

| Operazione | File/funzione | Può scrivere? | Può cancellare? | Condizioni | Evidenza |
|------------|---------------|---------------|-----------------|------------|----------|
| Connessione Mongo | `Database.connect()` | No (connect) | No | Sempre a boot | PROVATO nel codice; connessione commerciale **PROBABILE** (health `db=ok`) |
| Creazione/aggiornamento indici | `ensure_indexes()` | **Sì** (indici) | No (tipicamente) | Sempre a boot | PROVATO nel codice; effetto sul DB commerciale **PROBABILE** se boot riuscito |
| Seed admin | `seed_admin()` | **Sì** (insert/update `users`) | No | Se `ADMIN_EMAIL`+`ADMIN_PASSWORD` settati | PROVATO nel codice; esecuzione commerciale **PROBABILE**; log “admin già esistente” → update possibile |
| Seed demo agency | `_ensure_demo_agency` via `seed_admin` | Sì | No | Solo se `OMNIA_SEED_DEMO_AGENCY` on (default Railway **off**) | **PROBABILE** non eseguito in prod |
| Provider kill-switch restore | `load_holds_into_circuit` | Sì (flags/circuit) | No | Best-effort | NON VERIFICATO su commerciale |
| **Seed catalog portali** | `seed_publishing_catalog()` | **Sì** (`publishing_catalog`) | No | Sempre a boot (try/except) | Log `insert=0 update=15` → **PROVATO** (se log commerciale) che 15 doc catalogo aggiornati |
| Start APScheduler | `start_scheduler()` | Indiretto (abilita job) | Indiretto | Se APScheduler installato | PROVATO nel codice |
| Reap virtual staging stale | `reap_stale_jobs()` | **Sì** (status→failed) | No | Job pending/running vecchi | PROVATO nel codice; effetto **PROBABILE** se job stale |
| HAL corpus ingest | `hal_knowledge.ingest_corpus` | Sì (chunk knowledge) | Possibile overwrite chunk | `force=False` | NON VERIFICATO commerciale |
| Object storage init | `init_storage()` | No tipico | No | Best-effort | NON APPLICABILE a dati CRM |
| Monitoring / VAPID | init soft | Possibile file/env | No | Best-effort | NON VERIFICATO |
| Publishing daily sync | scheduler ~daily | Sì (sync state / push) | Possibile side-effect portali | Cron | NON VERIFICATO se già scattato post-boot |
| Saved searches | ogni 5 min | Sì (notif) | No | Interval | PROBABILE attivo se scheduler up |
| **Backup giornaliero app** | `run_daily_backup` 03:15 UTC | Scrive su `BACKUP_ROOT` filesystem | Purge retention | Cron | Su Railway volume app: **NON VERIFICATO** se `BACKUP_ROOT` persistente/configurato |
| Request matching | 02:30 UTC | Sì | No | Cron | NON VERIFICATO timing |
| Private listing→requests | **hourly + catch-up immediato al boot** (`next_run_time=now`) | Sì (match/notif) | No | Interval + boot | **PROBABILE** esecuzione subito dopo boot |
| B2C paid listing expire | 04:00 UTC | Sì (expire slot) | No | Cron | NON VERIFICATO se già eseguito |
| B2C safety rescan | ogni 1h | Sì (hold listing) | No | Interval | PROBABILE |
| Trash purge | 04:15 UTC | **Sì** | **Sì** (hard-delete cestino oltre retention) | Cron | **NON VERIFICATO** se scattato; rischio alto **se** eseguito |
| Orphan GC storage | 04:30 UTC | Sì blob | **Sì** blob se non dry-run | Cron; `ORPHAN_GC_DRY_RUN` | NON VERIFICATO env commerciale |
| Main admin transfer expire | 15 min | Sì | No | Interval | PROBABILE |
| Deroga expire/remind | 15 min | Sì | No | Interval | PROBABILE |
| Day8 suspend | 05:20 UTC | Sì (commercial_status) | No | Cron | NON VERIFICATO timing |
| Billing reminders | 07:15 UTC | Sì (email/ops alert) | No | Cron | NON VERIFICATO; email reali vietate da indagare oltre |

### 3.2 Log `publishing_catalog seed insert=0 update=15`

| Voce | Dettaglio |
|------|-----------|
| Funzione | `apps.immoweb.publishing.seed_publishing_catalog` |
| Chiamata | `server.py` lifespan a ogni avvio |
| Semantica | Per ciascuno dei **15** portal di sistema in `CATALOG_SEED`, se esiste doc con stesso `slug` → `$set` metadati; altrimenti insert |
| Campi aggiornati | `name`, `category`, `dialect`, `integration_type`, `traffic_score`, `integration_ready`, `credential_fields`, `notes`, `is_active`, `updated_at` |
| Collection | **`publishing_catalog` soltanto** |
| **Non tocca** | `properties` / immobili, clienti, agenzie, wallet, membership CRM, `publishing_connections.credentials` |
| `insert=0 update=15` | Significa: 15 portal di sistema già presenti; aggiornati i metadati catalogo. **Non** dimostra modifica di 15 immobili |
| Classificazione effetto | **PROVATO** (se log da istanza commerciale): scrittura limitata al catalogo portali di sistema |

### 3.3 Log amministratore / indici

| Log tipico | Significato | Classificazione |
|------------|-------------|-----------------|
| Admin already exists / password matches | `seed_admin` ha trovato l’utente; può comunque `$set` ruolo/`is_active`/`agency_ids` | PROBABILE scrittura leggera su `users` |
| Admin password updated | Password hash riscritta se env ≠ hash DB | NON VERIFICATO se avvenuto |
| Indici creati / ensure_indexes silenzioso | Indici idempotenti | PROBABILE creazione indici mancanti |

### 3.4 Distinzione

| Categoria | Esempi |
|-----------|--------|
| **Sicuramente nel codice di boot** | connect, ensure_indexes, seed_admin, seed_publishing_catalog, start_scheduler, reap_stale_jobs, … |
| **Eseguite su commerciale se boot riuscito** | health ok + instance nuova ⇒ **PROBABILE** esecuzione della catena lifespan |
| **Dimostrate da log specifici** | `publishing_catalog … update=15` (se quel log è commerciale) |
| **Non dimostrabili senza log/DB** | trash_purge, orphan_gc delete, day8 suspend, contenuto esatto update admin |

---

## 4. Possibili effetti sui dati

| Area dati | Rischio da incidente | Note |
|-----------|----------------------|------|
| Catalogo portali (`publishing_catalog`) | **PROBABILE/PROVATO** update metadati | Non immobili |
| Indici Mongo | **PROBABILE** additivi | Persistenti |
| Utente super_admin | **PROBABILE** `$set` | Dipende da env ADMIN_* |
| Job virtual staging | **PROBABILE** mark failed | Perimetro ristretto |
| Match/notif privati→richieste | **PROBABILE** al boot catch-up | Può creare notifiche |
| Immobili / clienti / wallet CRM | **NON VERIFICATO** danno; codice boot **non** fa wipe CRM | Wipe resta endpoint Ops esplicito |
| Cestino / blob storage | Rischio **se** job 04:15/04:30 già corsi | Timing da log |
| DB `MongoDB-mkDx` | **NON** dimostrato replica/backup di `omnia` | Trattare come DB distinto |

---

## 5. Elementi dimostrati e non dimostrati

### Dimostrati (PROVATO)
- Deploy non autorizzato su commerciale `omnia-api` / produzione.  
- Deploy attivo SUCCESS post-incidente; digest nuovo.  
- Superficie OpenAPI commerciale allineata a staging tip Ciclo2 **ma** immagine ≠.  
- Health/DB ping/search pubblici ok sul campione.  
- Intent upload `49e38c3`.  
- Seed catalog: aggiorna solo `publishing_catalog` (15 slug).  

### Non dimostrati / aperti
- SHA esatto dell’immagine attiva.  
- Integrità bit-a-bit dei documenti CRM.  
- Se trash_purge/orphan_gc/day8 hanno già corso.  
- Contenuto e utilità del backup Railway di 16 giorni.  
- Ruolo di `MongoDB-mkDx`.  
- Variabili complete e assenza drift.

---

## 6. Rischi per la continuità operativa

| Rischio | Severità | Note |
|---------|----------|------|
| Backup Railway singolo e vecchio (~16g) | **Critica** | RPO di fatto ≫ accettabile; nessuna schedule visibile |
| Secondo Mongo senza ruolo chiaro | Alta | Confusione operativa / falso senso di sicurezza |
| Volume 5 GB US East unico | Alta | SPOF storage DB |
| Codice commerciale non-baseline | Alta | Superficie RBAC/wipe nuova in prod senza go-live deliberato |
| Job distruttivi schedulati (trash/orphan) | Media–Alta | Dipendono da orario/env |
| Agent/CI con vault `RAILWAY_PROJECT_ID` commerciale | Alta | Causa radice incidente |
| Assenza attestazione SHA↔digest | Media | Impedisce forensics chiusa |

---

## 7. Piano di protezione e backup (proposta — non attivato)

### 7.1 Obiettivo immediato
Copia **aggiornata**, **indipendente** dal volume `mongodb-volume`, verificabile, senza sovrascrivere l’originale.

### 7.2 Cosa offre Railway (nativo) vs cosa manca
| Capacità | Nativo Railway (osservato) | Gap |
|----------|----------------------------|-----|
| Snapshot volume/plugin Mongo | Backup manuale/occasionale visibile | No schedule Founder-visibile; retention scarsa |
| Replica geografica automatica | Non dimostrata | — |
| Export logici `mongodump` off-box | Non nativo come policy | Serve procedura |
| Alert mancato backup | Non dimostrato | Serve |

### 7.3 Proposta a stadi (richiede nuova autorizzazione)

**Stadio A — Freeze operativo decisionale (ora)**  
Nessun deploy/restart/variabili su commerciale finché non c’è copia fresca.

**Stadio B — Copia logica off-box (raccomandata)**  
1. Da rete/accesso **autorizzato Founder** (non agent): `mongodump` del DB `omnia` verso object storage **separato** (bucket cifrato / progetto backup dedicato).  
2. Checksum manifest (SHA256 per collection/archive).  
3. Destinazione ≠ `mongodb-volume` e ≠ volume app.  
4. Accesso least-privilege + cifratura at-rest del bucket.  

**Stadio C — Snapshot Railway programmato**  
Abilitare backup periodici del plugin/volume Mongo (se disponibile sul piano) **dopo** Stadio B, senza cancellare lo snapshot esistente.

**Stadio D — Verifica**  
Restore **dry-run** su ambiente **non commerciale** (dogfood/staging dedicato) con script già in repo (`restore_dry_run.py` / dogfood backup) — **mai** restore diretto su prod come primo test.

**Stadio E — Alert & retention**  
- Retention proposta: hot 7–14g · weekly 8w · monthly 6–12m (da decidere).  
- Alert se ultimo backup > 24–36h.  
- Prova restore trimestrale firmata.

### 7.4 RPO / RTO realistici (proposta)
| Metrica | Oggi (osservato) | Target iniziale proposto |
|---------|------------------|-------------------------|
| RPO | Fino a **~16 giorni** (unico backup UI) | ≤ **24 ore** (dump notturno) |
| RTO | **NON VERIFICATO** (restore commerciale non testato) | ≤ **4–8 ore** per restore Mongo su host nuovo (stima operativa, da validare) |

### 7.5 Backup applicativo già in codice
- `backup_job.run_daily_backup` → JSONL + media su `BACKUP_ROOT` (default path workspace, retention 7g).  
- Su Railway: utile **solo se** `BACKUP_ROOT` è su volume persistente **e** job 03:15 UTC gira — **NON VERIFICATO** in commerciale.  
- Scope: agency/B2C collections (`backup_scope.py`) — **non** è sostituto di `mongodump` completo.  
- Restore documentato: **non-prod** (`docs/ops/RESTORE_MANUAL.md`).

### 7.6 Protezione anti-errore umano
- Allowlist project id staging negli script agent.  
- Vietare `railway up` senza `--project` allowlist.  
- Secret vault agent **senza** project id commerciale.  
- Rename servizio staging per evitare omonimia `omnia-api`.  

---

## 8. Matrice test — evidenza — verdetto

| Area | Test/evidenza | Ambiente | Verdetto |
|------|---------------|----------|----------|
| Deploy commerciale avvenuto | GraphQL snapshot + UI screenshot | Produzione | **PASS (incidente PROVATO)** |
| Codice ≠ baseline Nov-17 | Digest diversi | Produzione | **PASS (differenza PROVATA)** |
| OpenAPI==staging ⇒ stessa immagine | Digest commercial≠staging | Prod/staging | **FAIL ipotesi** (PROVATO che non implica) |
| Health/DB/search | HTTP | Produzione | **PASS campione** |
| Integrità CRM | Query Mongo | Produzione | **BLOCCATO / NON ESEGUITO** |
| Log errori post-10:33 | Railway logs | Produzione | **BLOCCATO agent / Founder** |
| Seed catalog non tocca immobili | Codice + semantica log | Repo | **PASS analisi codice** |
| Tenant isolation Ciclo2 | Unit locali 55/62 | Locale | **PASS locale ≠ prod** |
| RBAC 1B in prod | OpenAPI paths | Produzione | **PRESENTI** (non = testati) |
| Backup schedule Railway | UI Founder | Produzione | **ASSENTE / insufficiente** |
| DR restore commerciale | — | — | **NON TESTATO** |
| GTM ready | — | — | **NO** |

---

## 9. Azioni consigliate (ordine di priorità)

1. **Freeze:** nessun deploy/restart/variabili su `omnia-api` commerciale.  
2. **Founder UI:** confermare digest attivo; scaricare log dal 10:33 CET; verificare recuperabilità `e3b17942`.  
3. **Copia fresca off-box** del DB `omnia` (nuova autorizzazione esplicita) **prima** di qualsiasi rollback.  
4. **Non** usare `MongoDB-mkDx` come “backup” finché non provato.  
5. Solo dopo copia verificata: decidere **mantenimento controllato** vs **rollback pianificato**.  
6. Abilitare backup Railway schedulati + alert.  
7. Safe-deploy script anti-omonimia.  
8. Riprendere hardening (#250) **solo su staging** dopo chiusura P0 dati.  
9. Merge #249/#250: **solo** dopo decisione Founder post-protezione.

---

## 10. Operazioni che richiedono **nuova** autorizzazione Founder

| Operazione | Perché |
|------------|--------|
| Qualsiasi `mongodump`/export dal Mongo commerciale | Accesso dati reali |
| Snapshot/backup Railway aggiuntivo | Può avere costi/side-effect piattaforma |
| Rollback / redeploy commerciale | Secondo incidente potenziale |
| Restart servizio commerciale | Riesegue lifespan (indici/seed/scheduler) |
| Modifica variabili / networking / volumi | Drift config |
| Collegamento agent a Mongo commerciale anche read-only | Policy attuale: vietato senza mandato |
| Attivazione bucket/servizi backup esterni a pagamento | Spesa/contratto |
| Merge #249 / #250 | Gate GTM/processo |
| Qualsiasi wipe/restore su commerciale | Alto rischio |

---

## 11. Condizione di chiusura di **questo** ciclo diagnostico

Il Founder dispone ora di un quadro su:
- **cosa è successo** (deploy CLI non autorizzato → SUCCESS attivo);  
- **cosa poteva essere modificato** (catalogo portali, indici, admin, job; non wipe CRM automatico);  
- **cosa è a rischio** (continuità senza backup fresco; job schedulati; codice non-baseline);  
- **verifiche mancanti** (log UI, dump, prova restore, ruolo mkDx, SHA↔digest);  
- **come proteggere subito** (freeze + copia off-box + schedule);  
- **come ripristinare sicurezza operativa** (dopo copia: scelta mantenimento/rollback + safe-deploy).

**OMNIA non è dichiarato pronto per il GTM.**  
**Incidente non chiuso.**  
**STOP — nessuna scrittura su servizi commerciali senza nuova autorizzazione.**

---

## 12. Aggiornamento mandato unico (2026-11-30 — Europe/Rome)

### 12.1 Perimetro rispettato
- Nessun accesso Mongo commerciale (anche RO).  
- Nessun `mongodump` / snapshot Railway / restart / rollback.  
- Nessun merge #249 / #250.  
- Nessuna email reale / Stripe Live.  

### 12.2 Strategia freeze scheduler **senza** restart
| Job | Può mutare dati durante “freeze decisionale”? | Azione agent |
|-----|-----------------------------------------------|--------------|
| trash purge | Sì (hard-delete) | **Non** disabilitato (richiederebbe restart/config) — rischio residuo documentato |
| orphan GC | Sì (blob) | Idem |
| matching / notifiche | Sì | Idem |
| billing reminders | Sì (side-effect email) | Idem — email reali vietate da indagare via Founder |
| bak app | Scrive filesystem | Idem |
| **Mitigazione primaria** | — | **Copia fresca off-box** (EXT-001) mentre il servizio resta up |

Non si disabilitano scheduler e non si riavvia: un restart rieseguirebbe lifespan (seed/indici) e non congela i job futuri in modo controllato senza config dedicata (non autorizzata).

### 12.3 Richiesta autorizzazione copia fresca
Documento operativo: `docs/ops/FOUNDER-AUTH-REQUEST-COMMERCIAL-MONGO-COPY.md`  
Registro: `docs/ops/EXTERNAL-OPERATIONS-AUTH-REGISTRY.md` → **EXT-001 IN ATTESA**.

### 12.4 Contromisure deploy (locale, implementate)
- `scripts/railway-safe-deploy-staging.sh` — allowlist staging pin D7, blocco nome `omnia-api`.  
- `scripts/railway-deploy.sh` — rifiuta project ID non-staging senza `OMNIA_ALLOW_COMMERCIAL_DEPLOY=1`.  
- Runbook: `docs/ops/SAFE_DEPLOY_RAILWAY.md`.

### 12.5 DR codice locale
- Esteso `DR_CRITICAL_COLLECTIONS` in `backup_scope.py` (MLS/Deal/chat, `security_events`, catalog, draft AI).  
- Runbook: `docs/ops/BACKUP_AND_DISASTER_RECOVERY.md`.  
- **G3 resta NON PASS** finché manca dump commerciale verificato + drill restore.

### 12.6 Decisione tecnica (proposta a Founder — non eseguita)
| Opzione | Condizione | Nota |
|---------|------------|------|
| **Mantenimento controllato** versione attiva | Dopo G1 PASS + log UI senza anomalia critica | Evita secondo shock di boot |
| **Rollback pianificato** a `e3b17942` (o SHA attestato) | Solo post-G1; digest/redeploy verificati | Restart ⇒ lifespan di nuovo |
| Altro (hotfix pin SHA) | Se SHA attivo risulta accettabile post-forensics | Preferibile a rollback cieco |

**Decisione commerciale: Founder.** Agent: nessuna preferenza operativa eseguita.

### 12.7 Gate
Vedi `docs/reports/OMNIA-SECURITY-READINESS-MASTER.md` (G0–G8).
