# EXT-001 A2 — Auth B Execution Result

**Data esecuzione:** 2026-12-02 Europe/Rome  
**Data chiusura documentale (A3-DOC):** 2026-12-02 Europe/Rome  
**Runbook:** `docs/ops/EXT001-A2-WINDOWS-VERACRYPT-RUNBOOK.md` **v1.4 FINAL**  
**Autorizzazione:** §9 @ `4f5945e` · `docs/ops/FOUNDER-AUTH-REQUEST-EXT001-A2-AUTH-B.md`  
**Esecutore:** Founder PC Windows + WSL2 Ubuntu · Cursor agent locale  
**Verdetto:** **PASS CON LIMITAZIONI**

---

## Distinzioni obbligatorie

| Livello | Stato |
|---------|--------|
| Backup **acquisito** (archive Mode B su volume cifrato) | **Sì** |
| Backup **verificato** L1–L3 (exit, size, SHA-256, gzip, dryRun locale) | **Sì** |
| Protezione **DR** (seconda copia indipendente + restore reale) | **No** |
| Restore reale / Auth C | **Non eseguito · non autorizzato** |
| PIT / L4 / RPO-RTO dimostrati | **No** |
| Integrità commerciale post-incidente | **Non dichiarata** (fuori scope Auth B) |

---

## Storia esecutiva (sintesi)

| Fase | Esito |
|------|--------|
| Tentativo Cloud Linux (2026-12-01) | **STOP wrong host** — dump non avviato · report `EXT001-A2-AUTH-B-EXEC-STOP-WRONG-HOST-2026-12-01.md` |
| Prep WSL tools / VeraCrypt / SSH locale | Completata sul PC Founder |
| Tunnel Railway | Aperto manualmente dal Founder · servizio **`MongoDB`** · `omnia-api` / `production` · `127.0.0.1:27017` |
| Dump Mode B | **PASS** (agent locale, tunnel preesistente, nessun secondo `railway connect`) |
| Chiusura tunnel | Confermata Founder (Ctrl+C) · porta 27017 libera prima delle verify |
| SHA-256 + gzip -t | **PASS** |
| `mongorestore --dryRun` → `127.0.0.1:27018` | **PASS** · 57 namespace `omnia.*` |
| Arresto mongod temporaneo | **PASS** |
| MANIFEST su volume cifrato | Creato (senza segreti) |
| Dismount VeraCrypt `V:` | **Confermato dal Founder** (non acquisito come output tecnico di sistema in questo report) |

---

## Identità destinazione (senza segreti)

| Campo | Valore |
|-------|--------|
| Project | `omnia-api` · ID `1b31e62e-7ba7-4082-b643-72d221ee7fbe` |
| Environment | `production` |
| Servizio dump | **`MongoDB`** (non `MongoDB-mkOx`) |
| Database | `omnia` |
| Mode | **B** · standalone · **senza** `--oplog` |

Allineato ad Auth A PASS (`docs/reports/EXT001-A2-AUTH-A-RESULT-2026-12-01.md`).

---

## Artefatti (volume VeraCrypt)

Container: `D:\OMNIA-DR\omnia-ext001.hc` (riutilizzato, non ricreato).

Directory procedura (quando montata come `V:` / `/mnt/v`):

`V:\omnia-dr\p0-20261202T141436\`

| Artefatto | Valore |
|-----------|--------|
| Archivio | `omnia-commercial-20261202T143614.archive.gz` |
| Dimensione | **2 622 672** byte |
| SHA-256 | `998749cea33d25e549ed236c78fd58ce39ffb64df9375419afb41484fee50ddc` |
| `mongodump.exit` | `0` |
| `*.sha256` | presente |
| `MANIFEST.json` | presente (non sensibile) |

Al momento della chiusura documentale il volume risulta **smontato** (conferma Founder). Il contenuto resta nel container cifrato.

---

## Matrice L1–L3

| Controllo | Evidenza | Verdetto |
|-----------|----------|----------|
| L1 dump | exit 0 · size > 0 · path solo sotto `V:`/`/mnt/v` | **PASS** |
| L2a SHA-256 | hash sopra · file `.sha256` | **PASS** |
| L2b gzip | `gzip -t` PASS | **PASS** |
| L2b dryRun | host/port espliciti `127.0.0.1:27018` · dbpath su C: · no `--drop` · tunnel già chiuso | **PASS** |
| L3 ns | 57 namespace `omnia.*` osservati nel dryRun | **PASS** |
| L4 / PIT | Mode B standalone | **FAIL / non applicabile** |

---

## Limitazioni e residui (vincolanti)

1. **Mode B = non-PIT** cross-collection sotto write concorrenti.  
2. **dryRun ≠ restore reale.**  
3. **RPO/RTO non misurati** come processo ripetibile.  
4. **Seconda copia indipendente assente** → Toshiba / unico `.hc` = **SPOF**.  
5. **Auth C / restore / EXT-002 / rollback / merge** non autorizzati da Auth B.  
6. **Residuo password:** durante `mongodump` la password è transitata in argv di processo (non loggata nei report SoT). Valutare rotazione con auth dedicata se il Founder non esclude residui OS — **non** eseguita in Auth B.  
7. Runbook v1.4 può ancora contenere frasi obsolete «Auth B non concessa» nel testo storico: la SoT auth/esito è questo report + registry.

---

## Perimetro rispettato

| Operazione | Stato |
|------------|-------|
| Dump `--db omnia` Mode B | Eseguito |
| Scritture Mongo commerciali oltre lettura dump | **Nessuna** |
| Restore reale | **Non** eseguito |
| Auth C | **Non** avviata |
| Mutazioni Railway / deploy / restart | **Nessuna** |
| Formattazione / ricreazione `.hc` | **Nessuna** |
| Seconda copia off-site | **Non** eseguita |

---

## Verdetto

**AUTH B PASS CON LIMITAZIONI**

Backup materiale Mode B acquisito e verificato (L1–L3) su volume VeraCrypt.  
**Non** equivale a DR PASS, restore readiness, PIT o GTM READY.

Prossimi passi tipici (auth separate): seconda copia `.hc` (A3-COPY) · G2 forensics RO · Auth C restore isolato.
