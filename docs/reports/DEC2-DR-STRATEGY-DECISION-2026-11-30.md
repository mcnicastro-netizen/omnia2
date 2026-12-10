# DEC-2 completato — Decisione Disaster Recovery OMNIA

**Data:** 2026-11-30 Europe/Rome  
**HEAD analisi:** partenza `0970178` · consegna su branch `cursor/ciclo2-deep-tenant-isolation-b894`  
**Produzione:** **INVARIATA**  
**Backup commerciale / restore / snapshot:** **NON ESEGUITI**  
**Estensione autorizzazione operativa:** **NON richiesta né presunta**

---

## 1. Evidenze preflight Founder (recepite)

| Controllo | Evidenza | Esito |
|-----------|----------|-------|
| Servizio | `omnia-api` / `produzione` / `MongoDB` | Identificato |
| mongod | `8.0.38` | Verificato |
| mongosh | `2.14.2` | Verificato |
| Connect | `127.0.0.1:27017` in-container | Riuscita |
| Auth | root via variabili container | Riuscita |
| Topologia | **standalone** | Verificata |
| `setName` | assente | Non RS |
| `writablePrimary` | `true` | Verificato (≠ RS) |
| DB `omnia` | presente | Verificato |
| Collection | **57** | Verificato |

Dettaglio SoT: `docs/ops/FOUNDER-PREFLIGHT-MONGO-TOPOLOGY-DEC2.md`  
**DEC-2 PREFLIGHT: PASS.**

---

## 2. Analisi comparative A / B / C / D

### A — Replica set + `mongodump --oplog`

| Voce | Analisi |
|------|---------|
| Stato attuale | **Non applicabile** — standalone verificato |
| Requisiti | Almeno un RS (anche single-node RS ha oplog); conversione da standalone |
| Conversione | Tipicamente: init RS, eventuale restart `mongod`, cambio connection string / discovery; su Railway = modifica servizio/volume/config **commerciale** |
| Rischi | Downtime o split-brain se mal eseguito; incompatibilità plugin; scheduler attivi durante cutover; rollback difficile |
| Compatibilità Railway | **NON CERTIFICATA** qui — richiede PoC su staging pin, non su prod |
| Backup | Mode A candidata L4 *temporale*; L4 *recuperabilità* solo post EXT-003 |
| Test | Solo su ambiente sintetico / staging isolato |
| Verdetto oggi | **NON raccomandata come passo immediato** · eventuale mandato infra separato |

### B — Backup logico standalone (`mongodump` DB `omnia`)

| Voce | Analisi |
|------|---------|
| Metodo | `mongodump --db=omnia --gzip --archive=…` (EXT-001 Mode B) |
| Completezza | Tutte le collection del DB (obiettivo = 57) + metadati collection/indici nel dump |
| Coerenza | **Non PIT** cross-collection sotto write (CRM, wallet, matching, trash, GC, …) |
| Dump riuscito | = L1; +SHA/dryRun = L2; +count = L3; **≠ L4** |
| Destinazione | A1 R2 cifrato (preferita) / A2 disco Founder |
| Restore | Isolato only (EXT-003); mai primo test su prod |
| Verdetto oggi | **Raccomandata come protezione immediata PASS-P0** dopo auth EXT-001 · gap L4 dichiarato |

### C — Snapshot volume Railway

| Voce | Analisi |
|------|---------|
| Possibilità | Backup plugin/volume già osservati in UI (~16g); schedule non dimostrata |
| Garanzie provider | Tipicamente **crash-consistent** (FS/volume), non application-consistent salvo quiescenza |
| Quiescenza | fsyncLock / stop write = EXT-001C — **non** autorizzata; senza di essa ≠ app-consistent garantita |
| WiredTiger | Snapshot a caldo senza lock = rischio di pagine incomplete a livello storage in casi limite; spesso recuperabile al journal recovery — **NON CERTIFICATO** senza drill |
| Restore | Provisioning nuovo volume/servizio → montaggio → avvio mongod → verify; complesso; auth dedicata EXT-002 |
| Lock-in | Alto verso Railway |
| Verdetto oggi | **Secondo strato utile** da autorizzare e **validare con restore isolato**; non sostituto del dump off-box |

