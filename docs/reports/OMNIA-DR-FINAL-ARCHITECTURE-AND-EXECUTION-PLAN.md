# OMNIA — Piano DR definitivo: backup, consistenza e ripristino

**Data:** 2026-11-30 Europe/Rome  
**Tipo:** progettazione e documentazione — **nessuna operazione esterna**  
**HEAD di partenza:** `4393065`  
**Contesto:** DEC-2 PASS · MongoDB **8.0.38 standalone** · DB `omnia` · **57** collection · bak app **51**  

---

## Sintesi esecutiva

**Oggi OMNIA non dispone di un backup completo e verificato, né di un ripristino affidabile dimostrato.**

Su topologia **standalone**, un `mongodump` con l’applicazione che scrive **non** produce un point-in-time cross-collection. Due copie (dump + snapshot) **non** creano da sole consistenza temporale: possono entrambe essere internamente “valide” ma **non allineate** sullo stesso istante logico.

**Raccomandazione motivata (non certificata da test):**

1. **Immediato (protezione materiale, PASS-P0):** EXT-001 Mode B off-box cifrato (A1 R2) + criteri L1–L3 — accettando gap L4.  
2. **Subito dopo:** EXT-003 restore isolato sul dump (prova recuperabilità operativa).  
3. **Strato 2:** EXT-002 snapshot Railway schedulato + drill — complemento, non PIT applicativo garantito.  
4. **Per L4 prima del GTM:** mandato dedicato a **replica set** (PoC staging → prod) per abilitare `--oplog`, **oppure** procedura di quiescenza scritture (EXT-001C) solo con analisi impatto separata — **non** raccomandata come default.

**Prossimo singolo passo Founder:** ~~nomi 57~~ **FATTO** (AUTH-NAMES-57).  
Decidere se concedere **Auth A** sul path A2 VeraCrypt  
(`docs/ops/EXT001-A2-WINDOWS-VERACRYPT-RUNBOOK.md` **v1.4 FINAL**) — **non** Auth B/dump finché Auth A non è PASS.  
A1 R2 resta differita. Capacità DR materiale: **ancora assente** finché non esiste archive off-box.

**Verdetto globale DR oggi:** **FAIL** (backup completo verificato) / ripristino **NON DIMOSTRATO** / strategia D **PASS CON LIMITAZIONI** come direzione, **non** come DR certificato.

### Addendum AUTH-NAMES-57 (2026-11-30)

Lista reale acquisita. Diff automatico vs `BACKUP_COLLECTIONS` (51):

- **36** in entrambi  
- **21** in DB ma non in JSONL (non «6»)  
- **15** in JSONL ma non in DB commerciale  

L’aritmetica 57−51=6 è **fuorviante**.  
EXT-001 `mongodump --db=omnia` copre comunque le **57** reali; il gap JSONL resta un problema del bak app.  
Dettaglio: `OMNIA-DR-COMPLETE-RECOVERY-AND-GTM-READINESS.md` §1 aggiornato · test `test_backup_collection_classification.py`.

---

## 1. Consistenza del backup — risposte non ambigue

Fonte: MongoDB Database Tools (`mongodump` docs): *Without `--oplog`, if there are write operations during the dump, the dump will not reflect a single moment in time.*  
`--oplog` richiede membro di replica set; **standalone DEC-2 ⇒ non disponibile**.

| # | Domanda | Risposta |
|---|---------|----------|
| 1 | Il dump può contenere dati validi ma di momenti diversi? | **Sì.** Collection dumpate prima/dopo possono riflettere stati diversi. |
| 2 | Inconsistenze tra collection collegate? | **Sì, possibili.** Esempi: `memberships` aggiornata mentre `refresh_tokens`/`users` riflettono stato precedente; `deals` vs `mls_chat_*`; wallet ledger vs wallet saldo; property soft-delete vs trash purge mid-dump; `security_events` append vs azione non ancora dumpata. |
| 3 | Garanzie reali di `mongodump` qui | Export BSON **per collection** scansionata; metadati/indici collection; exit 0 ⇒ processo completato **non** ⇒ PIT. Su standalone: **nessun** replay oplog. |
| 4 | Opzioni che riducono rischio **senza** fermare il servizio | (a) Fascia oraria fuori trash/GC (02:30–05:30 UTC); (b) dump più breve/archivio; (c) snapshot volume come seconda linea crash-consistent (**NON** = app-consistent dimostrata); (d) **non** risolvono PIT. |
| 5 | Rischi residui | Cross-collection skew; hard-delete mid-dump; job interval; assenza multi-doc transaction nel codice ⇒ invarianti solo applicative. |
| 6 | Dichiarare backup consistente e recuperabile senza fermare write? | **No, non dimostrabile** come L4 su standalone senza `--oplog`. Si può dichiarare **PASS-P0 (L1–L3)** con gap L4 esplicito. Manca: oplog/RS **oppure** quiescenza write dimostrata **oppure** snapshot application-consistent dimostrato + drill. |

