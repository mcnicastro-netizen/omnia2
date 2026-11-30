# DEC-2 — Preflight topologia / versione Mongo commerciale

**Decisione Founder:** DEC-2 (2026-11-30 Europe/Rome)  
**Esecutore:** **solo Founder** (interfaccia / macchina propria)  
**Cloud Agent:** prepara istruzioni · **non** si connette · **non** riceve URI/password  

---

## Autorizzato

- Lettura UI Railway del progetto commerciale (identità servizio/volume).  
- Connessione **Founder** a Mongo (TCP Proxy / tool ufficiale) **solo** per interrogazioni sotto.  
- Annotazione di risultati **non sensibili** (versione, topologia, conteggio).

## Non autorizzato (invariato)

mongodump · bucket R2 / token · snapshot · modifica scheduler/DB/servizi/variabili · restart · deploy · rollback · restore · merge #249/#250 · condivisione URI/credenziali in chat/PR/agent.

---

## A. UI Railway (2 minuti)

1. Apri progetto **`omnia-api`** · environment **`produzione`**.  
2. Conferma servizio **`MongoDB`** (non usare `MongoDB-mkDx` salvo prova).  
3. Conferma volume **`mongodb-volume`**.  
4. Variables: individua la variabile URI (`MONGO_URL` / equivalente) — **aprila solo localmente, non screenshotare il valore, non incollarlo in chat**.  
5. Annota ora inizio (Europe/Rome).

---

## B. Shell Founder (anti-leak)

```bash
set +o history
# Connetti con il tuo strumento abituale (mongosh via proxy Railway).
# Non usare echo / set -x / tee verso file nel repo.
```

Incolla l’URI **solo** nel client mongosh (o `read -s` in env locale).  
Chiudi la sessione e `unset` a fine prova.

---

## C. Comandi (output da tenere privato; in chat solo il template §D)

```javascript
// 1) Versione
db.version()

// 2) Topologia
db.hello()
// Leggi SOLO:
//   - setName          → stringa presente = replica set
//   - isWritablePrimary / secondary
//   - msg (se presente)

// 3) DB applicativo
db.getSiblingDB("omnia").getCollectionNames().length

// Opzionale (resta offline sul tuo foglio):
// db.serverStatus().storageEngine.name
// db.hello().me   // hostname interno — NON incollare in chat se contiene hint sensibili
```

**Interpretazione:**

| Esito `db.hello()` | Topologia | Implicazione |
|--------------------|-----------|--------------|
| `setName` **presente** | Replica set | Mode A (`--oplog`) **valutabile** |
| `setName` **assente** | Standalone (tipico) | Mode A **non** disponibile; L4 richiede altra auth |

---

## D. Template risultati da restituire a Cursor (solo questi campi)

Copia in chat **esattamente** questo blocco, compilato. **Niente URI, password, host:port, connection string.**

```text
DEC-2 PREFLIGHT RESULT
date_europe_rome: YYYY-MM-DD HH:MM
railway_project: omnia-api
railway_env: produzione
mongo_service_confirmed: yes|no
volume_mongodb_volume_confirmed: yes|no
mongod_version: (es. 7.0.x / 8.0.x)
topology: standalone | replica_set
replica_set_name_present: yes|no
# se replica_set: setName_length_only: N   (solo lunghezza, non il nome se preferisci privacy)
is_writable_primary: yes|no|unknown
db_omnia_exists: yes|no
collection_count_omnia: N
notes_non_secret: (fascia oraria, errori senza dettagli credenziali)
```

---

## E. Dopo il preflight (Cursor — senza eseguire nulla)

Con il blocco §D, Cursor aggiornerà la **decisione tecnica documentata** tra:

1. **Mode A** (se RS) — garanzie/limiti/`--oplog` · auth dedicata  
2. **Mode B** (PASS-P0 L1–L3, gap L4) — solo se accettato consapevolmente  
3. **Alternativa L4** (EXT-002 snapshot / altro) — rischi e impatto · **senza** EXT-001C finché non valutato a parte  

Poi **STOP** fino a nuova autorizzazione esplicita (nessun dump automatico).

---

## F. Stop immediato se

- Ambiente non è chiaramente `produzione` commerciale `omnia-api`  
- Dubbio di essere su staging / `MongoDB-mkDx` / DB non `omnia`  
- Qualsiasi tool chiede di “salvare URI nel repo” o vault agent  

In dubbio: **non procedere** e segnalare solo il dubbio (senza segreti).
