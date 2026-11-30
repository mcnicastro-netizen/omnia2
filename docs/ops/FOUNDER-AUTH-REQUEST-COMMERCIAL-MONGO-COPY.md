# RICHIESTA AUTORIZZAZIONE FOUNDER — Copia fresca MongoDB commerciale (EXT-001 v2.1)

**Stato:** Dump **NON firmato** · DEC-2 PASS · AUTH-NAMES-57 PASS · pre-exec check pronto.  
**Versione:** 2.1 + AUTH-NAMES-57 (2026-11-30 Europe/Rome)  
**Esecutore dump (futuro):** **Founder** — non Cloud Agent  
**Preflight:** `docs/ops/FOUNDER-PREFLIGHT-MONGO-TOPOLOGY-DEC2.md`  
**Ultimo check:** `docs/reports/EXT001-PRE-EXECUTION-FINAL-CHECK-2026-11-30.md`  
**Verdetto check:** protezione iniziale **accettabile (PASS-P0)** · DR/L4 **non** certificato  

**Inclusione obbligatoria se si firma:** `mongodump --db=omnia` (57 collection, senza exclude) **+** archivio media separato da `LOCAL_STORAGE_ROOT`.

---

## 0. Quattro livelli di verifica (obbligatorio capire prima di firmare)

| Livello | Significato | Mode B (standalone + write attive) |
|---------|-------------|-------------------------------------|
| **L1 Completata** | exit 0 + archive size > 0 | Sì, ottenibile |
| **L2 Leggibile** | SHA-256 OK + `mongorestore --dryRun` OK | Sì, ottenibile |
| **L3 Completa** | Collection di `omnia` presenti vs preflight | Sì, se dump termina senza errore |
| **L4 Consistente + ripristinabile** | Un PIT cross-collection + restore isolato utile | **Non dimostrabile** senza RS/`--oplog`, snapshot coerente o freeze write |

**L1∧L2∧L3 ≠ L4.**  
Firma Mode B = accettazione consapevole di una copia **PASS-P0 (L1–L3)** con **gap L4**.

---

## 1. Destinazione — preferenza Founder: A1 R2

### A1 — Cloudflare R2 (preferita)

| Campo | Minimo obbligatorio |
|-------|---------------------|
| Provider / regione | Cloudflare R2 · **WEUR** |
| Bucket | `omnia-dr-commercial` — **privato** (no public access, no custom domain DR) |
| Cifratura | At-rest AES-256 Cloudflare **+** client-side **age/gpg** (sul bucket solo `*.age` / `*.gpg`) |
| Token | Object Read & Write **scoped solo a quel bucket**; poi preferire Read-only; mai Admin salvo setup lock |
| Accesso | Solo Founder; mai vault agent / CI / repo |
| Prefisso | `p0-<YYYY-MM-DD>/` |
| Retention | No lifecycle delete durante P0; opzionale bucket lock su `p0-` dopo upload verificato |
| Verifica upload | size remoto = locale ciphertext · download prova · hash ciphertext · decrypt · hash plaintext = `.sha256` |
| Costo | ~$0,015/GB-mese (≤5 GB ≈ $0,08/mese); egress $0 |
| Creazione | **Non fatta** da Cursor — inclusa solo se barrata in DEC-1 |

### A2 — Disco Founder cifrato

Bridge ammesso se A1 non è ancora pronto: stesso dump Mode B su volume LUKS/FileVault, poi copia verso A1. SPOF dispositivo.

---

## 2. Preflight Founder (prima del dump — senza condividere segreti)

### 2.1 UI Railway

Progetto `omnia-api` / `produzione` / servizio `MongoDB` / volume `mongodb-volume`. Aprire URI in Variables **senza** screenshot del valore.

### 2.2 Topologia e versione (mongosh Founder)

```javascript
db.version()
db.hello()   // setName presente ⇒ replica set; assente ⇒ standalone
db.getSiblingDB("omnia").getCollectionNames().length
```