**Due copie indipendenti (dump + snapshot) non equivalgono a un backup affidabile PIT:** possono condividere lo stesso tipo di skew temporale o skew diversi.

---

## 2. Collection: bak app 51 vs DB 57

### 2.1 Gap quantitativo

| Voce | N |
|-----|---|
| Collection in DB `omnia` (Founder DEC-2) | **57** |
| `BACKUP_COLLECTIONS` (codice) | **51** |
| Escluse dal bak app | **6** |

### 2.2 Le sei mancanti — nomi

**NON DIMOSTRATO.** Senza output Founder di `db.getCollectionNames()` non è lecito inventare i sei nomi.  
Candidati ad alta priorità **dal codice** (usati, **non** in `BACKUP_COLLECTIONS`) — da **verificare** contro la lista reale, non affermati come le sei:

| Candidato (codice) | Criticità stimata | Perché rilevante |
|--------------------|-------------------|------------------|
| `email_verification_tokens` | Alta (auth) | Indici in `connection.py` |
| `password_reset_tokens` | Alta (auth) | Idem |
| `login_attempts` | Media–alta | Brute-force / sicurezza |
| `mls_document_requests` | Alta (MLS) | Collaborazioni |
| `mls_document_artifacts` | Alta (MLS) | Documenti collab |
| `mls_visit_feedback` | Media–alta | Visite |
| `credit_compensate_journal` | Alta (wallet) | Indici wallet |
| `lead_score_cache` | Bassa–media | Cache |
| … | … | Altri ~40 usati in codice fuori bak |

Elenco completo candidati codice∉bak: artifact `/opt/cursor/artifacts/dr-collection-refined.json`.

### 2.3 Matrice `BACKUP_COLLECTIONS` (51)

| Collection | Inclusa bak app | Criticità | Se esclusa | Azione |
|------------|-----------------|-----------|------------|--------|
| agencies | sì | alta | perdita org | tenere; coprire anche via mongodump |
| users | sì | alta | auth rotta | idem |
| properties | sì | alta | inventario perso | idem |
| clients | sì | alta | CRM perso | idem |
| client_requests | sì | media | richieste perse | idem |
| activities | sì | media | storico CRM | idem |
| leads | sì | media | pipeline | idem |
| subscriptions | sì | alta | billing | idem |
| credit_wallets | sì | alta | wallet agency | idem |
| credit_ledger | sì | media | audit wallet | idem |
| api_keys | sì | media | integrazioni | idem |
| groups | sì | media | ACL gruppi | idem |
| publishing_connections | sì | media | portali | idem |
| modulistica_documents | sì | media | documenti | idem |
| videos | sì | media | media meta | idem |
| virtual_staging_jobs | sì | media | VS jobs | idem |
| b2c_purchases | sì | media | B2C | idem |
| b2c_visura_orders | sì | media | B2C | idem |
| consent_events | sì | media | privacy | idem |
| favorites | sì | media | B2C | idem |
| saved_searches | sì | media | B2C | idem |
| al_legal_audit | sì | media | audit legale | idem |
| listing_inquiries | sì | media | lead portale | idem |
| commercial_customers | sì | alta | CC | idem |
| memberships | sì | alta | RBAC | idem |
| cc_credit_wallets | sì | alta | wallet CC | idem |
| credit_lots | sì | alta | lotti | idem |
| credit_allocations | sì | alta | allocazioni | idem |
| cc_credit_ledger | sì | alta | ledger CC | idem |
| payment_transactions | sì | alta | pagamenti | idem |
| invoices | sì | media | fatture | idem |
| commercial_main_admin_transfers | sì | alta | transfer admin | idem |
| commercial_main_admin_events | sì | alta | audit admin | idem |
| commercial_reactivation_derogations | sì | alta | deroga | idem |
| provider_flags | sì | media | feature flags | idem |
| plan_catalog_versions | sì | media | catalogo piani | idem |
| notifications | sì | media | notif | idem |
| agency_invites | sì | media | invite | idem |
| refresh_tokens | sì | alta | sessioni | idem |
| mls_network | sì | media | rete MLS | idem |
| mls_offers | sì | media | offerte | idem |
| mls_partners | sì | media | partner | idem |
| mls_inventory | sì | media | inventory | idem |
| deals | sì | alta | trattative | idem |
| mls_collaborations | sì | alta | collab | idem |
| mls_visits | sì | alta | visite | idem |
| mls_chat_threads | sì | alta | chat | idem |
| mls_chat_messages | sì | alta | messaggi | idem |
| security_events | sì | alta | audit security | idem |
| publishing_catalog | sì | alta | catalogo portali | idem |
| ai_client_import_drafts | sì | alta | draft AI | idem |

