# OMNIA — DR completo e recuperabilità pre-GTM

**Data verifica fonti:** 2026-11-30 (Europe/Rome)  
**Follow-up di:** `OMNIA-DR-FINAL-ARCHITECTURE-AND-EXECUTION-PLAN.md` (HEAD partenza `fdea57a`)  
**Mandato:** sola analisi e documentazione — **nessuna operazione esterna**  
**Fonti ufficiali citate:** MongoDB Database Tools `mongodump` · Railway Volumes / Volume Backups · Cloudflare R2 Pricing  

---

## Sintesi esecutiva

**Decisione tecnica motivata:** la priorità non è “avere un file di dump”, ma **ricostruire OMNIA** (DB + media + codice + segreti referenziati + integrazioni) in modo dimostrabile, senza che un incidente o un attaccante sulla produzione cancelli anche le copie.

| Domanda | Verdetto | Certezza |
|---------|----------|----------|
| Backup completo verificato oggi? | **FAIL** | Alta (nessuna copia fresca dimostrata) |
| Restore DB dimostrato? | **NON DIMOSTRATO** | Alta |
| Restore servizio completo? | **NON DIMOSTRATO** | Alta |
| Consistenza temporale PIT? | **FAIL** su standalone online | Alta (docs MongoDB) |
| Strategia D come protezione immediata? | **PASS CON LIMITAZIONI** | Alta |
| Gap collection vs JSONL | **CHIUSO come diff** (non “6”) | Alta — AUTH-NAMES-57 PASS |
| Idoneità a *preparare* EXT-001 | **SÌ** (copertura DB nota) | Alta — dump ≠ L4 |

**Aggiornamento AUTH-NAMES-57 (2026-11-30):** lista reale acquisita.  
L’ipotesi «57−51 = 6 mancanti» era **errata**: i set non sono annidati.  
Diff automatico: **36** in entrambi · **21** in DB∉JSONL · **15** in JSONL∉DB.

**Raccomandazione:**  
1) ~~Nomi 57~~ **FATTO**.  
2) **EXT-001** dump Mode B `--db=omnia` (copre tutte le **57**) + **media** off-box — rete materiale PASS-P0.  
3) EXT-003 → EXT-002a → … (invariato).  

**Prossimo passo Founder:** decidere **Auth B** (dump) sul path A2 VeraCrypt — Auth A già **PASS**; non procedere automaticamente.

**Aggiornamento destinazione A2 (2026-12-01):** path operativo Founder PC =  
`docs/ops/EXT001-A2-WINDOWS-VERACRYPT-RUNBOOK.md` **v1.4 FINAL** · Toshiba file-container ·  
cifratura = **solo VeraCrypt** (age fuori scope A2) · A1 R2 **differita**.  
Verdetto Auth A: **PASS** (2026-12-01). Copia materiale DB off-box: **ancora assente** (dump = Auth B, non concessa).  
Auth A PASS ≠ Auth B ≠ Auth C (restore drill = EXT-003). Capacità DR pre-GTM: **invariata FAIL** finché non esiste dump L1–L3 off-box.

---

## 1. Collection — tre insiemi

### A. `BACKUP_COLLECTIONS` (51) — evidenza codice

Fonte: `backend/apps/immoweb/backup_scope.py` · usato da `backup_job.py`.

Elenco completo: agencies, users, properties, clients, client_requests, activities, leads, subscriptions, credit_wallets, credit_ledger, api_keys, groups, publishing_connections, modulistica_documents, videos, virtual_staging_jobs, b2c_purchases, b2c_visura_orders, consent_events, favorites, saved_searches, al_legal_audit, listing_inquiries, commercial_customers, memberships, cc_credit_wallets, credit_lots, credit_allocations, cc_credit_ledger, payment_transactions, invoices, commercial_main_admin_transfers, commercial_main_admin_events, commercial_reactivation_derogations, provider_flags, plan_catalog_versions, notifications, agency_invites, refresh_tokens, mls_network, mls_offers, mls_partners, mls_inventory, deals, mls_collaborations, mls_visits, mls_chat_threads, mls_chat_messages, security_events, publishing_catalog, ai_client_import_drafts.

### B. Collection nel codice (≠ C)

Inventario da operazioni Mongo (`find`/`insert`/`update`/… ) + indici in `shared/db/connection.py`: **decine** di nomi oltre A (auth tokens, MLS documents, HAL, marketing leads, social, …).  
File evidenza locale: `/opt/cursor/artifacts/dr-collection-refined.json`.  
**B non è C:** il codice può riferire collection assenti o vuote in prod; prod può avere collection legacy non referenziate.

