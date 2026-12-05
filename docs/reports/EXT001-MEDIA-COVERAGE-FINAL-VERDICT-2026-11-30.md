# EXT-001 — Verifica finale media e copertura

**Data:** 2026-11-30 Europe/Rome  
**Mandato:** audit locale repo + report · **nessuna** connessione Mongo commerciale · **nessuna** scansione FS Railway · **nessun** dump/R2/deploy  
**Distinzione:** ambiente Railway etichettato `produzione` ≠ lancio commerciale prodotto (non ancora avvenuto).

---

## 0. Sintesi operativa

| Domanda | Risposta |
|---------|----------|
| Copertura EXT-001 **oggi** | **A (+ B opzionale vuoto):** dump MongoDB è la copia materiale dei dati presenti; `/app/.media` ha **0 file** → tar media non aggiunge byte utili |
| Perdiamo file già su disco se facciamo solo dump? | **No** — Founder misura: zero file sotto `/app/.media` con `STORAGE_BACKEND=local` |
| Serve archivio Emergent/R2 app? | **No** per lo stato misurato — backend **local** verificato; R2 app **non** cablato; Emergent non è il backend attivo |
| Base64 / URL `/api/media` / http in Mongo | **Non conteggiati** su commerciale (query non eseguite) — se Base64 c’è, entra nel dump; se URL `/api/media` punta a blob assenti, i byte sono **già** irrecuperabili dal FS |
| Spazio R2 10 GB free | **Sufficiente** vs ~11 MB DB + ~0,2 MB media (ordini di grandezza) — **senza** inventare costi |
| Prossimo singolo passo | **Destinazione + accesso URI** per l’esecutore (A2 disco Founder cifrato **oppure** auth dedicata creazione A1) — non altra caccia media su prod |

**Non dichiarato PASS-L4 / DR certificato.** Solo giudizio copertura media vs dump per PASS-P0 iniziale.

---

## 1. Audit codice — flusso scrittura/lettura

### 1.1 Nucleo (`backend/shared/storage/objstore.py`)

```
put_object(path, bytes, ct)
  if STORAGE_BACKEND == "local" (default):
      write → LOCAL_STORAGE_ROOT/path  oppure  <parents[2]>/.media/path
  if STORAGE_BACKEND == "emergent":
      HTTP PUT → integrations.emergentagent.com/objstore/...

get_object(path)  → read stessa destinazione
delete_object     → unlink locale; no-op emergente
list_object_keys  → solo backend local
```

**Railway image (`Dockerfile.railway`):** `COPY backend/ .` → `objstore.py` in `/app/shared/storage/` → default root = **`/app/.media`**.  
Con `LOCAL_STORAGE_ROOT` unset + `STORAGE_BACKEND=local`: ogni upload scrive **solo** lì.

### 1.2 Tutti i `put_object` (produzione codice)

| Prefisso path | Origine | Contenuto tipico |
|---------------|---------|------------------|
| `omnia/properties/{id}/…` | `properties.py` | foto, video listing |
| `omnia/agencies/{id}/photos\|videos\|floor_plans/` | `properties.py` | tmp / media agency |
| `omnia/fascicolo/{property_id}/` | `fascicolo.py`, `docs_search` | documenti fascicolo |
| `omnia/modulistica/{agency_id}/` | `modulistica.py` | PDF |
| `omnia/ops-kyc/{agency_id}/` | `agencies.py`, `founder_bridge.py` | KYC |
| `omnia/private/{user_id}/…` | `private_listings.py`, branding, staging | B2C / logo / preview |
| `omnia/videos/{id}.mp4` | `micro_tour_video.py` | micro-tour |
| `omnia/b2c-visura/…`, `omnia/b2c-planimetria/…` | immocloud | PDF B2C |

### 1.3 Letture `get_object`

`media.py` (passthrough `/api/media`), `fascicolo` download, `modulistica`, KYC, `site`, staging/virtual_staging, micro_tour, immocloud PDF, trash/orphan GC.

### 1.4 Legacy binari **in Mongo** (codice ancora vivo)

| Path | Comportamento |
|------|----------------|
| `POST fascicolo …/documents` (JSON) | salva `documents[].file_data` **base64 nel documento** |
| `photos[].url` `data:image…` | legacy; migrazione opzionale `migrate_photos_to_objstore.py` |
| `site.py` | può servire ancora base64 da URL data: |
| MFA QR | `data:image/png;base64` in auth — non media immobili |

### 1.5 Storage esterni (codice)

| Sistema | Ruolo |
|---------|--------|
| Emergent objstore | Solo se `STORAGE_BACKEND=emergent` — **non** il caso misurato |
| fal.ai | Upload temporanei staging/erase/Kling — **non** SoT durable listing |
| HTTP(S) in import XML | URL esterne in `photos[].url` senza `put_object` |
| S3/R2 come backend app | **Non** implementato in `objstore.py` |

---

## 2. Evidenze già disponibili vs mancanti

### Verificate (Founder / DEC-2 / repo)