### 2.4 Il JSONL è protezione completa?

**No.** Dimostrazione: 51 &lt; 57; inoltre JSONL ≠ indici/system state completi di `mongodump`; `BACKUP_ROOT` commerciale persistente **NON VERIFICATO**.

---

## 3. Strategia D ibrida — esame

### A. Dump MongoDB off-box (Mode B)

| Aspetto | Valutazione |
|---------|-------------|
| Copertura | Potenziale **57/57** se `--db=omnia` completo |
| Consistenza | **Non PIT** sotto write |
| Integrità archivio | SHA-256 + cifratura client-side |
| Leggibilità | dryRun + restore isolato |
| Ruolo | Rete di sicurezza materiale / portabilità off-box |

### B. Snapshot Railway

| Aspetto | Valutazione |
|---------|-------------|
| Garanzie | Tipicamente **crash-consistent** volume — **NON DIMOSTRATO** application-consistent senza quiescenza |
| PIT | Istante storage, non necessariamente coerente con invarianti app |
| Restore | Nuovo volume/servizio; lock-in Railway |
| Ruolo | Secondo strato infra; non sostituto dump verificabile con `mongorestore` |

### C. Restore drill isolato (EXT-003)

Obbligatorio per qualsiasi claim oltre L2. Ambiente sintetico, zero prod. Smoke: login, membership, property read, wallet read-only checks, MLS read.

### D. Combinata

Dump + snapshot **migliorano resilienza** (diversi failure mode) ma **non risolvono** da soli lo skew temporale Mode B.  
**Conclusione:** D è la **direzione corretta** per protezione + verifica, **insufficiente** a certificare L4 senza RS/oplog o quiescenza o prove straordinarie.

---

## 4. Livelli L1–L4

| Livello | Procedura | Evidenza | PASS | Non dimostra |
|---------|-----------|----------|------|--------------|
| **L1** | mongodump exit 0; size&gt;0 | log exit + size | Completamento comando | Leggibilità, completezza, PIT |
| **L2** | SHA-256; age/gpg; dryRun | `.sha256`, ciphertext, dryRun log | Integrità file | 57 collection, business OK |
| **L3** | Confronta N collection dump vs 57; indici | manifest counts | Copertura DB | PIT, invarianti runtime |
| **L4** | Restore isolato + smoke invarianti | report EXT-003 | Recuperabilità operativa | Perfetto PIT forense se dump era Mode B |

Exit 0 da solo = **non** certificazione.

---

## 5. RPO / RTO

| Metrica | Significato | Stato attuale | Target proposto (da **decidere** Founder) | Misura |
|---------|-------------|---------------|-------------------------------------------|--------|
| **RPO** | Dati che si accettano di perdere | Effettivo ≫ 24h (backup UI ~16g) | ≤ **24h** protezione materiale; L4 schedulata ≤ 24h solo post-RS o procedura quiete | Timestamp ultimo dump/snapshot **verificato** |
| **RTO** | Tempo per ripristinare servizio | **NON DIMOSTRATO** | **4–8h** obiettivo operativo post-drill | Cronometro EXT-003 + runbook |

Limite standalone: RPO “forense PIT continuous” **non** raggiungibile con solo mongodump online senza oplog.

---

## 6. Confronto alternative

| Alternativa | Consistenza | Rischio ops | Disponibilità | Complessità | Costi | Recuperabilità dimostrabile |
|-------------|-------------|-------------|---------------|-------------|-------|------------------------------|
| Dump B no stop write | L1–L3; gap L4 | Basso | Alta | Media | Basso (R2) | Dopo EXT-003 (con caveat skew) |
| Snapshot Railway | Crash-consist. tipica | Basso–medio | Alta | Media | Piano Railway | Solo post-drill EXT-002/003 |
| Ibrida D | Come sopra, non PIT magic | Basso | Alta | Media–alta | Somma | Migliore coverage failure mode |
| Migrazione RS futura | Abilita Mode A / L4 candidata | **Alto** in prod | Possibile downtime cutover | Alta | Infra+ops | Alta **dopo** PoC+drill |
| Quiescenza / fsyncLock | L4 più vicina | **Alto** | Write bloccate | Media | Tempo ops | Alta se eseguita bene |

