# RICHIESTA AUTORIZZAZIONE FOUNDER — Copia fresca MongoDB commerciale (EXT-001 v2)

**Stato:** IN ATTESA DI APPROVAZIONE ESPLICITA (pre-firma verificata 2026-11-30)  
**Versione:** 2 — destinazione concreta · coerenza mongodump · anti-leak · abort  
**Esecutore:** **Founder** (o operatore designato su macchina controllata) — **non** Cloud Agent  
**Report pre-firma:** `docs/reports/EXT001-PRE-SIGN-VERIFICATION-2026-11-30.md`

---

## 0. Cosa autorizza questa firma (e cosa no)

**Autorizza (solo dopo firma):** esecuzione di `mongodump` del DB commerciale `omnia` verso la destinazione nominata sotto, con verifica checksum/dry-run **sul file**, senza restore su produzione.

**Non autorizza:** restore commerciale · restart/redeploy/rollback · modifica variabili/volumi · snapshot Railway (EXT-002 separato) · attivazione bucket se non già esistente · merge #249/#250 · accesso Cloud Agent al Mongo.

Se il bucket R2 indicato **non esiste ancora**, la creazione del bucket è **acquisto/attivazione servizio** → richiede riga esplicita nella firma (opzione A1) oppure usare prima l’alternativa A2 (disco Founder cifrato, €0).

---

## 1. Destinazione off-box concreta (scelta raccomandata)

### Opzione A1 — Cloudflare R2 (raccomandata, allineata a stack OMNIA)

| Campo | Valore proposto |
|-------|-----------------|
| Provider | **Cloudflare R2** (S3-compatible) |
| Bucket | `omnia-dr-commercial` (nome esatto da creare **solo** se firmato) |
| Regione | **WEUR** (Western Europe) — indipendente da Railway US East / `mongodb-volume` |
| Oggetto tipico | `r2://omnia-dr-commercial/p0-2026-11-30/omnia-commercial-<STAMP>.archive.gz` (+ `.sha256` + `MANIFEST.json`) |
| Cifratura at-rest | SSE R2 (default provider) **+** cifratura client-side obbligata: `age` o `gpg -c` sul file **prima** dell’upload |
| Accesso | API token Cloudflare **scoped solo a quel bucket** (Object Read/Write); titolare: Founder; **zero** token in vault agent / CI / repo |
| Pubblico | Bucket **privato**; nessuna custom domain pubblica sul path DR |
| Retention | Conservare almeno fino a chiusura P0 + **90 giorni**; no lifecycle delete automatico durante P0 |
| Costo stimato (listino pubblico) | Storage **~$0,015 / GB-mese** → per ≤5 GB ≈ **~$0,08/mese**; Class A write trascurabile per 1–2 oggetti; **egress $0**. Creazione bucket: senza costo fisso oltre storage. *Fonte:* listino R2 / `docs/audit/OMNIA_S3_METER_ECONOMIA.md`. |
| Attivazione | **Non eseguita** da Cursor. Se bucket assente: firmare anche “creo bucket R2 WEUR `omnia-dr-commercial`”. |

### Opzione A2 — Disco Founder cifrato (zero acquisto, accettabile per P0 immediato)

| Campo | Valore |
|-------|--------|
| Path | Es. `~/Secure/omnia-dr/p0-<STAMP>/` su volume **LUKS / FileVault / BitLocker** |
| Indipendenza | Fuori da Railway, fuori da `mongodb-volume`, fuori dal clone git |
| Costo | €0 |
| Limite | SPOF dispositivo Founder; copiare poi su A1 quando bucket pronto |

**Vietato come destinazione:** volume Mongo · filesystem servizio `omnia-api` · `/tmp` non cifrato · `/opt/cursor/artifacts` · workspace git · CI artifacts · chat/PR.

---

## 2. Autenticazione ed esecuzione (senza segreti in chiaro)

| Passo | Dettaglio |
|-------|-----------|
| Chi | Founder su laptop/workstation controllata |
| Tool | **MongoDB Database Tools** (`mongodump` / `mongorestore`), versione allineata al server (verificare `db.version()` dopo connect) |
| Credenziale | `MONGO_URL` letto **solo** da Railway UI → Variables del servizio Mongo/API · esportato in variabile d’ambiente di una shell privata · **mai** stampato, pipe-ato a log, committato, incollato in chat |
| Rete | TCP Proxy Railway del servizio Mongo **oppure** sessione `mongosh`/`mongodump` via connect Founder; **non** Cloud Agent |
| DB target | nome logico **`omnia`** (confermare in preflight) |
| Host origine | `mongodb.railway.internal` (privato) / proxy pubblico se esposto — **non** documentare URI completo |