### D — Ibrida (raccomandata come *direzione*)

Combinazione proposta (non ancora certificata da test):

1. **Primario off-box:** Mode B periodico (target RPO ≤ 24h) → R2 cifrato + SHA + retention.  
2. **Secondario infra:** snapshot Railway schedulato (EXT-002) senza cancellare backup esistenti.  
3. **Terziario app:** JSONL `BACKUP_COLLECTIONS` (51/57 — **incompleto** rispetto alle 57 collection) su storage persistente se/quando verificato.  
4. **Verifica:** EXT-003 restore isolato + checklist invarianti (mensile).  
5. **Futuro opzionale:** mandato RS (A) solo dopo PoC staging.  

Compromesso: sicurezza/isolamento alti con B+A1; coerenza temporale migliorabile solo con C validato o A futuro; complessità moderata; costi R2 bassi.

**Non sufficiente per dichiarazione “DR certificato”** finché manca almeno un restore dimostrabile.

---

## 3. Coerenza dati OMNIA (codice, senza dati commerciali)

### Transazioni

Ricerca repo: **nessun** uso di `start_session` / `with_transaction` / `ClientSession` nel backend.  
**Deduzione:** invarianti cross-collection sono **applicativi**, non ACID multi-doc Mongo. Anche un PIT storage non “prova” da solo la coerenza di business senza smoke test.

### Scheduler (UTC, `sync_engine.start_scheduler`)

| Job | Trigger | Write risk su dump B |
|-----|---------|----------------------|
| publishing_daily_sync | cron daily | sync state |
| saved_searches_frequent | */5 min | notif |
| archive_daily_backup | 03:15 | lettura DB + FS |
| request_matching_nightly | 02:30 | match/notif |
| b2c_paid_listing_expire | 04:00 | status |
| b2c_listing_safety_rescan | 1h | hold |
| private_listing_request_matching | 1h | match |
| **trash_purge_daily** | **04:15** | **hard-delete** |
| **orphan_gc_daily** | **04:30** | **delete blob** |
| main_admin_transfer_expire | 15 min | status |
| reactivation_deroga_expire | 15 min | status |
| commercial_day8_suspend | 05:20 | commercial_status |
| billing_reminders_daily | 07:15 | side-effect |

Fascia ad alto rischio per Mode B: **02:30–05:30 UTC** (e job interval continui).

### Relazioni / invarianti critici (esempi)

| Dominio | Collection tipiche | Invariante |
|---------|-------------------|------------|
| Org / RBAC | `users`, `memberships`, `agencies`, `refresh_tokens` | membership attiva ↔ sessioni |
| CRM | `clients`, `properties`, `activities`, `leads` | FK logiche agency_id |
| Wallet | `credit_*`, `cc_credit_*`, `payment_transactions` | ledger coerente |
| MLS | `deals`, `mls_*`, chat | dual-agency links |
| Audit | `security_events` | append-only storico |
| Publishing | `publishing_catalog`, connections | catalog ≠ immobili |

Bak app: **51** collection in scope codice vs **57** in prod → dump completo Mongo obbligatorio per completezza.

### Idempotenza al riavvio

Lifespan: `ensure_indexes`, `seed_admin`, `seed_publishing_catalog`, `start_scheduler` — **riavvio ≠ freeze**; può scrivere di nuovo (catalog update, indici). Già documentato in forense post-incidente.

---

## 4. Requisiti sicurezza / recuperabilità (target)

1. Copia cifrata (age/gpg + SSE R2)  
2. Off-box ≠ volume Mongo / FS API  
3. Anti-delete: bucket lock / no lifecycle delete in P0  
4. Retention documentata (≥ P0+90g)  
5. SHA-256 plaintext + verify post-transfer  
6. dryRun / list collections  
7. Restore periodico isolato (EXT-003)  
8. Count ≥ 57 (o diff spiegata)  
9. Smoke invarianti post-restore  
10. Runbook emergenza  
11. RPO target ≤ 24h · RTO target 4–8h (**da misurare**)  
12. Registro ultimo restore OK  

A1/A2 come in EXT-001 v2.1 — **non creati** in questo mandato.

