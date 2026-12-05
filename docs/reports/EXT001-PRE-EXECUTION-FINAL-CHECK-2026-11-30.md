# EXT-001 — Ultimo controllo locale pre-firma (nessuna esecuzione)

**Data:** 2026-11-30 Europe/Rome  
**HEAD:** tip branch #250  
**Prerequisiti chiusi:** DEC-2 PASS · AUTH-NAMES-57 PASS (57 nomi) · diff JSONL 36/21/15  
**Questo documento:** sola analisi · **nessun** dump/snapshot/freeze  

---

## Posizione Founder (recepita)

> Un backup imperfetto ma verificato è meglio dell’assenza di una copia; un backup non verificato non deve essere presentato come protezione affidabile.

---

## 1. Il comando `mongodump` acquisisce tutte le collection?

**Comando previsto (EXT-001 Mode B):**

```bash
mongodump --uri="$MONGO_URL" --db=omnia --gzip \
  --archive="$OUTDIR/omnia-commercial-${STAMP}.archive.gz"
```

| Controllo | Esito |
|-----------|--------|
| `--db=omnia` senza `--collection` | Dump di **tutte** le collection standard di quel DB (Database Tools `--help`: `-d` limita al DB, `-c` solo se si vuole una collection) |
| `--excludeCollection` / prefix | **Assenti** dal comando pianificato |
| Dipendenza da `BACKUP_COLLECTIONS` | **Nessuna** — JSONL è un altro meccanismo |
| Copertura attesa vs AUTH-NAMES-57 | **57/57** collection del DB `omnia` |
| Non incluso | DB diversi da `omnia`; utenti/ruoli Mongo (`--dumpDbUsersAndRoles` non nel comando); blob media |

**Verdetto copertura DB:** il comando è **adeguato** per acquisire le 57 collection **se** termina L1–L3.  
**Non** dimostra PIT / L4.

Post-dump (senza dati in chiaro in chat): confrontare elenco ns nell’archive (dryRun / tools) con i 57 nomi della fixture — criterio L3.

---

## 2. Eseguibilità concreta del piano EXT-001

| Elemento | Stato | Nota |
|----------|-------|------|
| Destinazione A1 R2 WEUR | **Pronta come design** | Bucket **non** creato — richiede riga in firma |
| Bridge A2 disco Founder cifrato | Eseguibile subito | SPOF laptop; poi sync A1 |
| Cifratura | age/gpg + SSE R2 | Solo ciphertext off-box |
| Spazio | Upper bound grezzo ≤ footprint DB (volume Mongo max **5 GB**) | Serve spazio locale ≥ archive + copia age temporanea; **size reale NON MISURATA** |
| Media / foto | **Fuori** dal mongodump | Piano: archivio separato da `LOCAL_STORAGE_ROOT` (tip. volume `/app/.media`) — **obbligatorio** nello stesso mandato EXT-001 o auth gemella |
| Integrità | SHA-256 plaintext → age → verify upload → shred | dryRun pre-shred |
| Anti-leak URI | `set +o history` · `read -s` · macchina single-user | `ps` può mostrare `--uri` durante dump |
| Esecutore | Founder | Non Cloud Agent |

**Gap eseguibilità chiusi in docs (2026-11-30 follow-up Founder):** metodi concreti in `FOUNDER-AUTH-REQUEST-…` §4.1 media · §4.2 spazio misurato · §4.3 cancellazione senza affidarsi a `shred` su SSD.  
**Ancora aperti fino a esecuzione Founder:** misure numeriche `du`/`df`/`db.stats`; creazione bucket A1.

---

## 2.bis Chiusura punti operativi (richiesta Founder)

| Punto | Chiusura documentale |
|-------|----------------------|
| Media | Tar/gzip **read-only** da albero `LOCAL_STORAGE_ROOT` (tip. `/app/.media`); no write sul live tree; verify `gzip -t` + count file + SHA; age come dump |
| Spazio | 5 GB = **cap volume Mongo**, non need operativo; preflight `dataSize`/`storageSize` + `du` media + `df` OUTDIR; STOP se libero &lt; need+30% |
| Cancellazione | Primario = OUTDIR su disco **già cifrato**; post-upload `rm` plaintext; `shred` solo best-effort documentato come **non** garanzia su SSD |

