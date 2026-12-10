# RICHIESTA AUTORIZZAZIONE FOUNDER — Copia fresca MongoDB commerciale (EXT-001 v2.1)

**Stato:** Dump **NON ESEGUITO**. Auth Cursor precedente **non** copre A2.  
**Percorso operativo scelto:** **A2 VeraCrypt** su Toshiba `D:` —  
`docs/ops/EXT001-A2-WINDOWS-VERACRYPT-RUNBOOK.md` **v1.4 FINAL**  
**Report:** `docs/reports/EXT001-A2-VERACRYPT-COMPLETION-2026-12-01.md`  
**Cifratura A2:** solo VeraCrypt · **Auth A** ≠ **Auth B** ≠ **Auth C**  
**Versione:** 2.8 + A2-VeraCrypt-v1.4 (2026-12-01 Europe/Rome)  
**Verdetto:** Auth A **PASS** (2026-12-01) · Auth B/C **non** concesse · dump **STOP** · mongod dryRun **non** su V: (~201 MB misurati)  
**Report Auth A:** `docs/reports/EXT001-A2-AUTH-A-RESULT-2026-12-01.md`  
**Richiesta Auth B (pronta a firma):** `docs/ops/FOUNDER-AUTH-REQUEST-EXT001-A2-AUTH-B.md` — **non** avviare dump senza firma §9

**Inclusione obbligatoria se si firma Auth B:** `mongodump --db=omnia` (57 collection, senza exclude).  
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
| Volume cifrato | File-container VeraCrypt `D:\OMNIA-DR\omnia-ext001.hc` (512 MB) · mount `V:` **solo per Auth B** |
| Rete | `railway connect $RailMongo --project … --environment … --tunnel-only -P 27017` (**Auth A**) |
| Identità Mongo | Auth A PASS: reference `omnia-api` → **`MongoDB`** (altro servizio presente: `MongoDB-mkOx`) |
| Dump | Solo **Auth B** · OUTDIR su `V:` · dryRun con host/port **espliciti** (no default) |
| Cifratura | Solo VeraCrypt a riposo |
| Runbook | **v1.4 FINAL** |
| SPOF | Toshiba (+ manca ancora seconda copia `.hc`) |

### A1 — Cloudflare R2 (differita)

Non attivata. Nessuna creazione bucket in questo mandato. Dopo A2, sync ciphertext opzionale con auth dedicata.

---

## 2. Preflight Founder (prima del dump — senza condividere segreti)

### 2.1 UI Railway

Progetto commerciale / ambiente `production` / servizio Mongo **identificato** dalla reference `MONGO_URL` di `omnia-api` (Auth A: **`MongoDB`**, non `MongoDB-mkOx`). Aprire URI in Variables **senza** screenshot del valore.

### 2.2 Topologia e versione (mongosh Founder — Auth A)

```javascript
db.version()
db.hello()   // setName presente ⇒ replica set; assente ⇒ standalone
db.getSiblingDB("omnia").getCollectionNames().length
```

Registrare solo: version, topologia, conteggio collection, ora Europe/Rome.  
**Mode A** solo se `setName` presente. Altrimenti **solo Mode B**.

Dettaglio: gate report §1 · runbook v1.4 §7–9.

---

## 3. Consistenza Mode B vs scheduler

**Garantisce (exit 0):** dump logico BSON; base L1–L3.  
**Non garantisce:** point-in-time cross-collection; coerenza tra collection mutate da trash purge (04:15 UTC), orphan GC (04:30), matching, billing, bak app mentre il dump gira.

**Senza interrompere servizio/scheduler:** una copia **L4 non è dimostrabile** su standalone.  
Mitigazione debole: dump fuori 02:30–04:45 UTC — riduce collisioni, **non** chiude L4.

---

## 4. Autenticazione ed esecuzione A2 (Windows + VeraCrypt) — anti-leak

**SoT:** runbook **v1.4 FINAL**.

1. Checklist PC §14 P (Toshiba può restare chiuso per Auth A)  
2. **Auth A** → match Mongo via reference `omnia-api` → tunnel esplicito → mongosh RO  
3. **Auth B** (separata) → mount `V:` → mongodump su `V:` → SHA → dryRun su **27018 locale** (dbpath non su V:) o tunnel con host/port espliciti → MANIFEST → dismount  
4. **Auth C** (futura) → restore drill solo ambiente isolato · **mai** su Mongo commerciale  

**Vietato:** Auth B senza Auth A · dryRun senza `--host/--port` · `railway link`/`up` · format `D:` · age in questo path · cancellare l’unica copia L1 PASS.

Mode A mongodump — **non** applicabile (standalone DEC-2).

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
| 6. Cifratura | Su path A2: protezione a riposo = **VeraCrypt** (age fuori scope A2). Su altri path con auth dedicata: `age`/`gpg` come da piano. |
| 7. MANIFEST | Aggiungere `media_bytes`, `media_file_count`, `media_sha256`, `media_consistency: best_effort_read_only` |

