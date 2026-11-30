# EXT-001 v2 — Ultimo gate tecnico prima della firma

**Data:** 2026-11-30 Europe/Rome  
**Perimetro:** solo documentale / locale / read-only  
**Esecuzione dump / bucket / Mongo commerciale:** **NON svolta**  
**Documento aggiornato:** `docs/ops/FOUNDER-AUTH-REQUEST-COMMERCIAL-MONGO-COPY.md` (v2.1)

---

## 0. Quattro verifiche distinte (non confondere)

| Livello | Domanda | Mode B tipico (standalone + write attive) |
|---------|---------|-------------------------------------------|
| **L1 Completata** | `mongodump` exit 0 e file archive presente con size > 0? | Ottenibile |
| **L2 Leggibile** | `sha256sum -c` OK · `mongorestore --dryRun` OK? | Ottenibile |
| **L3 Completa** | Tutte le collection di `omnia` presenti nel dump (conteggio vs `listCollections` preflight)? | Ottenibile se dump finisce senza errore |
| **L4 Consistente e ripristinabile** | Un singolo point-in-time cross-collection · restore isolato dimostra uso operativo? | **Non dimostrabile** senza oplog/RS o freeze write · restore isolato = EXT-003 |

**Regola:** L1∧L2∧L3 ≠ L4.  
Per P0 “protezione dati” si può accettare L1–L3 + Mode B **solo** con accettazione esplicita del gap L4.  
Per “fiducia forense / rollback sicuro” serve L4 (Mode A, snapshot coerente, o freeze — auth separate).

---

## 1. Preflight Founder (UI + mongosh) — senza condividere credenziali

Esecutore: **Founder**. Non Cloud Agent. Non incollare URI/password in chat.

### 1.1 Solo Railway UI (zero connect)

1. Progetto **`omnia-api`** · environment **`produzione`**.  
2. Servizio **`MongoDB`** (non `MongoDB-mkDx` salvo prova).  
3. Variables: conferma nome variabile URI (tipicamente `MONGO_URL` / `DATABASE_URL`) — **apri, non screenshotare il valore**.  
4. Volume: `mongodb-volume` collegato · regione · spazio.  
5. Annotare (senza segreti): service name, environment name, orario Europe/Rome.

### 1.2 Connect Founder → interrogazioni topologia/versione

Su macchina Founder, shell **senza history** (vedi §6). Connessione via TCP Proxy Railway o strumento ufficiale Founder.

Eseguire e **annotare solo i risultati non sensibili**:

```javascript
// Versione
db.version()
// oppure
db.serverStatus().version

// Topologia (MongoDB 5+/6+/7+/8)
db.hello()
// Campi da leggere (non copiare URI):
//   - isWritablePrimary / secondary
//   - setName          → se PRESENTE ⇒ replica set (Mode A possibile)
//   - setName assente + msg standalone-like ⇒ standalone (Mode B only)
```

Se `db.hello().setName` esiste → **Mode A candidata**.  
Se non esiste → **standalone** → Mode A **non** disponibile.

Opzionale (solo Founder, output privato):

```javascript
db.getSiblingDB("omnia").getCollectionNames().length
// Non esportare la lista in ticket pubblici se contiene nomi sensibili di dominio;
// per P0 basta il conteggio + eventuale lista su foglio Founder offline.
```

### 1.3 Esito preflight da registrare (template)

| Campo | Valore (Founder) |
|-------|------------------|
| `mongod` version | ________ |
| Topologia | [ ] standalone · [ ] replica set (`setName=…`) |
| DB `omnia` esiste | [ ] sì |
| N collection (conteggio) | ________ |
| Mode ammessa | [ ] solo B · [ ] A+B |
| Ora preflight (Europe/Rome) | ________ |

---

## 2. Mode B — cosa garantisce e cosa no (con scheduler OMNIA)

Fonte Tools MongoDB: senza `--oplog`, write durante il dump ⇒ dump **non** riflette un unico istante.

### Garantisce (se exit 0)

- Copia **logica** BSON delle collection scansionate.  
- Per ogni collection, documenti letti in quella finestra di scan (coerenza **intra-collection** tipica del cursor di dump, non snapshot storage globale).  
- Indici/metadati collection inclusi nel formato dump.  
- Base per L1–L3.

### Non garantisce

- **Point-in-time** cross-collection.  
- Relazioni coerenti tra collection scritte da job diversi nello stesso intervallo (es. membership aggiornata mentre `security_events` o deals cambiano).  
- Che trash purge (04:15 UTC), orphan GC (04:30 UTC), matching (02:30 / hourly), billing, bak app (03:15 UTC) non mutino il DB **durante** il dump.  
- Equivalenza con snapshot volume o replica.  
- L4 “consistente e ripristinabile” in senso forense stretto.