Registrare solo: version, topologia, conteggio collection, ora Europe/Rome.  
**Mode A** solo se `setName` presente. Altrimenti **solo Mode B**.

Dettaglio: gate report §1.

---

## 3. Consistenza Mode B vs scheduler

**Garantisce (exit 0):** dump logico BSON; base L1–L3.  
**Non garantisce:** point-in-time cross-collection; coerenza tra collection mutate da trash purge (04:15 UTC), orphan GC (04:30), matching, billing, bak app mentre il dump gira.

**Senza interrompere servizio/scheduler:** una copia **L4 non è dimostrabile** su standalone.  
Mitigazione debole: dump fuori 02:30–04:45 UTC — riduce collisioni, **non** chiude L4.

---

## 4. Autenticazione ed esecuzione (anti-leak URI)

```bash
set +o history
umask 077
OUTDIR="$HOME/Secure/omnia-dr/p0-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$OUTDIR" && chmod 700 "$OUTDIR"
STAMP=$(basename "$OUTDIR" | sed 's/p0-//')

read -s MONGO_URL && export MONGO_URL   # nessun echo
mongodump --uri="$MONGO_URL" --db=omnia --gzip \
  --archive="$OUTDIR/omnia-commercial-${STAMP}.archive.gz"
echo $? > "$OUTDIR/mongodump.exit"
unset MONGO_URL
set -o history
```

Nota: `--uri` può comparire in `ps` per la durata del processo → macchina **single-user** Founder.

Poi: `sha256sum` → `age`/`gpg` → upload **solo ciphertext** su A1 → verifica §1 A1 → `shred -u` plaintext.

Mode A (solo se RS), senza `--db`:

```bash
mongodump --uri="$MONGO_URL" --gzip --oplog \
  --archive="$OUTDIR/omnia-rs-${STAMP}.archive.gz"
```

---

## 5. Criterio PASS-P0 (accettazione Mode B)

1. Preflight §2 compilato  
2. Preferire fascia fuori trash/orphan  
3. mongodump exit 0 · size > 0  
4. SHA-256 plaintext  
5. `mongorestore --dryRun` OK  
6. Collection count coerente con preflight  
7. Ciphertext su A1 (o A2) verificato post-transfer  
8. Plaintext locale eliminato in modo sicuro  
9. MANIFEST senza segreti  

**PASS-L4:** non incluso — richiede Mode A + EXT-003, oppure EXT-002, oppure freeze (EXT-001C, alto rischio).

---

## 6. Abort

Ctrl+C sicuro sul DB. Archive incompleto → non upload → shred. `unset MONGO_URL`.

---

## 7. Alternative (non eseguite)

| ID | Cosa | L4? | Impatto |
|----|------|-----|---------|
| Mode A | `--oplog` se RS | Candidata | Basso |
| EXT-002 | Snapshot Railway | Dipende | Basso–medio |
| EXT-001C | fsyncLock / stop job | Più vicina | **Alto** — non pre-copia |

---

## 8. Decisioni

| ID | Stato Founder 2026-11-30 |
|----|--------------------------|
| DEC-1 Mode B+A1 | Non scelta |
| **DEC-2 preflight only** | **SCELTA — in esecuzione Founder** |
| DEC-3 L4-first | In valutazione dopo esito DEC-2 |
| DEC-4 freeze totale | Non scelta (DEC-2 è un passo controllato) |

**EXT-001C (fsyncLock / stop scheduler):** non autorizzata; eventuale auth separata solo dopo valutazione dedicata.

Post-preflight: Cursor documenta scelta tra Mode A / Mode B / alternativa L4 · **STOP** · serve nuova firma esplicita per qualsiasi dump.

---

## 9. Stop Cursor

Nessun mongodump · nessun Mongo commerciale · nessun bucket/token creato da agent · nessun snapshot/restore/deploy/restart/rollback/merge.