**Alternativa (auth separata):** snapshot volume media Railway — stessa limitazione same-env di EXT-002; non sostituisce copia off-box.

### 4.2 Spazio — misurazione obbligatoria (i 5 GB non bastano come cifra operativa)

Il **5 GB** è la **capacità massima** nota del volume Mongo (`mongodb-volume`), **non** la size del dump né lo spazio libero su `$OUTDIR`.

**Prima di firmare/eseguire Auth B, Founder misura e annota:**

```bash
# A) Size logica DB (mongosh read-only, Auth A) — solo numeri:
#    db.getSiblingDB("omnia").stats().dataSize
#    db.getSiblingDB("omnia").stats().storageSize
# B) Media: du -sb "$MEDIA_SRC"
# C) Spazio libero destinazione (V: su A2):
#    PowerShell: (Get-Volume -DriveLetter V).SizeRemaining  — soglia runbook ≥ 100 MB
```

**Stima fabbisogno A2 (ordine di grandezza, non garanzia):**

`need ≈ dump_gz_stimato (~≤15 MB tipico vs dataSize ~11 MB) + media_tar_gz`  
Margin: free `V:` ≥ **100 MB** (runbook). Allarme se archive **> 100 MB** con dataSize ~11 MB → STOP investigare, **non** cancellare.  

**STOP pre-dump se** free `V:` &lt; 100 MB.  
Valori reali dump: **NON MISURATI** da Cursor — solo dopo Auth B.

### 4.3 File temporanei e cancellazione locale

Su A2: plaintext del dump **dentro** `V:`; residui OS su `C:` (pagefile, history, echo tunnel) **non** sono cifrati da VeraCrypt — vedi runbook §3.

| Misura | Dettaglio |
|--------|-----------|
| Primaria A2 | `$OUTDIR` **solo** su `V:` montato; TEMP/TMP = `V:\tmp` |
| Durante | History PS disabilitata in sessione · niente Desktop/Downloads |
| Dopo L1 PASS | **Non** cancellare l’unica copia valida; protezione = dismount |
| Abort incompleto | Solo archive **parziali/falliti** → `Remove-Item`; non upload |
| Residuo OS | Accettazione consapevole in firma Auth A/B |

`shred` **non** è garanzia su SSD/NTFS.

---

## 5. Criterio PASS-P0 (accettazione Mode B)

1. Auth A PASS (§2 + runbook §7–9) + spazio §4.2  
2. Preferire fascia fuori trash/orphan  
3. mongodump exit 0 · size > 0  
4. Media §4.1: se tree non vuoto → tar.gz + conteggio + SHA (best-effort); se 0 file → documentare  
5. SHA-256 dump (+ media se presente)  
6. `mongorestore --dryRun` con **host/port espliciti** · ns `omnia.*`  
7. Ciphertext a riposo su A2 (dismount) o A1 se attivato  
8. Nessuna cancellazione dell’unica copia L1 PASS  
9. MANIFEST senza segreti · gap L4 dichiarato  

**PASS-L4:** non incluso — richiede Mode A + EXT-003, oppure EXT-002, oppure freeze (EXT-001C, alto rischio).

---

## 6. Abort

Ctrl+C sicuro sul DB. Archive incompleto → non upload → rimuovere solo parziale. Non stampare URI.

---

## 7. Alternative (non eseguite)

| ID | Cosa | L4? | Impatto |
|----|------|-----|---------|
| Mode A | `--oplog` se RS | Candidata | Basso |
| EXT-002 | Snapshot Railway | Dipende | Basso–medio |
| EXT-001C | fsyncLock / stop job | Più vicina | **Alto** — non pre-copia |

---

## 8. Decisioni

| ID | Stato Founder 2026-12-01 |
|----|--------------------------|
| DEC-1 Mode B+A1 | Differita (R2 non creato) |
| **DEC-2 preflight** | **PASS** (standalone 8.0.38 · 57) — storico Founder; Auth A A2 ancora da firmare/eseguire sul path VeraCrypt |
| **DEC-A2** Mode B su VeraCrypt (Toshiba) | Auth A **PASS** · dump **attende** Auth B separata |
| DEC-3 L4-first | Dopo A2 / EXT-003 (Auth C) |
| DEC-4 freeze totale | Non scelta |

**EXT-001C (fsyncLock / stop scheduler):** non autorizzata; eventuale auth separata solo dopo valutazione dedicata.

Post-preflight: Cursor documenta scelta tra Mode A / Mode B / alternativa L4 · **STOP** · serve nuova firma esplicita per qualsiasi dump.

---

## 9. Stop Cursor / gate nuova auth

Nessun mongodump da agent · nessun tunnel da agent · nessun Mongo commerciale da questa VM · nessun bucket R2 · nessun snapshot/restore/deploy/restart/merge · nessun mount/format Toshiba da agent.

**Gate:** frasi esatte runbook **v1.4** §15 — prima **Auth A**, poi eventuale **Auth B**, poi eventuale **Auth C**. Nessuna attiva finché il Founder non le scrive.