### Scheduler rilevanti (codice `sync_engine.start_scheduler`)

| Job | Trigger tipico (UTC) | Rischio sul dump Mode B |
|-----|----------------------|-------------------------|
| request matching | 02:30 | write/notif |
| bak app JSONL | 03:15 | write FS (+ letture DB) |
| B2C expire | 04:00 | write status |
| **trash purge** | **04:15** | **hard-delete** |
| **orphan GC** | **04:30** | delete blob (+ metadati) |
| private listing match | hourly + catch-up boot | write |
| billing / deroga / transfer | interval | write |

**Mitigazione oraria (non freeze):** eseguire Mode B **fuori** dalle finestre 02:30–04:45 UTC e lontano da catch-up post-restart. Riduce probabilità di collisioni; **non** elimina il gap L4.

---

## 3. Copia logicamente consistente **senza** interrompere il servizio?

| Domanda | Risposta |
|---------|----------|
| È **dimostrabile** una copia L4 (PIT cross-collection) su standalone **senza** fermare write/scheduler e **senza** `--oplog`? | **No — non dimostrabile.** |
| Mode B a servizio up è utile? | Sì come **copia di protezione L1–L3**, con gap L4 accettato esplicitamente. |
| Mode A senza downtime? | Sì **se e solo se** preflight mostra replica set + dump full con `--oplog` (auth Mode A). |
| Snapshot volume Railway (EXT-002)? | Possibile alternativa più vicina a consistenza storage; **non** eseguita; richiede auth; non confondere con dump logico verificabile via `mongorestore`. |

**Conclusione dimostrata:** con i vincoli attuali (no restart, no modifica scheduler, no accesso agent, topologia non ancora letta dal Founder), **l’unica procedura eseguibile subito dopo firma è Mode B = protezione L1–L3, non L4 forense.**

---

## 4. A1 R2 — configurazione minima (nessuna creazione ora)

Checklist Founder **prima** del trasferimento (post-firma creazione):

| Requisito | Configurazione minima |
|-----------|------------------------|
| Privacy | Bucket **privato** (default R2); **nessuna** public access / custom domain sul path DR |
| Regione | **WEUR** |
| Nome | `omnia-dr-commercial` |
| Cifratura at-rest provider | AES-256 gestita da Cloudflare (automatica) |
| Cifratura client-side | **Obbligatoria:** upload solo di `*.archive.gz.age` (o `.gpg`), mai plaintext sul bucket |
| Token | R2 **Object Read & Write** (o Read only dopo upload) **scoped al solo bucket** `omnia-dr-commercial`; scadenza breve; **non** Admin Read & Write salvo setup lock |
| Accesso umano | Solo Founder; secret key registrata offline; mai vault agent / CI / repo |
| Prefisso oggetti | `p0-<YYYY-MM-DD>/` |
| Retention | Nessuna lifecycle **delete** durante P0; opzionale **bucket lock** su prefisso `p0-` (Age ≥ 90d o Indefinite) **dopo** upload verificato |
| Verifica post-upload | (1) size remoto = size locale ciphertext (2) etag/checksum client se disponibile (3) download di prova su path isolato → `sha256sum` del ciphertext = locale (4) decrypt offline → `sha256sum` plaintext = `.sha256` pre-upload |

Costo: listino ~$0,015/GB-mese; creazione bucket post-firma.

---

## 5. Protezione dump locale → upload

Ordine obbligatorio:

1. `OUTDIR` su volume già cifrato (FileVault/LUKS) · `chmod 700` · `umask 077`.  
2. `mongodump` → archive gzip **solo** in `$OUTDIR`.  
3. Subito: `sha256sum` → file `.sha256`.  
4. **Cifrare** (`age`/`gpg`) → `.age` · verificare decrypt di prova su file temporaneo cifrato-workspace poi shred.  
5. Upload **solo** `.age` + `.sha256` + `MANIFEST.json` (no URI).  
6. Verifica SHA/size remoto (§4).  
7. `shred -u` (o equivalente) del **plaintext** `.archive.gz` locale dopo verifica remota.  
8. Mai copiare plaintext in Desktop/Downloads/`/tmp`/repo/`/opt/cursor/artifacts`.

SHA-256:

| Momento | Cosa |
|---------|------|
| T0 post-dump | hash plaintext → `.sha256` |
| T1 post-age | opzionale hash del ciphertext (annotare in MANIFEST) |
| T2 post-upload | confrontare size (+ hash ciphertext se calcolato) |
| T3 post-download prova | hash ciphertext scaricato == T1 |
| T4 post-decrypt prova | hash plaintext == T0 |