Placeholder di ambiente (esempio):

```bash
export MONGO_URL='mongodb://USER:REDACTED@HOST:PORT/?authSource=admin'  # solo locale, mai echo
unset HISTFILE
```

---

## 3. Coerenza del dump (MongoDB 8 / scritture concorrenti)

Documentazione ufficiale MongoDB Database Tools:

- **Senza `--oplog`:** se ci sono write durante il dump, la copia **non** è un singolo point-in-time; collection dumpate in momenti diversi possono divergere.
- **Con `--oplog`:** cattura write durante il dump; restore con `mongorestore --oplogReplay`. Requisiti: membro di **replica set** con oplog; dump **completo** (non si può combinare `--oplog` con `--db` / `--collection`).
- **Standalone:** `--oplog` **non** applicabile. Alternative coerenti: fermare write (fsyncLock / freeze app) — **non** in scope EXT-001 senza auth separata ad alto impatto — oppure accettare dump **best-effort** + snapshot volume (EXT-002).

| Voce | Stato OMNIA commerciale |
|------|-------------------------|
| Topologia Mongo (standalone vs replica set) | **NON VERIFICATA** senza accesso |
| Versione esatta server | **NON VERIFICATA** (client app: motor/pymongo; non implica versione mongod) |
| Scheduler/app che scrivono durante dump | **PROVATO nel codice** che possono scrivere |

### Modalità operative previste

**Mode B — default sicuro se topologia = standalone (caso tipico plugin Railway mononodo):**

```bash
mongodump --uri="$MONGO_URL" --db=omnia --gzip \
  --archive="$OUTDIR/omnia-commercial-${STAMP}.archive.gz"
```

- Garanzia: completezza logica delle collection al momento del loro scan; **non** PIT globale.  
- Limite residuo: inconsistenze cross-collection se write concorrenti (trash purge, matching, ecc.).  
- Mitigazione: eseguire in fascia oraria a basso traffico; non restart API; documentare `STAMP` inizio/fine.

**Mode A — solo se preflight dimostra replica set + oplog:**

```bash
# dump istanza (senza --db) + oplog; poi in restore isolato filtrare ns omnia.*
mongodump --uri="$MONGO_URL" --gzip --oplog \
  --archive="$OUTDIR/omnia-rs-${STAMP}.archive.gz"
```

Se Mode A non è possibile, Mode B resta accettabile per **protezione P0** purché i limiti siano accettati esplicitamente nella firma.

---

## 4. Procedura operativa (post-firma)

### 4.A Preflight Founder

1. UI: Mongo Online · volume `mongodb-volume` · DB `omnia`.  
2. Spazio libero volume (cap 5 GB).  
3. Destinazione A1 o A2 pronta (directory cifrata o bucket + credenziali scoped).  
4. `mongodump --version` installato.  
5. Annotare ora inizio (Europe/Rome).  
6. **Nessun** restart `omnia-api`.

### 4.B Dump (placeholder)

```bash
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
OUTDIR="$HOME/Secure/omnia-dr/p0-${STAMP}"   # A2; oppure staging dir locale prima di upload A1
mkdir -p "$OUTDIR"
chmod 700 "$OUTDIR"
umask 077

# Mode B (default se non RS):
mongodump --uri="$MONGO_URL" --db=omnia --gzip \
  --archive="$OUTDIR/omnia-commercial-${STAMP}.archive.gz"
echo $? > "$OUTDIR/mongodump.exit"

sha256sum "$OUTDIR/omnia-commercial-${STAMP}.archive.gz" \
  | tee "$OUTDIR/omnia-commercial-${STAMP}.sha256"

# MANIFEST senza URI/password
python3 - <<'PY' > "$OUTDIR/MANIFEST.json"
import json, time
print(json.dumps({
  "created_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
  "db_name": "omnia",
  "method": "mongodump_archive_gzip",
  "consistency_mode": "B_db_scoped_no_oplog",
  "source_service": "MongoDB",
  "source_volume": "mongodb-volume",
  "destination_class": "A2_founder_disk_or_A1_r2",
  "operator": "FOUNDER",
  "note": "No URI/secrets in this file",
}, indent=2))
PY

# Cifratura client-side (obbligatoria prima di lasciare il disco/session)
age -r "$AGE_RECIPIENT" \
  -o "$OUTDIR/omnia-commercial-${STAMP}.archive.gz.age" \
  "$OUTDIR/omnia-commercial-${STAMP}.archive.gz"
# oppure: gpg -c ...

# Upload A1 (se firmato) — credenziali R2 solo env locali
# aws s3 cp ... --endpoint-url https://<ACCOUNTID>.r2.cloudflarestorage.com
# poi shred del plaintext locale se copia remota verificata

unset MONGO_URL
```

