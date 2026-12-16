# OMNIA-LOCAL — Problemi **risolti** (devono stare in codice + git)

**Regola Founder (10-Dic-2026):** ciò che è **realmente risolto** entra nel **codice** e nel **repo git** (commit sul branch; push/merge solo con autorizzazione).
**Non** confondere con i report in `.tmp-v4-build` (evidenza operativa).

**Branch SoT:** `main`
**Aggiornato:** 2026-12-14 · GTM-13 / O-P07 **S-10** chiuso (staging verificato; tip `00a8108` su `origin/main`)

---

## Come usare questa lista

| Campo | Significato |
|-------|-------------|
| Problema | Cosa era rotto / mancante |
| Fix | Dove nel codice / evidenza |
| Commit | SHA rilevante |
| GitHub / `main` | sì se pubblicato su `origin/main` |

---

## Chiusi in codice (su `main`)

| ID | Problema | Fix (path chiave) | Commit | GitHub | `main` |
|----|----------|-------------------|--------|--------|--------|
| S-01 | Invite magic-link fragile in client email (token solo in fragment) | invite / accept flow query-token | `9632228` (pre-squash) | **sì** | **sì** via `#250` → `ada06a4` |
| S-02 | Media pubblici / feed ImmobilCloud senza ACL adeguata | public listing ACL + feed visibility | `ea81d26` (pre-squash) | **sì** | **sì** via `#250` → `ada06a4` |
| S-03 | Crediti: no dual-source org\|user; ledger consume senza `assignee_user_id` / `credit_source` | `credit_wallet_service.py`, staging/billing API+UI, test GTM-06/06B/07, HAL Cap.9/19 | `04a00e0` (pre-squash) | **sì** | **sì** via `#250` → `ada06a4` |
| S-04 | **GTM-06C** — attribuzione ledger post-fix non dimostrata E2E persistente | E2E locale 2× FAL post V5-R2 · report closure | codice in `ada06a4` · SoT `4667ad8` | **sì** | **sì** |
| S-05 | **O-P01** — GO pilot / promozione prodotto (wallet+staging) non dichiarato | Dichiarazione Founder GO pilot supervisionato | SoT questo commit | **sì** (dopo push) | **sì** (dopo push) |

### Dettaglio S-03 (GTM-06B / V5-R2)

- Org-pool vs quota personale **senza blend**
- Staging: `credit_source=organization|user`
- Billing Main Admin: alloca a filiale **o** collaboratore
- Ledger: attribution su consume
- Test: `test_gtm06_*`, `test_gtm06b_*`, `test_gtm07_v5_r2_*` + FE creditSource
- Manuale/HAL v0.59 + `memory/GTM07_CODE_INTEGRITY_ATTESTATION.md`

### Dettaglio S-04 (GTM-06C E2E PASS · 10-Dic-2026)

- Report: `.tmp-v4-build/REPORT-GTM-06C-POST-LEDGER-E2E-CLOSURE.md`
- SHA-256 report (file su disco, verificato): `80A8566F6BF300CF73A894C7FE333A743F46C0B6CF2F23E21E1439A1260FCDAD`
- SHA-256 dichiarato in footer report (pre-append): `F4E8D3E238DF5A5B539A541CE330ED7BE0018D30471D957C8A66D740AD4A0CC8`
- Wallet `credit_wallet_service.py`: `F6A0B91EFBFDFB64E7A0A3DF4951251601F85C16D50BEC7E8022C453B64B541E`
- Evidence JSON: `7C11A40B80EF65D48D66D0A8A18AF0E2C7E6951F9868F3F04BC724F425B12236`
- Gen1 user job `c62aeea9-…`: `credit_source=user` + `assignee_user_id=12e8eb6d-…` · −18 · org invariato
- Gen2 org job `2edb43e9-…`: `credit_source=organization` · senza assignee · −18 · user invariato
- FAL: **2**/2 · nessun retry · saldi 22/22 → 4/4
- Base evidenza per GO pilot (con S-03) · dichiarazione GO → **S-05**

### Dettaglio S-05 (O-P01 · GO pilot supervisionato · 10-Dic-2026)

**Dichiarazione Founder (registrata fedelmente):**

> DICHIARO GO PILOT SUPERVISIONATO OMNIA — perimetro wallet + staging, sulla base delle evidenze S-03 e S-04 e della chiusura GTM-06C.

**Perimetro autorizzato:** esclusivamente pilot supervisionato · **wallet + staging** (dual-source, ledger attribution post GTM-06C).

**Esclusioni esplicite (NON autorizzate da questo GO):**

- deploy o operazioni Production;
- Stripe Live o attivazione commerciale self-service;
- backfill storico;
- interventi DR o attività sull'incidente del 30 novembre;
- modifiche infrastrutturali fuori dal perimetro pilot.

**Evidenze collegate:** S-03 · S-04 / GTM-06C · report `.tmp-v4-build/REPORT-GTM-06C-POST-LEDGER-E2E-CLOSURE.md` · SoT commit GTM-06C `4667ad8`.

---

## Chiusure operative staging (evidenza report — non equivalgono a commit `main`)

Track Founder 10-Dic-2026 (wallet → provider → generate Gemini → delivery). Dettaglio in `.tmp-v4-build/REPORT-GTM-10B|11*|12-*.md`.