### C. Collection commerciali Founder — AUTH-NAMES-57 **PASS**

**57** nomi acquisiti 2026-11-30 (sola lettura). Fixture: `backend/tests/fixtures/omnia_commercial_collections_auth_names_57.txt`.

### Diff automatico (non a vista)

| Insieme | N | Significato |
|---------|---|-------------|
| C ∩ A | **36** | In DB e in JSONL bak |
| C ∖ A | **21** | In DB, **escluse** dal bak JSONL |
| A ∖ C | **15** | In `BACKUP_COLLECTIONS` ma **assenti** dal DB commerciale attuale |
| Ipotesi «6 mancanti» | — | **INVALIDATA** (set non annidati) |

Test CI: `tests/test_backup_collection_classification.py` (4 passed).

### 21 in DB ma non in `BACKUP_COLLECTIONS`

| Collection | Uso codice (evidenza) | Criticità | Se persa | Ricostruibile? | In EXT-001 mongodump? |
|------------|----------------------|-----------|----------|----------------|------------------------|
| `email_verification_tokens` | `apps/core/auth.py` | **Alta** auth | Blocco verifica email | No (token) | **Sì (obbligatoria)** |
| `password_reset_tokens` | `apps/core/auth.py` | **Alta** auth | Reset password rotto | No | **Sì** |
| `login_attempts` | `shared/auth/brute_force.py` | Alta sicurezza | Perdita anti-bruteforce storico | Parziale | **Sì** |
| `credit_compensate_journal` | wallet D-193 / indici | **Alta** wallet | Compensazioni non ricostruibili | Difficile | **Sì** |
| `credit_transactions` | plan credits / assisted billing | **Alta** billing | Storico credit agency | Difficile | **Sì** |
| `mls_document_requests` | `collaborations.py` | **Alta** MLS | Richieste doc collab | No | **Sì** |
| `mls_visit_feedback` | `collaborations.py` | Alta MLS | Feedback visite | No | **Sì** |
| `mls_rating_dispute_audit` | `collaborations.py` | Media–alta MLS | Audit dispute | No | **Sì** |
| `matches` | presente in DB; **nessun** `db.matches` nel tip attuale | Media–alta (legacy?) | Dati matching storici | **NON VERIFICATO** schema | **Sì** |
| `request_match_notifications` | matching jobs | Media | Dedup notif matching | Parziale | **Sì** |
| `al_audit` | AL agent audit | Media | Audit AI | No | **Sì** |
| `al_legal_sessions` | AL legal router | Media | Sessioni legal | No | **Sì** |
| `hal_knowledge_*` (3) | HAL ingest | Media | Knowledge HAL | Re-ingest corpus | **Sì** (o esclusione documentata post-policy) |
| `lead_score_cache` | clients_smart / matches | Bassa–media | Cache score | Ricostruibile | Consigliata |
| `domain_checks` | marketing domain | Bassa–media | Check dominio | Ripetibile | Consigliata |
| `ops_alerts` | ops_alerts.py | Media ops | Alert ops | Parziale | **Sì** |
| `portal_news_cache` | portal_news | Bassa | Cache news | Ricostruibile | Consigliata |
| `property_stat_days` | listing_stats | Media B2C | Stats listing | Parziale | **Sì** |
| `rate_limit_events` | rate_limit.py | Media sicurezza | Contatori rate | Ripetibile | Consigliata |

### 15 in `BACKUP_COLLECTIONS` ma non in DB commerciale

activities, ai_client_import_drafts, b2c_visura_orders, commercial_reactivation_derogations, favorites, groups, mls_chat_messages, mls_inventory, mls_offers, mls_partners, modulistica_documents, provider_flags, publishing_connections, saved_searches, **security_events**.

**Nota critica:** `security_events` e `mls_chat_messages` sono nel bak JSONL ma **assenti** dalla lista commerciale attuale — possibili ambienti non allineati / feature non ancora popolate / rename. Dump EXT-001 del DB reale non le inventa; il JSONL le aspetta inutilmente.

### Manutenzione futura

Controllo automatico (implementato in test, **non** cambia `backup_job`): ogni collection in fixture 57 deve essere in `BACKUP_COLLECTIONS` **oppure** in `KNOWN_JSONL_GAPS`; ogni phantom bak deve restare in `BACKUP_PHANTOMS_NOT_IN_COMMERCIAL_57`. Se il DB evolve, il test fallisce finché non si aggiorna la classificazione.