---

## 5. Matrice A/B/C/D

| Criterio | A RS+oplog | B Dump standalone | C Snapshot Railway | D Ibrida |
|----------|------------|-------------------|--------------------|----------|
| Coerenza temporale | Alta *se* RS+oplog+drill | Bassa–media (no PIT) | Media crash-consist. | B+C: media↑ |
| Completezza | Alta (istanza) | Alta su `omnia` (57) | Intero volume | Alta |
| RPO realistico | ≤ ore se schedulato | ≤ 24h se giornaliero | Dipende schedule UI | ≤ 24h target |
| RTO realistico | 4–8h post-drill | 4–8h post-drill | Variabile + lock-in | 4–8h target |
| Sicurezza off-box | Da costruire | Alta con R2+age | Bassa (in-provider) | Alta se B off-box |
| Restore verificabile | Sì con EXT-003 | Sì con EXT-003 | Sì se drill | Sì |
| Impatto prod | **Alto** se conversione ora | Basso (sola lettura) | Basso se no lock | Basso near-term |
| Costi | Infra + ops | ~$0,08/mese storage tipico | Piano Railway | Somma controllata |
| Lock-in | Medio | Basso (file portabile) | Alto | Bilanciato |
| Complessità | Alta | Media | Media | Media–alta |

---

## 6. Raccomandazione

### Strategia DR: **D (ibrida) — RACCOMANDATA / NON ANCORA CERTIFICATA**

**Near-term (dopo auth esplicite separate):**

1. **EXT-001 Mode B + A1** — protezione PASS-P0 (L1–L3), gap L4 dichiarato; fuori fascia trash/GC se possibile.  
2. **EXT-002** — snapshot/schedule Railway come strato 2; non cancellare backup esistenti; drill restore.  
3. **EXT-003** — restore isolato obbligatorio prima di qualsiasi claim L4 / GTM DR.  

**Non now:** conversione RS (A) · EXT-001C freeze.

### Motivazione

Standalone verificato ⇒ Mode A impossibile oggi senza cambio topologia ad alto rischio. Mode B è l’unico dump logico off-box eseguibile senza mutare prod. Snapshot aggiunge recupero infrastrutturale ma non sostituisce verifica `mongorestore`. Solo l’ibrido avvicina RPO/RTO target senza fingere L4.

### Rischi residui

- Gap L4 su ogni dump B finché non c’è RS o freeze o snapshot *dimostrato* application-consistent.  
- 6 collection oltre bak app (57−51) se si facesse affidamento al solo JSONL.  
- Scheduler continui.  
- Snapshot crash-consistent non testato.  
- RTO non misurato.  

### Prerequisiti

- Firma Founder EXT-001 (e creazione A1 se scelta).  
- Auth EXT-002 / EXT-003 separate.  
- Nessun merge #249/#250 richiesto da questo DR doc.

### Solo Founder decide

- Firmare EXT-001 Mode B ora vs attendere EXT-002.  
- Aprire mandato RS staging→prod.  
- Priorità budget R2 vs solo A2.  
- Frequenza restore drill.

---

## 7. Test in questo ciclo

| Test | Ambiente | Risultato |
|------|----------|-----------|
| Preflight Mongo commerciale | Founder console RO | **PASS** (standalone 8.0.38, 57 coll.) |
| Confronto `BACKUP_COLLECTIONS` vs 57 | Locale codice | 51 < 57 → bak app incompleto |
| Ricerca multi-doc transactions | Locale repo | Nessun match |
| mongodump / snapshot / restore | — | **NON ESEGUITI** |

---

## 8. Verdetto finale

| Voce | Stato |
|------|-------|
| DEC-2 PREFLIGHT | **PASS** |
| STRATEGIA DR | **RACCOMANDATA (D ibrida) / NON ANCORA CERTIFICATA** |
| PRODUZIONE | **INVARIATA** |
| BACKUP COMMERCIALE | **NON ESEGUITO** |
| RESTORE | **NON ESEGUITO** |
| ESTENSIONE AUTORIZZAZIONE | **NON RICHIESTA NÉ PRESUNTA** |

**STOP** — attendere decisione esplicita Founder.