**Restano veri:** L1–L3 ≠ L4; EXT-003 necessario per recuperabilità dimostrata.

---

## 3. Controlli prima / dopo — **senza** fermare scheduler

### Prima

1. Ora Europe/Rome; preferire fuori **02:30–05:30 UTC** (trash/orphan/matching).  
2. Conferma servizio `MongoDB` Online · DB `omnia`.  
3. `OUTDIR` chmod 700 su volume cifrato; spazio libero annotato.  
4. Destinazione A1 pronta **o** A2 accettato.  
5. Lista 57 nomi a portata di mano (fixture / foglio Founder).  
6. **Nessun** restart API · **nessun** stop scheduler.

### Durante

- Solo lettura via `mongodump`.  
- Annotare start/end UTC.  
- Non `set -x` / non loggare URI.

### Dopo

| Check | Criterio |
|-------|----------|
| exit code | 0 |
| size archive | > 0 e stabile |
| SHA-256 | file `.sha256` |
| dryRun restore | exit 0 |
| Completezza | 57 nomi presenti nell’archive (L3) |
| Media | archive media separato + checksum (se incluso nel mandato) |
| age + upload | size/hash ciphertext remoti |
| shred plaintext | eseguito |
| MANIFEST | senza segreti |

Scheduler: **restano attivi** — rischio skew accettato esplicitamente.

---

## 4. Cosa resta **non garantito** (quantificazione qualitativa)

| Non garantito | Impatto |
|---------------|---------|
| Point-in-time cross-collection | Relazioni membership/session, wallet/ledger, deals/chat, property/media path possono essere **skew** |
| Hard-delete mid-dump (trash 04:15 UTC) | Documenti presenti in una collection e assenti in correlata |
| Job interval (matching, billing, transfer) | Notifiche/stati “a metà” |
| Restore servizio completo | Finché manca EXT-003 + media + smoke |
| Bak JSONL allineato | 21 gap + 15 phantom — **irrilevante per mongodump**, rilevante se qualcuno si fida solo del JSONL |
| Snapshot Railway | Non parte di EXT-001 |

**Garantibile post-verifica L1–L3:** esiste una copia **off-box** delle 57 collection **leggibile**, con checksum, indipendente dal wipe del volume Mongo — **protezione materiale**, non forense PIT.

---

## 5. Decisione finale

### Protezione iniziale accettabile?

**SÌ — con limitazioni esplicite (PASS-P0).**

Allineata alla posizione Founder: meglio una copia **verificata L1–L3** che nessuna copia; **non** presentarla come DR/L4 certificato.

Condizioni per firmare EXT-001:

1. Accettazione Mode B (gap L4).  
2. Inclusione **media** nello stesso ciclo auth (o auth gemella immediata).  
3. Destinazione A1 (creo bucket) e/o A2.  
4. Controlli §3 obbligatori.  
5. EXT-003 restore drill programmato come passo successivo (non automatico).  
6. Nessun claim “GTM DR ready” dopo il solo dump.

### Rischio troppo elevato per procedere?

**No** per una **rete di sicurezza materiale** off-box, se le condizioni sopra sono firmate.  
**Sì** se si pretendesse consistenza temporale o ripristino certificato dal solo dump.

---

## Verdetti sintetici

| Voce | Verdetto |
|------|----------|
| Inventario 57 | **PASS** |
| JSONL allineato | **GAP DOCUMENTATO** (21+15) |
| Comando mongodump copertura 57 | **PASS** (design) |
| Piano eseguibile | **PASS CON LIMITAZIONI** (A1 da creare; media size NON MISURATA) |
| Consistenza temporale | **NON CERTIFICATO** / **FAIL** PIT |
| Ripristinabilità | **NON CERTIFICATO** |
| Idoneità firma EXT-001 come protezione iniziale | **SÌ** |
| Idoneità come DR affidabile/GTM | **NO** |

**STOP** — nessuna esecuzione. Attende firma Founder o rifiuto consapevole.