### 1.4 AUTH-NAMES-57 — completata

Procedura eseguita Founder · COUNT=57 · nessuna modifica dati.

---

## 2. Cosa significa “backup completo”

### Inventario componenti

| Componente | Dove risiede | Protezione attuale | Nel mongodump `omnia`? | Recupero | Gap |
|------------|--------------|--------------------|-------------------------|----------|-----|
| Documenti Mongo DB `omnia` | Volume `mongodb-volume` | Backup UI ~16g; bak JSONL 51 coll. | **Sì** (obiettivo) | mongorestore | Nessuna copia fresca |
| Indici / options | Stesso DB | Ricreabili via `ensure_indexes` + dump metadata | Parziale (dump include indici collection) | ensure_indexes + restore | Validator/view: **NON VERIFICATO** se usati |
| Utenti/ruoli Mongo | Admin DB plugin | Variabili container | **No** (dump `--db=omnia`) | Re-provision plugin / URI | Segreti non nel dump |
| Foto immobili / media | `LOCAL_STORAGE_ROOT` tipico `/app/.media` (volume API per `RAILWAY_DEPLOY.md`) | Bak app copia media se job gira; persistenza **NON VERIFICATA** | **No** | Restore volume media o object store | **Critico** se solo dump DB |
| Documenti/allegati MLS/modulistica | Path object store / media | Come media | Meta in Mongo; blob **No** | Media + path coherency | Path orfani post-restore |
| `BACKUP_ROOT` JSONL | `/app/.backups` (volume) | Retention 7g codice | No | Non sostituto dump | Ephemeral risk |
| Env / secret refs | Railway Variables | Vault/provider | **No** | Runbook rotazione (`RAILWAY_SECURITY_ROTATION_*`) | Non mettere segreti nel backup file |
| Stripe / Resend / DNS / FE | Stripe, Resend, DNS, Vercel | Account terzi | **No** | Rebind keys + DNS + deploy FE | Dipendenza esterna |
| Immagine API / commit | Railway deploy digest | Deploy history | **No** | Redeploy SHA noto | SHA↔digest ancora gap forense |
| Scheduler | Processo API | Codice | **No** | Riavvio controllato post-smoke | Rischio doppie email/addebiti |

### Domande obbligatorie

1. **Solo `mongodump --db=omnia` basta a ricostruire il servizio?** **No.**  
2. **Fuori dal dump:** media/blob, variabili/segreti, utenti Mongo, FE, DNS, Stripe/Resend state, eventuali DB secondari (`MongoDB-mkOx` ruolo **NON VERIFICATO**; Auth A: API usa `MongoDB`).  
3. **Foto/documenti protetti separatamente?** Solo se volume media + bak job +/o object store esterni sono effettivi — **NON DIMOSTRATO** in commerciale.  
4. **Credenziali recuperabili senza chiaro nel backup?** Sì come **riferimenti** + vault Founder/provider — non come plaintext nell’archive.  
5. **Collegamento DB↔storage↔codice?** Path in documenti Mongo + `LOCAL_STORAGE_ROOT` + immagine deploy — richiede inventario path + digest.  
6. **Dipendenze che bloccano restore anche con Mongo OK:** Stripe webhook secret, Resend, DNS/TLS, FE URL, object storage keys, JWT secrets mismatch.

---

## 3. Consistenza MongoDB 8.0.38 standalone

**Fatto (docs Tools, verifica 2026-11-30):** senza `--oplog`, write durante dump ⇒ dump **non** è un singolo istante. `--oplog` solo su nodi con oplog (replica set). Standalone DEC-2 ⇒ Mode A N/A.

| # | Risposta |
|---|----------|
| 1 Anomalie | Collection A a T1, B a T2; delete mid-dump; insert parziali cross-coll |
| 2 Invarianti | membership↔session; wallet↔ledger; deal↔chat; property↔media path; trash vs live |
| 3 Disallineamenti | Esempi sopra — **inferenza** applicativa (codice senza multi-doc txn) |
| 4 Senza stop write | Solo L1–L3 possibili; L4 PIT **FAIL** |
| 5 Mitigazioni | Fascia fuori 02:30–05:30 UTC; 2 copie; smoke post-restore — **non eliminano** skew |
| 6 Consistenza più forte | RS+`--oplog` **o** quiescenza (EXT-001C) **o** (parziale) snapshot volume + recovery WiredTiger — application-consistent **NON DIMOSTRATA** da docs Railway |

