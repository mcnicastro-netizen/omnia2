# RICHIESTA AUTORIZZAZIONE FOUNDER — Copia fresca MongoDB commerciale (EXT-001 v2.1)

**Stato:** Dump **NON ESEGUITO**. Auth Cursor precedente **non** copre A2.  
**Percorso operativo scelto:** **A2 VeraCrypt** su Toshiba `D:` (NTFS, file-container) —  
`docs/ops/EXT001-A2-WINDOWS-VERACRYPT-RUNBOOK.md`  
**Storico BitLocker:** `docs/ops/EXT001-A2-WINDOWS-BITLOCKER-RUNBOOK.md` (non primario su Win10 Home)  
**Versione:** 2.3 + A2-VeraCrypt (2026-12-01 Europe/Rome)  
**Esecutore dump:** **Founder su Windows** (tunnel Railway CLI + mongodump su volume VeraCrypt) — **non** Cloud Agent  
**Preflight:** `docs/ops/FOUNDER-PREFLIGHT-MONGO-TOPOLOGY-DEC2.md`  
**Media coverage:** `docs/reports/EXT001-MEDIA-COVERAGE-FINAL-VERDICT-2026-11-30.md` (A sufficiente; media 0 file)  
**Stop Cursor:** `docs/reports/EXT001-EXECUTION-STOP-PREFLIGHT-2026-11-30.md`  
**Verdetto:** PASS-P0 accettabile · L4 **no** · dump richiede checklist VeraCrypt + **nuova firma**

**Inclusione obbligatoria se si firma:** `mongodump --db=omnia` (57 collection, senza exclude).  
**Media `/app/.media`:** obbligatoria solo se tree non vuoto; allo stato misurato (0 file) → **opzionale** (MANIFEST `media_file_count=0`).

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

## 1. Destinazione — **A2 attiva (scelta operativa)** · A1 differita

### A2 — Toshiba + VeraCrypt file-container — **SCELTA** (Win10 Home)

| Campo | Valore operativo |
|-------|------------------|
| Host | PC Windows 10 Home Founder · `C:` non cifrato |
| Host disk | Toshiba esterno `D:` NTFS · **no** format · **no** wipe file esistenti |
| Volume cifrato | File-container VeraCrypt (es. `D:\OMNIA-DR\omnia-ext001.hc`) montato come `V:` |
| Rete | `railway connect MongoDB --tunnel-only -P 27017` (SSH; **no** Mongo pubblico) |
| Dump | `mongodump` → **OUTDIR solo su `V:`** · TEMP/TMP su `V:\tmp` |
| Cifratura file | VeraCrypt (a riposo) + `age` (file) · chiave age **solo** su `V:\keys` |
| Media | Skip se 0 file |
| Runbook | `docs/ops/EXT001-A2-WINDOWS-VERACRYPT-RUNBOOK.md` |
| SPOF | Toshiba (+ bisogno copia `.hc`) finché A1 non esiste |

### A1 — Cloudflare R2 (differita)

Non attivata. Nessuna creazione bucket in questo mandato. Dopo A2, sync ciphertext opzionale con auth dedicata.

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

## 4. Autenticazione ed esecuzione A2 (Windows + VeraCrypt) — anti-leak

**SoT:** `docs/ops/EXT001-A2-WINDOWS-VERACRYPT-RUNBOOK.md`.

1. Monta contenitore VeraCrypt → `V:` · TEMP/TMP = `V:\tmp`  
2. Terminale A: `railway connect MongoDB --tunnel-only -P 27017`  
3. Terminale B: SecureString → URI `127.0.0.1`  
4. Identity gate DEC-2 — **STOP** se fallisce  
5. `mongodump --db=omnia --gzip --archive` **solo sotto `V:`**  
6. SHA-256 · `mongorestore --dryRun` · `age` · delete plaintext  
7. MANIFEST · **Dismount** VeraCrypt · (opz.) copia `.hc` backup  

**Vietato:** dump/chiave age su `C:` · format `D:` · sovrascrivere file Toshiba esistenti · Mongo pubblico · Cloud Agent.

Mode A — **non** applicabile (standalone DEC-2).

### 4.1 Media (`LOCAL_STORAGE_ROOT` / tip. `/app/.media`) — metodo concreto

**Audit + verdetto copertura 2026-11-30:**  
`MEDIA-STORAGE-CODE-AUDIT-…` · `EXT001-MEDIA-COVERAGE-FINAL-VERDICT-…`.  
Misure Founder: `STORAGE_BACKEND=local` · `/app/.media` **0 file / 204 KB** · Mongo ≈ **10,92 MB**.  
**EXT-001 oggi:** dump Mongo **sufficiente** per i byte presenti su disco; tar media **opzionale** (vuoto). Emergent/R2-app **non** richiesti. Aggregati Base64/`/api/media`/http: **preparati, non eseguiti**.

**Obiettivo (quando tree non vuoto, backend=local):** copia **read-only** dell’albero media correlato ai path Mongo, **senza** smontare volumi, senza restart, senza scrivere nel tree live.

| Passo | Azione |
|-------|--------|
| 1. Conferma path | Su servizio `omnia-api` (UI Variables): `LOCAL_STORAGE_ROOT` o default mount `/app/.media` (`RAILWAY_DEPLOY.md`). Annotare path **senza** stampare altri secret. |
| 2. Accesso lettura | Founder: shell/SFTP/`railway volume browse` **solo lettura** sul volume media dell’API (non Cloud Agent). **Non** `chmod`/`rm` sul live tree. |
| 3. Misura | `du -sb "$MEDIA_SRC"` → annotare byte (Europe/Rome). |
| 4. Copia | Da host Founder (dopo pull read-only) **oppure** tar in streaming verso macchina Founder: |

