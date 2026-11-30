# Audit codice — dove OMNIA conserva foto e documenti

**Data:** 2026-11-30 Europe/Rome  
**Scope:** sola lettura codice · **nessuna** modifica prodotto · **nessun** R2 · **nessuna** ricerca cieca su FS produzione  
**Contesto Founder:** `LOCAL_STORAGE_ROOT` unset · `/app/.media` **204 KB / 0 file** · DB ≈ **10,92 MB** · **`STORAGE_BACKEND=local` VERIFICATO**  
**Verdetto copertura EXT-001:** `docs/reports/EXT001-MEDIA-COVERAGE-FINAL-VERDICT-2026-11-30.md` → **A sufficiente; B opzionale vuoto; C no**.

---

## Verdetto in una frase

I binari “nuovi” (post Sprint 4 GAP #1) **non** stanno in Mongo come blob primario: il DB tiene **metadati + URL**; i byte passano da `shared.storage.objstore` verso **filesystem locale** (`STORAGE_BACKEND=local`, default) **oppure** verso **Emergent Object Store** esterno (`STORAGE_BACKEND=emergent`). Su Railway con image attuale, il default locale **coincide** con il volume `/app/.media`. Con backend **local** verificato e tree a **0 file**, non ci sono blob locali da includere oltre al dump; Base64/URL in Mongo restano **da conteggiare** (query non eseguite).

---

## 1. Architettura storage (codice)

File SoT: `backend/shared/storage/objstore.py`.

| Env | Effetto |
|-----|---------|
| `STORAGE_BACKEND` unset / `local` | `put_object` scrive sotto `LOCAL_STORAGE_ROOT` o default |
| `STORAGE_BACKEND=emergent` | HTTP PUT/GET su `https://integrations.emergentagent.com/objstore/api/v1/storage` (servizio esterno Emergent; auth via `EMERGENT_LLM_KEY` / Gemini) |
| `LOCAL_STORAGE_ROOT` | Root FS; se unset → `Path(objstore.py).parents[2] / ".media"` |

**Layout Railway (`Dockerfile.railway`):** `COPY backend/ .` → codice in `/app/…` → default root = **`/app/.media`**.  
Allineato al volume documentato in `RAILWAY_DEPLOY.md` / `memory/DECISIONS.md`.  
**Conclusione path:** non c’è un secondo default nascosto tipo `/app/backend/.media` sull’immagine commerciale attuale.

`.env.example`: `STORAGE_BACKEND=local` · `emergent` marcato **legacy**.

**Non implementato nel codice attuale:** S3/R2 come backend `objstore` (cenni aspirazionali in `memory/DEPLOY_VERCEL.md` — non wire runtime).

---

## 2. Fotografie immobili (gestionale)

| Flusso | Endpoint / modulo | Dove finiscono i byte | Cosa resta in Mongo |
|--------|-------------------|------------------------|---------------------|
| Upload su immobile esistente | `POST …/properties/{id}/photos/upload` (`properties.py`) | `put_object` → `omnia/properties/{prop_id}/{photo_id}.{ext}` | `photos[]` con `url: /api/media/omnia/properties/…` |
| Upload pre-create | `POST …/photos/upload-tmp` | `omnia/agencies/{agency_id}/photos/…` | URL restituito al client, poi embedded in `photos[]` |
| Serve pubblico | `GET /api/media/{path}` (`media.py`) | `get_object(path)` | — |
| Legacy | storico Base64 | **dentro** `photos[].url` come `data:image/…;base64,…` | blob nel documento |
| Migrazione | `scripts/migrate_photos_to_objstore.py` | Base64 → objstore + rewrite URL | URL `/api/media/…` |

**Lettura:** il passthrough media **non** legge da Mongo i binari; solo path → objstore.

---

## 3. Documenti e altri binari

| Tipo | Prefisso objstore | Modulo | Note |
|------|-------------------|--------|------|
| Fascicolo (multipart) | `omnia/fascicolo/{property_id}/` | `fascicolo.py` | Mongo: `documents[].storage_path` (+ meta); **non** servito da `/api/media` pubblico (D-095 blocked) |
| Fascicolo legacy | — | stesso | `documents[].file_data` **base64 in Mongo** |
| Modulistica PDF | `omnia/modulistica/{agency_id}/` | `modulistica.py` | blocked su passthrough pubblico |
| KYC / ops | `omnia/ops-kyc/{agency_id}/` | `agencies.py` / `founder_bridge.py` | blocked pubblico |
| Video listing | `omnia/properties/…/videos/` · `omnia/agencies/…/videos/` | `properties.py` | |
| Planimetrie | `omnia/agencies/{agency_id}/floor_plans/` | `properties.py` | |
| Micro-tour MP4 | `omnia/videos/{id}.mp4` | `micro_tour_video.py` | + cache video opzionale |
| B2C ImmobilCloud | `omnia/private/{user_id}/…` | `immocloud/private_listings.py`, staging | Auth owner su `/api/media` |
| Branding logo | `omnia/private/{uid}/branding/…` | `agencies.py` | |
| Staging AI preview | `omnia/private/…/staging…` | `staging_media.py` / `staging_b2c.py` | |
| Import portali | URL esterne | `properties_import.py` | può salvare **URL http(s)** senza scaricare su objstore |
| fal.ai | upload temporanei | staging/erase/Kling | **non** SoT durable listing; risultato utile passa poi da `put_object` o resta URL fal |

---

## 4. Interpretazione dei fatti Founder

| Fatto | Interpretazione da codice |
|-------|---------------------------|
| `LOCAL_STORAGE_ROOT` non impostata | Su Railway OK: default = `/app/.media` (volume). |
| `/app/.media` con **0 file** | Con `STORAGE_BACKEND=local`: **nessun** blob locale scritto (o volume nuovo/wipe). **Non** prova che le foto non esistano. |
| DB ≈ 10,92 MB | Compatibile con: pochi/nessun Base64 pesante · URL `/api/media/…` o http esterni · binari fuori Mongo. |

**Stato post-verifica Variable (Founder):** ipotesi (1) Emergent **scartata** per lo stato attuale (`STORAGE_BACKEND=local`). Restano da chiudere con aggregati (non eseguiti): Base64 in Mongo, URL `/api/media` (possibili orfani), URL http esterni.

---

## 5. Cosa includere nel backup (percorso effettivo)

| Asset | Incluso da | Azione EXT-001 |
|-------|------------|----------------|
| Metadati + URL + eventuali Base64/`file_data` | `mongodump --db=omnia` | **Sì** (già in mandato) |
| Blob locali sotto `/app/.media` | volume API | Solo se `STORAGE_BACKEND=local` **e** tree non vuoto; oggi Founder vede **0** → archivio media locale **vuoto o N/A** |
| Blob Emergent | API objstore esterna | **Non** coperti da tar di `/app/.media`; serve procedura dedicata (export Emergent / riscrittura backend) — **fuori** da tar volume |
| URL esterni | solo riferimento in Mongo | Dump DB conserva URL; **non** i byte remoti |
| fal temporanei | no | Non SoT |

**Calcolo spazio media:** finché non si sa il backend e il conteggio URL, **non** usare 5 GB volume come proxy della size foto. DB 10,92 MB è bound utile solo per il dump Mongo compresso.

---

## 6. Prossimi controlli Founder (senza esplorare FS a caso)

**A — Variable (UI, senza screenshot secret):** valore di `STORAGE_BACKEND` (e se esiste `LOCAL_STORAGE_ROOT`).

**B — mongosh read-only (solo aggregati, no dump URL lunghi):**

```javascript
// Forma URL foto (conteggi)
db.properties.aggregate([
  { $unwind: { path: "$photos", preserveNullAndEmptyArrays: false } },
  { $project: {
      kind: {
        $switch: {
          branches: [
            { case: { $eq: [ { $substrBytes: ["$photos.url", 0, 11] }, "/api/media/" ] }, then: "api_media" },
            { case: { $eq: [ { $substrBytes: ["$photos.url", 0, 5] }, "data:" ] }, then: "base64" },
            { case: { $eq: [ { $substrBytes: ["$photos.url", 0, 4] }, "http" ] }, then: "http" }
          ],
          default: "other_or_empty"
        }
      }
  }},
  { $group: { _id: "$kind", n: { $sum: 1 } } }
])

// Documenti fascicolo: storage_path vs file_data
db.properties.aggregate([
  { $unwind: { path: "$documents", preserveNullAndEmptyArrays: false } },
  { $group: {
      _id: {
        has_path: { $cond: [{ $ifNull: ["$documents.storage_path", false] }, true, false] },
        has_b64: { $cond: [{ $ifNull: ["$documents.file_data", false] }, true, false] }
      },
      n: { $sum: 1 }
  }}
])
```

**C — Se prevale `api_media` + `STORAGE_BACKEND=emergent`:** i file sono **fuori** Railway disk → piano backup media = export Emergent (auth separata), non tar `/app/.media`.  
**D — Se prevale `base64`:** i byte sono **nel dump Mongo** (attenzionare size reale post-dump).  
**E — Se `api_media` + `local` ma tree vuoto:** possibile perdita blob / volume sbagliato / deploy che non scrive — **gap operativo**, da trattare come incidente storage, non come “foto inesistenti”.

---

## 7. Confini rispettati

- Nessuna modifica codice  
- Nessun R2 / spesa  
- Nessuna ricerca cieca su altre cartelle produzione  
- Nessun dump / restart / deploy  

**Prossimo passo:** Founder esegue A+B e riporta solo i **conteggi** `kind` / `STORAGE_BACKEND`; Cursor aggiorna il piano EXT-001 media di conseguenza.