**Codice:** nessun `with_transaction` / `ClientSession` trovato — **fatto repo**. Non implica assenza di problemi di consistenza — **inferenza**.

---

## 4. Strategia D — sequenza corretta

### Perché **non** snapshot-first su commerciale

Fonte Railway Volume Backups (2026-11-30):  
- Restore **solo same project + environment**.  
- Apply restore ⇒ nuovo volume montato + **Deploy** servizio.  
- **Wipe volume deletes all backups.**  
- Non documentato come application-consistent per Mongo.

Quindi un “drill snapshot” commerciale **non** è isolato e può essere operativo ad alto rischio. Dump off-box resta la copia **portabile** e indipendente dal wipe.

### Sequenza raccomandata

| Ordine | Auth | Azione | Motivo |
|--------|------|--------|--------|
| 0 | AUTH-NAMES-57 | Nomi collection | Chiude gap 6 |
| 1 | **EXT-001** | Dump Mode B + media off-box cifrati | Copia indipendente prima di tocchi Railway backup |
| 2 | **EXT-003** | Restore dump isolato + smoke | Prova recuperabilità dump |
| 3 | **EXT-002a** | Schedule/manual snapshot volume Mongo (no restore) | Secondo strato; non cancellare backup esistenti |
| 4 | **EXT-002b** | PoC restore snapshot su **staging** | Impara procedura senza prod |
| 5 | **EXT-002c** | Restore snapshot commerciale | Auth **separata** altissimo rischio |
| 6 | Mandato RS | PoC staging → piano prod | L4 strutturale |
| — | EXT-001C | Solo se Founder accetta downtime | Non default |

Ordine precedente EXT-001→EXT-003→EXT-002 **resta valido** per dump; snapshot restore commerciale **non** va accodato silenziosamente a EXT-002 create.

### A. EXT-001

- Copertura: tutte le collection `omnia` (post nomi: assert 57).  
- Media: archivio separato da `LOCAL_STORAGE_ROOT` / volume API (oggi 0 file → opzionale).  
- Consistenza: Mode B gap L4 · **non-PIT** su standalone.  
- Destinazione attuale: **A2 VeraCrypt** (`EXT001-A2-WINDOWS-VERACRYPT-RUNBOOK.md` v1.4) · A1 R2 differita.  
- Crypto a riposo A2: **solo VeraCrypt**; age/R2 SSE restano per path A1 futuro.  
- Verify: `mongorestore --dryRun` con **host/port espliciti** · confronta ns `omnia.*`.  
- Size/durata dump: **NON MISURATE** (stima runbook; dataSize ~10,92 MB).  
- Gate: Auth A (RO) → Auth B (dump) → Auth C/EXT-003 (restore isolato).

### B. EXT-002

| Voce | Documentato Railway |
|------|---------------------|
| Cosa | Snapshot CoW del volume |
| Consistenza | Non dichiarata application-consistent |
| Restore | Same project+env; staged volume + Deploy |
| Isolato | **No** per commerciale |
| Rischio wipe | Cancella tutti i backup del volume |
| Costo | Stesso $/GB volume, solo delta incrementale |

### C–D. EXT-003

Drill **separati**: (1) dump → Mongo locale/dogfood; (2) snapshot → solo staging PoC finché non c’è auth 002c.  
Successo dump ≠ successo snapshot.

### E. Verdetto D per minaccia

| Minaccia | Verdetto |
|----------|----------|
| Perdita volume | **PASS CON LIMITAZIONI** (se dump off-box + snapshot; wipe uccide snapshot) |
| Cancellazioni accidentali | **PASS CON LIMITAZIONI** (dump off-box; immutabilità R2 da configurare) |
| Corruzione logica | **PASS CON LIMITAZIONI** / skew Mode B |
| Compromissione credenziali prod | **FAIL** se backup condivide vault; **PASS CON LIMITAZIONI** se R2+age chiavi separate |
| Errore umano | **PASS CON LIMITAZIONI** |
| Indisponibilità Railway | **PASS CON LIMITAZIONI** solo con off-box + codice/FE altrove |
| Consistenza temporale | **FAIL** (Mode B) |
| Ripristino verificato | **NON DIMOSTRATO** oggi |

---

## 5. Anti-cancellazione / ransomware / compromissione

