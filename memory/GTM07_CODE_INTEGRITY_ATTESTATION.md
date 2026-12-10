# OMNIA — Attestazione integrità codice (locale this computer)

**Data:** 2026-12-10 · Europe/Rome  
**Richiesta Founder:** aggiornare manuale HAL + confermare immersione del lavoro fatto su questo PC.  
**Branch working tree:** `cursor/ciclo2-deep-tenant-isolation-b894`  
**HEAD al momento della prima stesura:** `ea81d26…` · **post-commit immersione:** `04a00e0`  
**Runtime locale verificato (pre-liste):** Mongo PID **19** · API PID **967** · Preview PID **164** · `/api/health` **200**  
**SoT liste Founder:** `memory/OMNIA_LOCAL_SOLVED_IN_CODE.md` · `memory/OMNIA_LOCAL_OPEN_ISSUES.md`

---

## Verdetto (onesto, per voce)

| Voce | Stato |
|------|--------|
| Codice prodotto GTM-06B / GTM-07 V5-R2 immerso nel **working tree** locale | **implementato e verificato** |
| Stesso codice **caricato** nel processo API locale (PID 967) | **implementato e verificato** |
| Test attribuzione ledger V5-R2 | **implementato e verificato** (3 passed) |
| Manuale Cap.9 / Cap.19 + HAL YAML allineati al comportamento dual-source | **implementato** (reindex live = fase successiva) |
| Commit git immersione (`04a00e0`) | **implementato** |
| Push `origin` | **fase successiva** — non eseguito |
| Dichiarazione «tutto su GitHub = tip locale» | **non vera** finché manca push (`ahead` vs `18855a9`) |
| Backfill righe ledger E2E storiche senza `assignee_user_id` | **aperto** → lista `OMNIA_LOCAL_OPEN_ISSUES` O-P03 |
| Chiusura GO GTM-06C | **aperto** → O-P01 |

**Sintesi:** codice immerso e **committato in locale** (`04a00e0`). GitHub branch tip ancora indietro finché non c’è push. Aperti = solo la lista OPEN, non “chiusi a parole”.

---

## 1. Immersione prodotto (working tree)

| Area | File | Evidenza |
|------|------|----------|
| Wallet / ledger | `backend/shared/billing/credit_wallet_service.py` | SHA-256 `F6A0B91EFBFDFB64E7A0A3DF4951251601F85C16D50BEC7E8022C453B64B541E` · `_append_ledger(..., assignee_user_id, credit_source)` · org-pool vs personale |
| Billing API | `backend/apps/billing/routes.py` | allocazione filiale **o** collaboratore (diff −w presente) |
| Staging API | `backend/apps/immoweb/staging_api.py` | `credit_source` organization\|user · gate dual-balance · no blend |
| Staging engine | `backend/apps/immoweb/virtual_staging.py` | allineamento spend path (diff −w) |
| UI Staging | `frontend/src/apps/immoweb/components/StagingStudio.jsx` | scelta fonte crediti |
| UI Billing | `frontend/src/apps/immoweb/pages/BillingPage.jsx` | destinazione Filiale/Collaboratore + tabella quote personali |
| Test | `backend/tests/test_gtm07_v5_r2_ledger_attribution.py` | **untracked** · SHA `8A6713167270B503A30FCD1A2E6481D1B40C485331424D88C23D4D4C054AA37E` · **3 passed** (cwd `backend/`) |

Nota EOL: `credit_wallet_service.py` su disco risulta **CRLF**; il contenuto logico (diff `-w`) è quello atteso. Conversione LF = igiene repo (ENV-01), non altera la semantica.

---

## 2. Cosa **non** è «codice prodotto» (resta evidenza / ops)

- Report e helper sotto `.tmp-v4-build/REPORT-GTM-07-*` (audit trail locale).
- Fixture Mongo locale (`gtm07-v5-agency-001`, CC, utente provision) — dati, non source.
- `FAL_KEY` in `backend/.env` — secret locale; **non** da commitare.
- Restart API 773→967, bridge FAL, provision V5 — operazioni runtime documentate nei report.

---

## 3. HAL / manuale aggiornati in questa richiesta

| File | Contenuto |
|------|-----------|
| `memory/manuale/09-virtual-staging.md` | § addebito: dual-source, no blend, ledger V5-R2, no backfill storico |
| `memory/manuale/hal/09-virtual-staging.yaml` | `staging.crediti-costo` arricchito |
| `memory/manuale/19-impostazioni-agenzia.md` | §19.10.1bis wallet CC filiale/collaboratore |
| `memory/manuale/hal/19-impostazioni-agenzia.yaml` | `settings.billing-pagina-separata` arricchito |
| `memory/manuale/hal/IMPORT_HAL.md` | changelog **v0.59-gtm06b-v5r2-wallet** |
| `memory/manuale/hal/hal-index.json` | version bump **0.59-gtm06b-v5r2-wallet** (md5 YAML aggiornati; voci totali invariate) |

Reindex live HAL Knowledge: **fase successiva** (tipicamente post-commit / Founder), non eseguito qui.

---

## 4. Catena evidenza GTM-07 V5 (report locali)

| Step | Report | Verdetto report |
|------|--------|-----------------|
| Scope / VS IN | `REPORT-GTM-07-PILOT-SCOPE.md` · `REPORT-GTM-07-VS-IN-NEXT-STEP.md` | scope / GO blocker |
| V1…R4 | `REPORT-GTM-07-V1-*` / R3 / R4 | PARTIAL runner · runtime attest PASS |
| V5 provision / FAL / E2E | `REPORT-GTM-07-V5-PROVISION.md` … `V5-VIRTUAL-STAGING-E2E.md` | PARTIAL (ledger personale pre-fix) |
| R1 causa | `REPORT-GTM-07-V5-R1-LEDGER-ATTRIBUTION.md` | root cause |
| R2 fix | `REPORT-GTM-07-V5-R2-LEDGER-ATTRIBUTION-FIX.md` | **PASS** |
| R3 runtime | `REPORT-GTM-07-V5-R3-LEDGER-RUNTIME-VERIFICATION.md` | **PASS** · API 967 |

---

## 5. Cosa serve per «repo integro = GitHub»

1. Autorizzazione Founder al **commit** (file prodotto + test + memory HAL; **no** `.env` / secret).  
2. Eventuale normalizzazione LF su file toccati.  
3. Push sul branch (e PR/merge solo se richiesti).  
4. Reindex HAL live post-merge se si vuole RAG allineato in ambiente deployato.

Fino ad allora: **integrità locale sì** · **parità remoto no**.
