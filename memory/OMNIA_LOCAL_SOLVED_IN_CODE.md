# OMNIA-LOCAL — Problemi **risolti** (devono stare in codice + git)

**Regola Founder (10-Dic-2026):** ciò che è **realmente risolto** entra nel **codice** e nel **repo git** (commit sul branch; push/merge solo con autorizzazione).  
**Non** confondere con i report in `.tmp-v4-build` (evidenza operativa).

**Branch:** `cursor/ciclo2-deep-tenant-isolation-b894`  
**Aggiornato:** 2026-12-10

---

## Come usare questa lista

| Campo | Significato |
|-------|-------------|
| Problema | Cosa era rotto / mancante |
| Fix | Dove nel codice |
| Commit locale | SHA sul PC |
| Su GitHub? | sì solo dopo **push** |
| Su `main`? | sì solo dopo **merge** (#249/#250 = EXT-005) |

---

## Chiusi in codice (commit locali, push pending)

| ID | Problema | Fix (path chiave) | Commit | GitHub | `main` |
|----|----------|-------------------|--------|--------|--------|
| S-01 | Invite magic-link fragile in client email (token solo in fragment) | invite / accept flow query-token | `9632228` (pre-squash) | **sì** | **sì** via `#250` → `ada06a4` |
| S-02 | Media pubblici / feed ImmobilCloud senza ACL adeguata | public listing ACL + feed visibility | `ea81d26` (pre-squash) | **sì** | **sì** via `#250` → `ada06a4` |
| S-03 | Crediti: no dual-source org\|user; ledger consume senza `assignee_user_id` / `credit_source` | `credit_wallet_service.py`, staging/billing API+UI, test GTM-06/06B/07, HAL Cap.9/19 | `04a00e0` (pre-squash) | **sì** | **sì** via `#250` → `ada06a4` |

### Dettaglio S-03 (GTM-06B / V5-R2)

- Org-pool vs quota personale **senza blend**
- Staging: `credit_source=organization|user`
- Billing Main Admin: alloca a filiale **o** collaboratore
- Ledger: attribution su consume
- Test: `test_gtm06_*`, `test_gtm06b_*`, `test_gtm07_v5_r2_*` + FE creditSource
- Manuale/HAL v0.59 + `memory/GTM07_CODE_INTEGRITY_ATTESTATION.md`

---

## Già sul branch remoto GitHub (tip `18855a9`) ma **non** su `main`

Lavoro Ciclo 2 / EXT-001 / ops docs tip PR #250 — **traccia su GitHub sì**, integrazione `main` **no** finché non merge Founder.

---

## Prossimo passo tecnico (non è “problema prodotto”)

1. ~~**Push** del branch~~ → **fatto** (10-Dic-2026).  
2. ~~Merge `#250` su `main`~~ → **fatto** squash `ada06a4` (10-Dic-2026); `#249` chiusa senza merge.  
3. **Deploy produzione / Stripe Live:** ancora **no** (non autorizzati).  
4. Aperti residui: vedi `memory/OMNIA_LOCAL_OPEN_ISSUES.md`.