| Controllo | Target | Stato |
|-----------|--------|-------|
| Credenziali backup ≠ prod deploy token | Account CF separato / token R2 scoped | Da creare (auth) |
| Chi crea ≠ chi cancella | IAM split; preferire lock | Da progettare |
| Immutabilità | R2 bucket lock / retention | Docs CF: bucket locks disponibili |
| Versioning | Valutare su R2 | NON configurato |
| Wipe Railway | **Non** unica copia — off-box obbligatorio | Critico |
| Cifratura | TLS + age + SSE | Piano EXT-001 |
| Key recovery | Escrow Founder offline | Da definire |
| Attaccante con RAILWAY_TOKEN | Non deve avere R2 delete + age key | Separazione |

---

## 6. Runbook ripristino servizio (progetto)

1. Provision infra isolata / nuovo env.  
2. Restore Mongo da dump (preferito) o volume (002c).  
3. `ensure_indexes` / verify counts.  
4. Restore media paths; check orfani.  
5. Deploy backend **SHA noto** con env **Test**: Stripe Test, Resend intercept/disable, no prod DNS.  
6. FE pin commit.  
7. Iniettare segreti da vault Founder (non dal dump).  
8. Auth smoke (login) **prima** scheduler.  
9. **Scheduler OFF** finché smoke OK (flag/env o non avviare `start_scheduler` — richiedere mecc. se assente: **gap codice da valutare in mandato futuro**).  
10. Integrazioni in sandbox.  
11. Smoke tenant/wallet/MLS/B2C read.  
12. Solo allora riapertura e scheduler con monitor duplicati.

**Rischi riaccensione scheduler:** email duplicate, billing reminders, trash purge, matching — richiedere idempotenza/verifica lag.

---

## 7. Replica set (futuro — non prod ora)

| Voce | Nota |
|------|------|
| Vantaggio | Oplog → Mode A candidata L4 temporale |
| Limiti | L4 recuperabilità ancora vuole EXT-003; app invarianti restano |
| Railway | Volume/replica limits; PoC staging obbligatorio |
| Cutover | Downtime possibile; rollback plan; **no** conversione diretta prod |
| Alternativa più semplice | Accettare Mode B+drill per P0; object storage media off-box; snapshot schedule |

Piano separato: mandato `RS-MIGRATION` con PoC staging → auth prod.

---

## 8. RPO / RTO / scenari

| Scenario | RPO target | RTO target | Copertura | Limite | Costo ordine |
|----------|------------|------------|-----------|--------|--------------|
| **Minimo immediato** | ≤24h materiale | NON DIMOSTRATO finché no drill | Dump B + media + A1 | Gap L4 | R2 free tier spesso basta per ≪10GB |
| **Intermedio** | ≤24h | 4–8h **obiettivo** post-drill | + snapshot schedule + EXT-003 | Snapshot non isolabile in prod | Volume backup incremental Railway |
| **Pre-GTM** | ≤24h + path L4 | 4–8h **misurato** | + RS Mode A o quiete rara + L5 service drill | Costo/complessità RS | Nodi+ops **NON QUOTATI** esatti |

RPO≤24h / RTO 4–8h = **obiettivi**, non capacità attuali.

---

## 9. Costi (fonti 2026-11-30)

| Voce | Prezzo | Tipo |
|------|--------|------|
| R2 Standard storage | **$0.015/GB-mese** | Verificato CF Pricing |
| R2 egress Internet | **Free** | Verificato |
| R2 Class A/B | $4.50 / $0.36 per million | Verificato |
| R2 free tier | 10 GB-mese storage + ops | Verificato |
| Railway volume/backup | $/GB/min volume; backup CoW stesso rate | Verificato docs; **$ esatto NON QUOTATO** senza piano |
| Stima dump ≤5GB su R2 | ≪ free tier o ~$0.08 | Stima da listino |
| **Costo totale DR** | ≫ solo storage: tempo Founder, drill, eventuale RS, staging | Ipotesi operativa |

Non usare $0.08/mese come “costo DR totale”.

### Prospetto grezzo

| Scenario | Mensile storage tipico | Annuale storage tipico | Extra |
|----------|------------------------|------------------------|-------|
| Minimo | ~$0–1 (free tier) | ~$0–12 | Tempo ops |
| Intermedio | storage + backup vol. | + Railway backup delta | Drill trimestrale |
| Pre-GTM | sopra + eventuale RS | NON QUANTIFICATO | Migrazione |

---

## 10. Matrice prove L0–L6