```bash
# Esempio su macchina Founder, MEDIA_SRC = albero già letto in locale staging dir
# oppure: ssh/sftp read-only → directory locale, poi:
MEDIA_SRC="/path/to/copied/.media"   # mai path di produzione montato in scrittura
tar -C "$(dirname "$MEDIA_SRC")" \
  --warning=no-file-changed \
  -cf - "$(basename "$MEDIA_SRC")" \
  | gzip -1 > "$OUTDIR/media-commercial-${STAMP}.tar.gz"
```

**Interferenza app:** solo letture filesystem; file aperti in upload possono risultare tronchi (best-effort, analogo Mode B). Non usare `fsync` lock; non fermare scheduler.

| 5. Verifica | `gzip -t` · `tar -tzf … \| wc -l` · confrontare conteggio file vs `find "$MEDIA_SRC" -type f \| wc -l` (tolleranza documentata se file cambiati mid-copy) · `sha256sum` dell’archive media |
| 6. Cifratura | `age`/`gpg` su `media-commercial-*.tar.gz` come per il dump |
| 7. MANIFEST | Aggiungere `media_bytes`, `media_file_count`, `media_sha256`, `media_consistency: best_effort_read_only` |

**Alternativa (auth separata):** snapshot volume media Railway — stessa limitazione same-env di EXT-002; non sostituisce copia off-box.

### 4.2 Spazio — misurazione obbligatoria (i 5 GB non bastano come cifra operativa)

Il **5 GB** è la **capacità massima** nota del volume Mongo (`mongodb-volume`), **non** la size del dump né lo spazio libero su `$OUTDIR`.

**Prima di firmare/eseguire, Founder misura e annota:**

```bash
# A) Size logica DB (mongosh read-only, già usato in DEC-2) — solo numeri:
#    db.getSiblingDB("omnia").stats().dataSize
#    db.getSiblingDB("omnia").stats().storageSize
# B) Media: du -sb "$MEDIA_SRC"
# C) Spazio libero destinazione locale:
df -B1 "$OUTDIR"
```

**Stima fabbisogno locale (ordine di grandezza):**

`need ≈ dump_gz_stimato + media_tar_gz + max(dump_gz, media_tar_gz)  # per copia age temporanea`  
`dump_gz_stimato` tipicamente **&lt;** `storageSize` (compressione); usare **margin ≥ 30%**.  

**STOP pre-dump se** `df` libero &lt; `need`.  
Valori reali: **NON MISURATI** da Cursor in questo ciclo — vanno riempiti dal Founder nel MANIFEST.

### 4.3 File temporanei e cancellazione locale

`shred -u` **non** è garanzia su SSD, storage cloud, APFS/NTFS CoW o dischi gestiti (wear-leveling / copie shadow).

| Misura | Dettaglio |
|--------|-----------|
| Primaria | `$OUTDIR` **solo** su volume già cifrato (FileVault / LUKS / BitLocker). Plaintext a riposo = cifrato dal FS. |
| Durante | `umask 077` · directory `700` · niente Desktop/Downloads/`/tmp` world-readable |
| Dopo verify remoto | Eliminare plaintext: `rm -f` dump/media gz **dopo** che `.age` è verificato off-box; opzionale overwrite best-effort (`shred -n 1` o `rm -P` su macOS) **documentando il limite SSD** |
| Residuo | Tenere in chiaro **solo** `.sha256` + `MANIFEST.json` (no URI); ciphertext `.age` |
| Se A2 only | Stesso disco cifrato; non lasciare plaintext dopo age |
| Compromissione disco | Mitigazione = cifratura volume + passphrase age offline, non shred |

Abort incompleto: cancellare archive parziali con `rm`; non upload; plaintext trattato come sopra.

---

## 5. Criterio PASS-P0 (accettazione Mode B)

1. Preflight §2 + misure spazio §4.2 compilate (`df` ≥ need)  
2. Preferire fascia fuori trash/orphan  
3. mongodump exit 0 · size > 0  
4. Media §4.1: tar.gz + conteggio file + SHA (best-effort)  
5. SHA-256 dump + media  
6. `mongorestore --dryRun` OK · 57 nomi  
7. Ciphertext su A1 (o A2) verificato post-transfer  
8. Plaintext rimosso secondo §4.3 (volume cifrato = controllo primario)  
9. MANIFEST senza segreti · gap L4 dichiarato  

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
| DEC-1 Mode B+A1 | Differita (R2 non creato) |
| **DEC-2 preflight** | **PASS** (standalone 8.0.38 · 57) |
| **DEC-A2** Mode B su VeraCrypt (Toshiba) | Procedura **pronta a verifica Founder** · dump **attende** checklist + nuova firma |
| DEC-3 L4-first | Dopo A2 / EXT-003 |
| DEC-4 freeze totale | Non scelta |

**EXT-001C (fsyncLock / stop scheduler):** non autorizzata; eventuale auth separata solo dopo valutazione dedicata.

Post-preflight: Cursor documenta scelta tra Mode A / Mode B / alternativa L4 · **STOP** · serve nuova firma esplicita per qualsiasi dump.

---

## 9. Stop Cursor / gate nuova auth

Nessun mongodump da agent · nessun tunnel da agent · nessun Mongo commerciale da questa VM · nessun bucket R2 · nessun snapshot/restore/deploy/restart/merge.

**Per eseguire A2:** Founder completa checklist VeraCrypt §9, poi firma:  
`OMNIA — AUTORIZZAZIONE ESECUZIONE EXT-001 A2 WINDOWS VERACRYPT` (riferimento runbook HEAD).
