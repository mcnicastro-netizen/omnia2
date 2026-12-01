# Report — Chiusura documentale EXT-001 A2 VeraCrypt **v1.4 FINAL**

**Data:** 2026-12-01 Europe/Rome  
**Branch:** `cursor/ciclo2-deep-tenant-isolation-b894`  
**Baseline precedente:** v1.3.1 @ `b7cb330`  
**Scope:** solo docs + test statici (+ lab mongod storico) · **nessun** Railway / Toshiba / Mongo commerciale  

---

## 1. Cosa è stato chiuso in v1.4

| Criticità | Azione |
|-----------|--------|
| Auth A vs mount Toshiba | Auth A **non** richiede montare `V:` |
| Auth C | Modello e EXT-003 allineati · mai restore commerciale |
| Checklist A/B/C ambigua | Rinominata P / Auth A / Auth B |
| Mongo `MongoDB` vs `MongoDB-mkDx` | Match obbligatorio via reference `omnia-api` |
| dryRun senza host | Vietato; preferenza `:27018` locale |
| mongod footprint | ~201 MB · **mai** dbpath su `V:` |
| Installer MSI/EXE | Hash calcolato ≠ matched official |
| Size dump | Stime + soglia allarme 100 MB · no delete unica copia L1 |
| FOUNDER-AUTH / registry | Allineati a v1.4 |
| Test statici | `backend/tests/test_ext001_a2_veracrypt_runbook_static.py` |

---

## 2. Lab mongod (storico, non ripetuto in questo ciclo)

| Misura | Valore |
|--------|--------|
| Lab | MongoDB **8.0.38** · Linux agent · dbpath vuoto |
| Size dopo init | **209 796 015 bytes ≈ 201 MB** |
| Stima «≪ 10 MB» | **Ritirata** |

---

## 3. Stato oggetti fisici (non toccati da Cursor)

| Oggetto | Stato dichiarato Founder | Azione Cursor |
|---------|--------------------------|---------------|
| `D:\OMNIA-DR\omnia-ext001.hc` | 512 MB · NTFS interno · vuoto di dump | **Nessuna** |
| Toshiba `D:` | NTFS · ~3,63 TB liberi | **Nessuna** |
| VeraCrypt 1.26.31 | Installato | **Nessuna** reinstall |
| Hash installer vs IDRIX | Aperto | Documentato come residuo |

---

## 4. Capacità DR effettiva

| Capacità | Stato |
|----------|-------|
| Destinazione cifrata pronta | Sì (contenitore vuoto di backup) |
| Copia materiale DB off-box | **No** |
| PIT Mode B | **No** |
| Seconda copia `.hc` / indipendenza Toshiba | **No** |
| Restore drill (Auth C) | **No** |

---

## 5. Verdetto

**PRONTA PER AUTH A** (documentale).  
**NON PRONTA PER AUTH B** · **Auth C** futura.  
Auth A/B/C **non** concesse in questo ciclo. Nessuna operazione esterna eseguita.

## 6. File SoT

- `docs/ops/EXT001-A2-WINDOWS-VERACRYPT-RUNBOOK.md` v1.4 FINAL  
- `docs/ops/FOUNDER-AUTH-REQUEST-COMMERCIAL-MONGO-COPY.md` v2.8  
- `docs/ops/EXTERNAL-OPERATIONS-AUTH-REGISTRY.md` · riga `EXT-001-A2V4`  