---

## 6. Non esporre `MONGO_URL`

| Vettore | Contromisura |
|---------|----------------|
| History shell | `set +o history` **prima** di qualsiasi export; oppure `unset HISTFILE`; sessione dedicata chiusa a fine |
| Argv / `ps` | `--uri=...` compare in process list: usare macchina **single-user** Founder; dump breve; non lasciare sessione su host condiviso; preferire URI in env già settato e processo breve |
| File env | Se si usa file: `chmod 600`, path fuori git, shred a fine |
| Log / tee | Non `set -x`; non `echo "$MONGO_URL"`; non redirect di debug mongodump che ripeta URI |
| Artifact CI/Cursor | Vietato |
| Git | Path dump in `.gitignore` (già) |
| Chat/PR | Vietato URI e archive |

Comando sicuro-orientato (pattern):

```bash
set +o history
umask 077
# Incollare URI solo in questa riga, senza echo:
read -s MONGO_URL && export MONGO_URL   # prompt silenzioso
mongodump --uri="$MONGO_URL" --db=omnia --gzip --archive="$OUTDIR/omnia-commercial-${STAMP}.archive.gz"
EC=$?
unset MONGO_URL
set -o history
exit $EC
```

---

## 7. Criterio di accettazione (quando la copia è “pronta”)

### Accettazione **P0-protezione** (firma consapevole Mode B)

Dichiarabile **PASS-P0** solo se **tutti**:

1. Preflight topologia/versione compilato (§1.3).  
2. Mode B eseguita fuori finestre trash/orphan se possibile.  
3. `mongodump` exit 0.  
4. Archive size > 0 e stabile.  
5. SHA-256 plaintext registrato.  
6. `mongorestore --dryRun` exit 0 sul plaintext (prima della shred).  
7. Conteggio collection dump ≥ conteggio preflight (o diff documentata).  
8. Ciphertext su A1 (o A2) · verifica size/hash post-transfer.  
9. Plaintext locale shreddato.  
10. MANIFEST senza segreti firmato dal Founder (ora Europe/Rome).

### Accettazione **L4 / forense** (non inclusa in Mode B solo)

PASS-L4 solo se **in più**: Mode A+`--oplogReplay` su restore isolato **oppure** snapshot EXT-002 validato **oppure** freeze write autorizzato + dump — e **EXT-003** restore isolato riuscito con smoke applicativo.

---

## 8. Alternative se Mode B non basta (non eseguite)

| ID | Alternativa | Consistenza | Impatto servizio | Auth |
|----|-------------|-------------|------------------|------|
| **EXT-001 Mode A** | `mongodump --oplog` full (no `--db`) se RS | L4 candidata | Basso (solo lettura + oplog) | Firma Mode A dopo preflight RS |
| **EXT-002** | Snapshot/backup plugin Railway volume | Dipende da meccanismo piattaforma | Basso–medio | Nuova auth; non cancella backup ~16g |
| **EXT-001C freeze** | `fsyncLock` o stop job via config/restart | L4 più vicina | **Alto** (write bloccate / lifespan) | Auth esplicita ad alto rischio — **non** raccomandata pre-copia |
| **A2 bridge** | Dump Mode B su disco cifrato subito, poi A1 | Come Mode B | Basso | Se A1 bucket non ancora pronto |

---

## 9. Decisione esatta richiesta al Founder

Barrare **una** strada:

**□ DEC-1 — Firmo EXT-001 v2.1 Mode B + A1**  
Accetto copia **PASS-P0 (L1–L3)**, gap L4 consapevole. Autorizzo creazione bucket R2 WEUR `omnia-dr-commercial` privato + token scoped + upload solo ciphertext. Esecutore: Founder. Nessun restore prod / restart / merge.

**□ DEC-2 — Preflight topologia prima di firmare il dump**  
Eseguo solo §1 (versione + `db.hello()`). Se RS → firmo Mode A. Se standalone → torno a DEC-1 o DEC-3.

**□ DEC-3 — Voglio L4 prima del dump logico**  
Non firmo Mode B come “copia di fiducia piena”. Valuto EXT-002 snapshot e/o Mode A; dump Mode B al massimo come protezione intermedia su A2.

**□ DEC-4 — Non firmare ancora**  
Mantengo freeze decisionale; nessuna operazione esterna.

---

## 10. Stop

Nessun bucket creato · nessun token emesso da Cursor · nessun accesso Mongo commerciale · nessun mongodump/snapshot/restore/deploy/restart/rollback/merge.
