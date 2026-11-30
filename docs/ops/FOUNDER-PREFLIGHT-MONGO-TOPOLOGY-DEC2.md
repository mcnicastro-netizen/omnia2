# DEC-2 — Preflight topologia / versione Mongo commerciale

**Decisione Founder:** DEC-2 (2026-11-30 Europe/Rome)  
**Esecutore preflight:** Founder (console servizio MongoDB Railway)  
**Cloud Agent:** documentazione · **nessuna** connessione · **nessun** segreto ricevuto  

**Stato preflight:** **PASS** (evidenze Founder recepite)  
**Dump / snapshot / restore:** **NON eseguiti** · **NON autorizzati** da DEC-2  

SoT decisione DR: `docs/reports/DEC2-DR-STRATEGY-DECISION-2026-11-30.md`

---

## 1. Contesto

| Campo | Valore |
|-------|--------|
| Data | 2026-11-30 (Europe/Rome) |
| Mandato | Completamento DEC-2 — solo lettura / documentazione |
| Progetto Railway | `omnia-api` |
| Environment | `produzione` |
| Servizio | `MongoDB` |
| UI collaterale | Etichetta Railway «1 Replica» = **istanza servizio** (NON = replica set MongoDB) |

---

## 2. Evidenze osservate direttamente (Founder)

Verifica con comandi di **sola lettura** dopo connessione autenticata alla console del container MongoDB. Nessun dump, modifica, cancellazione o restore.

| Controllo | Evidenza | Esito |
|-----------|----------|-------|
| Servizio | `omnia-api` / `produzione` / `MongoDB` | Identificato |
| Server MongoDB | `8.0.38` | Verificato |
| Mongosh | `2.14.2` | Verificato |
| Connessione | `127.0.0.1:27017` nel container MongoDB | Riuscita |
| Autenticazione | Credenziali root già presenti nelle variabili del container | Riuscita |
| Topologia | `standalone` | Verificata |
| Replica set | `setName` assente | Non configurato |
| `writablePrimary` | `true` | Verificato |
| Database `omnia` | Presente | Verificato |
| Numero collection | `57` | Verificato |

**Precisazione:** `writablePrimary: true` su standalone indica nodo scrivibile; **non** implica replica set.

Segreti (password, URI, token, valori env): **non** registrati in questo documento.

---

## 3. Metodo di verifica

1. Identificazione servizio in UI Railway (produzione).  
2. Console / sessione nel container MongoDB.  
3. `mongosh` locale al container → `127.0.0.1:27017`.  
4. Interrogazioni read-only (`db.version` / `db.hello` / conteggio collection su `omnia`).  

---

## 4. Limiti delle evidenze

| Limite | Classificazione |
|--------|-----------------|
| Nessuna misura size DB / tempo dump | NON VERIFICATO |
| Nessun elenco nominativo delle 57 collection in repo SoT | NON VERIFICATO in chat (conteggio sì) |
| Ruolo di `MongoDB-mkDx` | NON VERIFICATO (non usato in questo preflight) |
| Persistenza `BACKUP_ROOT` API | NON VERIFICATO |
| Coerenza bit-a-bit documenti CRM | NON VERIFICATO (richiede copia + analisi) |
| Significato esatto backup Railway UI ~16g | NON VERIFICATO in questo ciclo |
| «1 Replica» UI Railway | DEDUZIONE: cardinality servizio ≠ RS Mongo |

---

## 5. Conseguenze tecniche (deduzioni)

| Deduzione | Base |
|-----------|------|
| Mode A `mongodump --oplog` **non disponibile** sullo stato attuale | `setName` assente · standalone |
| Mode B = dump logico senza PIT cross-collection sotto write | Docs MongoDB Tools + topologia |
| Conversione a replica set = **modifica infrastrutturale commerciale** | Fuori DEC-2; richiede mandato dedicato ad alto rischio |
| Bak app JSONL (`BACKUP_COLLECTIONS` = 51 nomi) **≠** completezza delle 57 collection | Confronto codice locale vs conteggio Founder |

---

## 6. Decisioni DR ancora necessarie (Founder)

1. Accettare protezione immediata **Mode B / PASS-P0 (L1–L3)** verso A1 R2? (EXT-001)  
2. Autorizzare valutazione/esecuzione **EXT-002** snapshot Railway come secondo strato?  
3. Aprire mandato separato per **conversione RS** (strada verso Mode A) — non ora senza analisi impatto?  
4. Programmare **EXT-003** restore isolato prima di dichiarare L4?  
5. **Non** autorizzare EXT-001C (fsyncLock/stop scheduler) senza valutazione dedicata.  

---

## 7. Istruzioni storiche pre-esito

Le sezioni operative A–F sotto restano come runbook riusabile; l’esito §2 **sostituisce** lo stato «in attesa».

### Autorizzato / non autorizzato (invariato per nuovi interventi)

**Sì:** solo quanto già fatto (read-only Founder).  
**No:** mongodump · R2 create · snapshot · freeze · restart · deploy · rollback · restore · merge #249/#250 · segreti in chat.

### Template risultati (archivio)

```text
DEC-2 PREFLIGHT RESULT
date_europe_rome: 2026-11-30 (ora Founder)
railway_project: omnia-api
railway_env: produzione
mongo_service_confirmed: yes
volume_mongodb_volume_confirmed: (UI — confermato nel contesto incidente)
mongod_version: 8.0.38
topology: standalone
replica_set_name_present: no
is_writable_primary: yes
db_omnia_exists: yes
collection_count_omnia: 57
notes_non_secret: mongosh 2.14.2; connect 127.0.0.1:27017 in-container; read-only
```

---

## 8. AUTH-NAMES-57 — solo nomi (nessun dato)

Nella stessa console mongosh (come DEC-2):

```javascript
db.getSiblingDB("omnia").getCollectionNames().sort().forEach(c => print(c))
print("COUNT=" + db.getSiblingDB("omnia").getCollectionNames().length)
```

Incollare in chat **solo** l’elenco nomi + `COUNT=…`.  
Non stampare documenti, URI, password. Non eseguire dump.