| Step | Verdetto | SHA256 report (file) |
|------|----------|----------------------|
| GTM-10B VS exec | PASS | `73242b5741a852e5729c127805316da9194e7995559ad940b8a363b4cbb4c5ec` |
| GTM-11E Gemini generate | PASS | `3e6bd6b5fceb3445fac0057cbef85436f5b985d6c1175afb95c227888808f4ae` |
| GTM-11D-EXEC funding 18 | PASS | `38a3783079b7ef4773523434b42c0772f20c9d3fc8f5bd5797076358fa60e014` |
| GTM-12 delivery A/B | PASS | `de4ad2a6e52d504c084f95894a6481d14cfd9ec8eab91ffeb8f1389208f76e55` |

**Job SoT Gemini:** `0b0c7176-0fab-4791-b43f-3bd3b1b96086` · A addebitato · B isolato.

### S-06 — Delivery hardening `variant_url` (commit locale)

**Commit:** `87c6b210338caa53f714a37dc61460f918f47d77`
**File:** `staging_api.py` (`variant_url` fallback) · `VirtualStagingPage.jsx` (thumb history) · SoT GTM-10B→12
**Stato:** implementato verificato in unit locale · **non** deployato su staging · push non eseguito.

### S-07 — O-P06 codice locale (agency ACL + reopen + property save wiring)

**Ambito risolto in codice (locale, unit PASS):**

- `_job_access_query` / `_find_job_accessible` — get / history / download / dataurl / save-to-property agency-readable
- delete resta owner-only
- FE: click cronologia → reopen job; refresh history; `property_id` inviato su save-to-property; hint se manca immobile
- Test: `backend/tests/test_op06_staging_agency_acl.py` (7 passed)

### S-08 — O-P06 staging deploy API + smoke (PARTIAL → chiuso da S-09)

**Deploy:** `bf44ba8f-286b-4cf9-acea-b9e9fd09b73f` · tip upload `8bd8b0e` (include `87c6b21`) · progetto `omnia-api-staging` / env `0c3a72f1…` / svc `cebad879…`
**Metodo:** `railway up` worktree · **nessun** push `main` · **nessun** Production
**Verificato su staging:** A get/history/download · B 404 · save-to-property `gtm04ab-prop-a` · B delete denied
**Report:** `.tmp-v4-build/REPORT-O-P06-STAGING-E2E.md`

### S-09 — O-P06 peer same-agency E2E (CHIUSO ops)

**Peer:** `info@nicastroimmobiliare.it` · role `agent` · agency `gtm04ab-ag-a` (invite+accept ufficiali)
**FE staging:** tip `8bd8b0e` / branch `op06/fe-staging-8bd8b0e`
**Verificato:** peer get/history/download job `0b0c7176…` · UI reopen cronologia · no generate
**Residuo:** DELETE peer deny non riprovato runtime (skip Founder); codice owner-only
**Report:** `.tmp-v4-build/REPORT-O-P06-PEER-E2E-CLOSURE.md`

### S-10 — GTM-13 / O-P07 VS asset → scheda immobile (CHIUSO · staging verificato)

**Codice:** `00a81086aa1c9c8407136f348e303391d08faa2c` su `main` / `origin/main`
**Ambito risolto:**

- save-to-property pinna `property_id` + `saved_to_property_id`
- fascicolo recupera via `$or` + `agency_id` + `variant_url` fallback
- UI agenzia: badge «Render VS» · `is_virtual_staging` su onAddPhoto
- test: `backend/tests/test_gtm13_vs_property_asset.py`

**Railway staging:** deploy `087b2a3d-2bc5-461e-b9f4-f63eb665c9fb` · progetto `omnia-api-staging` · `OMNIA_ENV=staging` · DB `omnia_staging_e2e` · health API **HTTP 200**
**Vercel staging:** deploy `dpl_5HuTjVkttpUe9aRtz5Pnj5NT6Wkt` · alias `https://omnia-frontend-staging.vercel.app`
**Smoke:** API + UI **PASS** · ACL same-agency + deny cross-agency **PASS** · save/fascicolo/miniatura/badge **PASS** · **nessuna** generate · **nessuna** spesa crediti
**Production commerciale:** **non** toccata · Stripe Live **non** toccato

**Residuo NON funzionale (resta OPEN, non riapre GTM-13):** O-P08 overlap grafico badge «Render VS» / pulsante copertina.
**Report:** `.tmp-v4-build/REPORT-GTM-13-PUSH-DEPLOY-SMOKE.md` · Founder attest FE deploy/UI 14-Dic-2026

Helper secret-safe GTM-11D1 under `.tmp-v4-build/` (ops, non prodotto `main`).

---

## Prossimo passo tecnico (non è “problema prodotto”)

1. ~~Push branch / merge `#250`~~ → **fatto**.
2. ~~GTM-06C E2E + SoT~~ → **fatto** (S-04).
3. ~~O-P01 GO pilot supervisionato~~ → **fatto** (S-05).
4. ~~GTM-10B→12 staging ops~~ → **fatto** (report `.tmp-v4-build`; STOP sera 10-Dic).
5. ~~Commit locale delivery `variant_url`~~ → **fatto** (S-06 · `87c6b21`).
6. ~~O-P06 codice locale~~ → **fatto** (S-07).
7. ~~Deploy staging API tip O-P06~~ → **fatto** (S-08).
8. ~~Peer smoke + FE reopen~~ → **fatto** (S-09).
9. ~~GTM-13 / O-P07 staging verificato~~ → **fatto** (S-10 · `00a8108`).
10. **Deploy produzione / Stripe Live / DR / backfill:** ancora **no**.
11. Aperti residui (O-P08 cosmetico + HOLD pre-pilot): vedi `memory/OMNIA_LOCAL_OPEN_ISSUES.md`.