| Livello | Prova | Evidenza | PASS | Limite |
|---------|-------|----------|------|--------|
| L0 | Inventario risorse | Questo doc + nomi 57 | Inventario chiuso | Media size NON MISURATA |
| L1 | Backup creato | exit 0 + size | File esiste | Non leggibilità |
| L2 | Integrità | SHA + dryRun + age | Integro | Non completezza 57 |
| L3 | Completezza | 57 nomi in archive | Copertura DB | Non PIT / non media |
| L4 | Restore Mongo isolato | EXT-003 report | DB up | Non servizio completo |
| L5 | Restore servizio | FE+BE+media+auth smoke | Servizio usabile isolato | Non prod cutover |
| L6 | Ripetibilità | ≥2 drill + alert missing bak | Processo sostenibile | — |

Topologia attuale: L4–L5 **raggiungibili** con dump Mode B + media (caveat skew); L4 PIT stretto **non**; L6 no oggi.

---

## 11. Autorizzazioni separate (schede)

### AUTH-NAMES-57
- Cosa: `getCollectionNames` print  
- Dove: console Mongo prod  
- Chi: Founder  
- Dati: solo nomi  
- Rischio: nullo  
- Costo: €0  
- NON: dump, export docs  

### EXT-001
- Dump `omnia` + media off-box cifrati A1  
- Founder  
- Rischio: latenza read  
- NON: restore prod, freeze, R2 se non barrato  

### EXT-002a
- Schedule/manual snapshot volume  
- NON: restore, wipe  

### EXT-002b
- Restore snapshot **staging**  

### EXT-002c
- Restore snapshot **commerciale** — auth dedicata  

### EXT-003
- Restore dump isolato + smoke (no email/Stripe live)  

### EXT-001C / RS-MIGRATION
- Schede dedicate future — non firmare ora in blocco  

---

## 12. Verdetto Q&A

1. Copertura oggi: **FAIL** (nessuna copia fresca dimostrata; JSONL 51/57; media NON VERIFICATA).  
2. Non protetto: media/blob, segreti, FE/DNS, Stripe/Resend state, 6 collection ignote nel bak, SHA↔digest.  
3. «Sei mancanti»: **INVALIDATO** — reali **21** DB∉JSONL + **15** JSONL∉DB.  
4. Recuperare DB oggi: **NON DIMOSTRATO**.  
5. Intero servizio: **NON DIMOSTRATO**.  
6. Consistenza temporale: **FAIL** (standalone online).  
7. D immediata: **PASS CON LIMITAZIONI**.  
8. Limiti D: PIT; snapshot; wipe; media; JSONL stale.  
9. Percorso: EXT-001+media → EXT-003 → EXT-002a → …  
10. Prossimo passo: **decisione Founder su firma EXT-001**.

**Verdetto complessivo recuperabilità pre-GTM:** **FAIL** (capacità attuale) · piano **PASS CON LIMITAZIONI** · **EXT-001 preparabile** (copertura) ma **non** DR certificato.

### Verdetto idoneità EXT-001 (post AUTH-NAMES-57)

| Dimensione | Stato |
|------------|--------|
| Copertura dati DB | Gap **definito**; mongodump `--db=omnia` include le **57** |
| Consistenza temporale | **Invariata** — Mode B gap L4 |
| Ripristinabilità | **Non dimostrata** finché manca EXT-003 (+ media) |
| Accettabile come protezione iniziale? | **Sì**, con accettazione Mode B + media separata + no claim L4 |
| DR certificato? | **No** |

---

## 13. Matrice test-evidenza-verdetto (questo ciclo)

| Test | Evidenza | Verdetto |
|------|----------|----------|
| Re-read piano DR precedente | `fdea57a` docs | Confermato base |
| `BACKUP_COLLECTIONS` count | codice 51 | PASS |
| Inventario media/volumes | `backup_job`, `RAILWAY_DEPLOY`, staging topology | Media fuori dump — PASS analisi |
| mongodump no-PIT | MongoDB Tools docs 2026-11-30 | PASS |
| Railway volume backup limits | docs.railway.com/volumes/backups | PASS (same env; wipe deletes) |
| R2 pricing | developers.cloudflare.com/r2/pricing | PASS listino |
| Nomi 57 / dump / restore | — | **NON ESEGUITI** |

---

## 14. Operazioni NON eseguite

Produzione · Railway CLI · Mongo commerciale · dump/restore/snapshot · R2/token · freeze · restart · merge #249/#250 · segreti · dati reali in test.

**STOP.** Attendere decisione Founder (primo: nomi collection).