| Evidenza | Fonte |
|----------|--------|
| Mongo standalone 8.0.38 · DB `omnia` · 57 collection | DEC-2 / AUTH-NAMES-57 |
| `db.stats()` ≈ **10,92 MB** | Founder (questo mandato) |
| `STORAGE_BACKEND=local` | Founder (questo mandato) |
| `LOCAL_STORAGE_ROOT` unset | Founder |
| Default path `/app/.media` | Codice + Dockerfile |
| `/app/.media`: **204 KB, 0 file** | Founder |
| R2 non attivato | Contesto mandato |
| EXT-001 auth sì · STOP-PREFLIGHT | `EXT001-EXECUTION-STOP-PREFLIGHT-…` |
| Flusso objstore local/emergent | Codice + audit precedente |

### Non verificate su commerciale (e **non** eseguite qui)

| Gap | Perché serve |
|-----|----------------|
| Conteggio `photos` per kind (`api_media` / `base64` / `http`) | Chiude se dump contiene blob o solo URL spezzati |
| Conteggio `documents` con `file_data` vs `storage_path` | Stesso |
| Presenza URL `/api/media` orfani (URL senza file) | Integrità applicativa, non size backup |
| `dataSize` vs `storageSize` esatti da `db.stats` (campo usato) | Precisione stima dump |
| Contenuto di `.backups` volume | Fuori scope media live; non SoT EXT-001 primario |

---

## 3. Query aggregate — **preparate, NON eseguite**

Regole: solo conteggi · no URL · no base64 · no PII · no token.  
**Esecuzione:** richiede nuova auth Founder su commerciale (Cursor non le lancia).

### Q1 — Forme URL foto (`properties`)

- **Collection:** `properties`  
- **Campi:** `photos.url` (solo prefisso via `$substrBytes`, mai valore intero in output)  
- **Costo:** O(N foto); DB ~11 MB → **trascurabile**  
- **Motivo:** distingue Base64-in-DB vs riferimenti media vs http esterni  

```javascript
db.properties.aggregate([
  { $unwind: { path: "$photos", preserveNullAndEmptyArrays: false } },
  { $project: { kind: { $switch: {
      branches: [
        { case: { $eq: [{ $substrBytes: ["$photos.url", 0, 11] }, "/api/media/"] }, then: "api_media" },
        { case: { $eq: [{ $substrBytes: ["$photos.url", 0, 5] }, "data:"] }, then: "base64" },
        { case: { $eq: [{ $substrBytes: ["$photos.url", 0, 4] }, "http"] }, then: "http" }
      ], default: "other_or_empty" } } } },
  { $group: { _id: "$kind", n: { $sum: 1 } } }
])
```

### Q2 — Immobili con ≥1 foto

- **Collection:** `properties` · campo `photos.0`  
- **Costo:** scan indexabile / collscan su ~MB · basso  
- **Motivo:** volume annunci con media metadata  

```javascript
db.properties.countDocuments({ "photos.0": { $exists: true } })
db.properties.countDocuments({})
```

### Q3 — Documenti fascicolo

- **Collection:** `properties` · `documents.storage_path` / `documents.file_data` (solo booleano presenza)  
- **Costo:** basso  
- **Motivo:** Base64 docs vs objstore  

```javascript
db.properties.aggregate([
  { $unwind: { path: "$documents", preserveNullAndEmptyArrays: false } },
  { $group: { _id: {
      has_path: { $toBool: { $ifNull: ["$documents.storage_path", false] } },
      has_b64: { $toBool: { $ifNull: ["$documents.file_data", false] } }
    }, n: { $sum: 1 } } }
])
```

### Q4 — Stima peso Base64 (senza estrarre contenuto)

- **Campi:** `photos.url`, `documents.file_data` — solo `$strLenBytes` aggregato  
- **Costo:** medio-basso su 11 MB  
- **Motivo:** upper bound byte embedded nel dump  

```javascript
db.properties.aggregate([
  { $unwind: { path: "$photos", preserveNullAndEmptyArrays: false } },
  { $match: { "photos.url": { $regex: "^data:" } } },
  { $group: { _id: null, n: { $sum: 1 }, url_chars: { $sum: { $strLenBytes: "$photos.url" } } } }
])
```

*(Analogo su `documents.file_data` se Q3 mostra `has_b64`.)*

### Q5 — Listing B2C private (se collection dedicata presente)

- Usare nomi da fixture AUTH-NAMES-57; **solo** se la collection esiste nel set 57.  
- Stesso schema kind su `photos.url`.  
- **Motivo:** media B2C sotto stesso objstore local.

---

## 4. Valutazione copia media (A / B / C)

| Opzione | Descrizione | Giudizio **oggi** |
|---------|-------------|-------------------|
| **A** | Solo `mongodump --db=omnia` | **Necessaria e sufficiente** per i dati **presenti** nel DB (meta + eventuali Base64). |
| **B** | A + tar `/app/.media` | **Opzionale / vuota**: 0 file, 204 KB. Non aumenta copertura byte; può restare nel runbook come check `file_count=0` nel MANIFEST. |
| **C** | A+B + archivi esterni (Emergent/R2 app/fal) | **Non indicata** dalle evidenze: backend **local** verificato; Emergent non attivo; R2 app non cablato; fal non SoT. |

