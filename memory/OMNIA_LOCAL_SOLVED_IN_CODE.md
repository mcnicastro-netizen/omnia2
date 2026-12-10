# OMNIA-LOCAL — Problemi **risolti** (devono stare in codice + git)

**Regola Founder (10-Dic-2026):** ciò che è **realmente risolto** entra nel **codice** e nel **repo git** (commit sul branch; push/merge solo con autorizzazione).  
**Non** confondere con i report in `.tmp-v4-build` (evidenza operativa).

**Branch SoT:** `main`  
**Aggiornato:** 2026-12-10 (O-P01 GO pilot supervisionato registrato)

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

## Prossimo passo tecnico (non è “problema prodotto”)

1. ~~Push branch / merge `#250`~~ → **fatto**.  
2. ~~GTM-06C E2E + SoT~~ → **fatto** (S-04).  
3. ~~O-P01 GO pilot supervisionato~~ → **fatto** (S-05).
4. **Deploy produzione / Stripe Live / DR / backfill:** ancora **no** (esclusi dal GO).
5. Aperti residui: vedi `memory/OMNIA_LOCAL_OPEN_ISSUES.md` (senza O-P01 / senza GTM-06C).