**Non** raccomandare RS conversion o EXT-001C **ora** senza mandato impatto dedicato.  
**Sì** raccomandare B+A1 come primo passo **operativo** di protezione, con onestà sul gap L4.

---

## 7. Costi e dipendenze

| Voce | Stima | Natura |
|------|-------|--------|
| R2 storage ≤5 GB | ~**$0,015/GB-mese** → ≈ **$0,08/mese** | Listino pubblico verificato (ordine di grandezza) |
| R2 egress | **$0** listino | Verificato listino |
| Creazione bucket | $0 fisso tipico | Ipotesi provider; attivazione = auth |
| Snapshot Railway | Incluso/extra piano — **NON QUOTATO** qui | Da UI/piano Founder |
| Ambiente restore isolato | Tempo ops + eventuale Mongo staging già esistente | Ipotesi: riuso staging pin D7 |
| Conversione RS | Non quotata; dominante = rischio/downtime | NON DIMOSTRATO costo $ |

Nessuna risorsa creata in questo mandato.

---

## 8. Piano operativo (solo dopo auth separate)

| Step | Prereq | Responsabile | Auth | Azione | Rischio | Verifica | Done when | Stop if |
|------|--------|--------------|------|--------|---------|----------|-----------|---------|
| 0 | DEC-2 | Founder | nessuna nuova | `getCollectionNames` nomi only | nullo | lista 57 nomi | gap 6 chiuso | dubbio ambiente |
| 1 | Step 0 consigliato | Founder | **EXT-001** | Mode B dump + A1 age | latenza read | L1–L3 | PASS-P0 | errori dump / spazio |
| 2 | Step 1 L2+ | Founder/ops | **EXT-003** | Restore isolato + smoke | basso (isolato) | report smoke | L4 *operativa* caveat Mode B | fail smoke critico |
| 3 | Freeze decisionale | Founder | **EXT-002** | Snapshot schedule | basso | snapshot id + drill | strato 2 OK | overwrite backup vecchi |
| 4 | PoC staging | Team+Founder | mandato RS | Valutare 1-node RS | alto in prod | PoC staging PASS | Mode A abilitata | fail PoC |
| 5 | Solo se Founder | Founder | **EXT-001C** separata | Quiescenza | **alto** | L4 stretta | — | qualsiasi dubbio |

Auth **non** sono transitive.

---

## 9. Verdetto finale obbligatorio

| Domanda | Risposta |
|---------|----------|
| 1. Backup completo e verificato oggi? | **No** → verdetto **FAIL** |
| 2. Ripristino affidabile dimostrato? | **No** → **NON DIMOSTRATO** |
| 3. Strategia D sufficiente? | **Direzione sì, certificazione no** → **PASS CON LIMITAZIONI**; richiede EXT-001/002/003 + percorso L4 (RS o quiete) |
| 4. Soluzione raccomandata? | **D ibrida con priorità EXT-001 Mode B (PASS-P0) → EXT-003 → EXT-002; L4 GTM via mandato RS (preferito) o EXT-001C (solo se accettato downtime)** |
| 5. Prossimo singolo passo Founder? | **(1) Inviare nomi delle 57 collection; (2) decidere firma EXT-001 Mode B+A1 come rete materiale** |
| 6. Rischi aperti pre-GTM? | Nessuna copia fresca; gap L4; 6 collection ignote nel bak app; snapshot non drillato; RTO non misurato; standalone senza oplog |

### Verdetti sintetici

| Area | Verdetto |
|------|----------|
| Backup completo verificato | **FAIL** |
| Restore affidabile | **NON DIMOSTRATO** |
| Strategia D come architettura | **PASS CON LIMITAZIONI** |
| Prontezza GTM lato DR | **FAIL** |

---

## Decisioni richieste al Founder

1. Condividere **solo nomi** `getCollectionNames` (57).  
2. Firmare o meno **EXT-001** Mode B + creazione A1.  
3. Sequenza **EXT-003** dopo primo dump.  
4. Autorizzare studio/esecuzione **EXT-002**.  
5. Aprire o meno mandato **RS** (L4 strutturale).  
6. **Non** autorizzare EXT-001C senza paper di impatto.

---

## Operazioni NON eseguite (questo mandato)

Railway CLI · Mongo commerciale · mongodump/restore · snapshot · R2/token · fsyncLock · stop scheduler · restart/deploy · merge #249/#250 · rollback · dati reali in test.

**STOP** — attendere decisione Founder.