**Non escluso per il futuro:** quando ci saranno upload clienti, B diventa obbligatorio con `STORAGE_BACKEND=local`. C solo se si cambia backend.

**Residuo onesto:** senza Q1–Q4 non si sa se esistono URL `/api/media/…` che puntano a file già assenti (perdita **pregressa**, non causata dal dump-only).

---

## 5. Spazio (solo misure date + bound)

| Voce | Valore | Natura |
|------|--------|--------|
| Mongo `db.stats()` | ≈ **10,92 MB** | Misura Founder (campo esatto dataSize/storageSize: **non** riletto qui) |
| `/app/.media` | **204 KB**, 0 file | Misura Founder |
| Dump gzip previsto | **≤ ordine ~11 MB** uncompressed; compresso tipicamente **≤** quella soglia | Bound, **non** misura file dump |
| Tar media | ≈ **0** utile (+ header tar trascurabile) | Da 0 file |
| Cifratura age/gpg | ≈ size ciphertext ≈ size input | |
| Need locale §4.2 (dump+media+temp age+30%) | **≪ 100 MB** con le misure attuali | Stima conservativa, non inventata al GB |
| Cap volume Railway 5 GB | **Irrilevante** come size dump | Capacità volume ≠ footprint dati |
| R2 free 10 GB | **Sì, ampiamente sufficiente** vs footprint misurato | Ordine di grandezza |

**Costi €:** non calcolati / non inventati (R2 non creato).

---

## 6. Matrice test–evidenza–verdetto

| Controllo | Evidenza | Esito |
|-----------|----------|-------|
| Dimensione MongoDB | `db.stats()` ≈ 10,92 MB (Founder) | **VERIFICATO** |
| Dimensione media locale | 204 KB, 0 file (Founder) | **VERIFICATO** |
| Storage backend | `STORAGE_BACKEND=local` (Founder) | **VERIFICATO** |
| Default path senza `LOCAL_STORAGE_ROOT` | Codice + Dockerfile → `/app/.media` | **VERIFICATO** |
| Base64 in MongoDB | Solo codice legacy; conteggi commerciali **assenti** | **NON VERIFICATO** (query Q1/Q3/Q4) |
| Riferimenti `/api/media` | Codice scrive URL; conteggi commerciali **assenti** | **NON VERIFICATO** (Q1/Q2) |
| Storage esterno attivo | Backend local verificato; emergent/R2 app non in uso | **ESCLUSO per stato attuale** (codice+variable) |
| Copertura EXT-001 media | local + 0 file | **A sufficiente; B opzionale vuoto; C no** |
| Spazio R2 10 GB | vs ~11 MB + ~0 | **SUFFICIENTE** (ordine di grandezza) |
| PASS-L4 / recuperabilità dimostrata | EXT-003 non fatto | **NON CERTIFICATO** |

---

## 7. Risposte inequivocabili

1. **Possiamo fare oggi una copia iniziale del database senza perdere file già presenti (su disco locale)?**  
   **Sì** — con `STORAGE_BACKEND=local` e **0 file** in `/app/.media`, il dump Mongo non omette blob locali esistenti. Eventuali Base64 nel DB restano nel dump. Eventuali URL `/api/media` senza file sono già spezzati **prima** del dump.

2. **Quali verifiche mancano?**  
   Q1–Q4 (conteggi kind / Base64 length) su commerciale con auth dedicata; conferma campo esatto di `db.stats` (dataSize vs storageSize); destinazione A1/A2 e accesso URI per esecuzione.

3. **Destinazione minima sicura?**  
   **A2** disco Founder già cifrato (bridge) **oppure** A1 R2 privato ciphertext-only — entrambi ammessi dal SoT; A1 **non** creato (serve auth spesa/setup). Minimo per sbloccare: A2 sul laptop Founder senza creare bucket.

4. **I 10 GB gratuiti R2 bastano sulle dimensioni misurate?**  
   **Sì** (≈11 MB DB + media nulla ≪ 10 GB). Non implica auth a creare il bucket ora.

5. **Prossimo singolo passo per sbloccare EXT-001?**  
   **Esecuzione Founder Mode B su destinazione A2 (disco cifrato)** con URI commerciale letto in UI (anti-leak), **oppure** — se si insiste su Cursor — nuova auth che sblocchi URI Railway valido + OUTDIR cifrato/A1.  
   **Non** è necessario un altro giro di scansione FS produzione per i media.

---

## 8. Confini rispettati

Nessun Mongo commerciale · nessuna query live · nessun FS Railway aggiuntivo · nessun dump/upload/R2 · nessun restart/deploy/freeze · nessuna modifica codice applicativo · nessun merge #249/#250 · nessun secret nei report.