### 4.C Verifica sul file (senza restore prod)

```bash
sha256sum -c "$OUTDIR/omnia-commercial-${STAMP}.sha256"
mongorestore --gzip --archive="$OUTDIR/omnia-commercial-${STAMP}.archive.gz" --dryRun
# Annotare: exit 0 dry-run ≠ PASS completo; serve anche drill restore isolato (EXT-003).
```

### 4.D Restore di prova

**Solo** ambiente isolato (dogfood/Mongo locale) · **seconda autorizzazione EXT-003** · mai primo test su commerciale.

---

## 5. Abort sicuro e file temporanei

1. `Ctrl+C` / kill di `mongodump` → DB commerciale **non** alterato dal tool.  
2. Se `mongodump.exit ≠ 0` o archive assente/troncato: **non** caricare su R2; `shred -u` (o `rm -P`) di archive incompleti sotto `$OUTDIR`.  
3. Non lasciare plaintext in `~/Downloads`, Desktop, `/tmp`, workspace git.  
4. Dopo upload A1 verificato (size + checksum remoto): eliminare plaintext locale; tenere ciphertext + `.sha256` + `MANIFEST.json`.  
5. `unset MONGO_URL` · chiudere shell · non salvare URI in `.bashrc`.

---

## 6. Anti-leak (repo / log / CI / artifact)

| Controllo | Misura |
|-----------|--------|
| Git | Path dump fuori dal clone; `.gitignore` include `*.archive.gz`, `*.archive.gz.age`, `omnia-dr/` |
| CI | Nessun job che legga `MONGO_URL` commerciale o path DR |
| Cursor artifacts | Vietato copiare dump sotto `/opt/cursor/artifacts` |
| PR/chat | Vietato allegare archive o URI |
| Vault agent | Nessun token R2 DR; nessun `MONGO_URL` commerciale per agent |
| Bak app JSONL | **Non** è questo dump; non confondere |

---

## 7. Distinzione bak app vs dump completo

| | Backup applicativo (`backup_scope` / `BACKUP_ROOT`) | EXT-001 `mongodump` |
|--|------------------------------------------------------|---------------------|
| Formato | JSONL (+ media) | archive BSON gzip |
| Scope | Subset `BACKUP_COLLECTIONS` (+ DR_CRITICAL esteso in codice) | **Tutte** le collection di `omnia` |
| Indici/system | Non equivalenti a mongodump | Metadati collection nel dump |
| Sostituibilità | **No** | Primario per P0 |

---

## 8. Impatto / durata / costo

| Voce | Stima |
|------|-------|
| Impatto DB | Lettura sostenuta; possibile latenza — fascia low-traffic |
| Durata | NON MISURATA (ordine: minuti–decine di minuti se DB ≪ 5 GB) |
| Spazio | ≤ footprint compresso; volume max 5 GB |
| Costo A1 | ~$0,08/mese storage tipico P0; A2 = €0 |
| Abort | Vedi §5 |

---

## 9. Testo di approvazione (firma Founder)

Compilare le opzioni:

> **Approvo EXT-001 v2** per eseguire `mongodump` del DB commerciale `omnia` (servizio MongoDB / volume `mongodb-volume`) **senza** restore su produzione, **senza** restart/redeploy/rollback di `omnia-api`, secondo `docs/ops/FOUNDER-AUTH-REQUEST-COMMERCIAL-MONGO-COPY.md`.  
> Destinazione: **[ ] A1 R2 `omnia-dr-commercial` WEUR** (incluso: **[ ] creo bucket se assente**) **[ ] A2 disco Founder cifrato**.  
> Coerenza: accetto **Mode B** (no PIT se standalone) finché un preflight non dimostra replica set per Mode A.  
> Esecutore: Founder (non Cloud Agent).  
> Data (Europe/Rome): ________  Firma: ________

---

## 10. Stop Cursor fino a nuova auth post-firma

Nessun `mongodump` · nessun accesso Mongo commerciale · nessun snapshot · nessuna attivazione bucket senza riga A1 firmata · nessun merge/deploy commerciale.
