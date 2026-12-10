# OMNIA-LOCAL — Problemi **ancora da affrontare** (lista consultabile)

**Regola Founder (10-Dic-2026):** ciò che **non** è ancora risolto **non** si finge chiuso nel codice. Resta qui, consultabile, finché non c’è fix verificato → allora migra in `memory/OMNIA_LOCAL_SOLVED_IN_CODE.md` + commit.

**Questa lista non sostituisce** i report dettagliati in `.tmp-v4-build/` o `docs/reports/`: è l’**indice operativo** Founder.

**Aggiornato:** 2026-12-10 · branch `cursor/ciclo2-deep-tenant-isolation-b894`

---

## Legenda stato

| Stato | Significato |
|-------|-------------|
| APERTO | da fare / da decidere |
| BLOCCATO | serve auth o dipendenza esterna |
| HOLD | volutamente non toccare (gate) |
| PARZIALE | pezzo fatto, chiusura non dichiarabile |

---

## A — Prodotto / pilot (GTM)

| ID | Tema | Stato | Nota breve | Evidenza |
|----|------|-------|------------|----------|
| O-P01 | GO GTM-06C / promozione pilot wallet+staging | APERTO | Fix ledger V5-R2 in codice; GO **non** firmato | `REPORT-GTM-07-V5-*`, attestazione |
| O-P02 | Re-run E2E Virtual Staging post-fix (FAL) con ledger attribution verificata su job nuovi | APERTO | R2/R3 = test/FakeDB; non obbligato nuovo generate | V5 E2E era PARTIAL pre-fix |
| O-P03 | Backfill righe `cc_credit_ledger` storiche senza `assignee_user_id` | APERTO | **Non** fatto di proposito in R2/R3 | V5-R1/R2 |
| O-P04 | Reindex live HAL Knowledge post v0.59 | APERTO | YAML/md aggiornati in commit; reindex ambiente = dopo | IMPORT_HAL v0.59 |
| O-P05 | Working tree sporco residuo (script, yarn.lock, ci, rumore `.tmp`) | PARZIALE | Non è un bug prodotto unico; da triage commit/ignore | `git status` |

---

## B — Git / integrazione repo

| ID | Tema | Stato | Nota breve | Evidenza |
|----|------|-------|------------|----------|
| O-G01 | **Push** branch tip `0d28bc6` | **CHIUSO** (10-Dic-2026) | Push eseguito · tip remoto = locale | era `18855a9` → `0d28bc6` |
| O-G02 | Merge PR **#249** (RBAC) su `main` | **CHIUSO** (10-Dic-2026) | PR **closed without merge** · contenuto assorbito da #250 | GitHub `merged=false` |
| O-G03 | Merge PR **#250** (deep tenant) su `main` | **CHIUSO** (10-Dic-2026) | **Merged** (squash) → `ada06a4` · **no deploy** | GitHub `merged_at=2026-12-10T11:53:15Z` |

---

## C — Sicurezza / incidente / DR (non “fix codice” da soli)

| ID | Tema | Stato | Nota breve | Evidenza |
|----|------|-------|------------|----------|
| O-S01 | Impatto dati incidente commerciale 30-nov | APERTO / HOLD | Mutazione dati **non verificata** | EXT-001 G2-A/G2-B |
| O-S02 | Aggregati Mongo RO produzione (counts/indexes) | BLOCCATO | Richiesta **non firmata** | EXT-001-G2B-MONGO-RO-AGG |
| O-S03 | Seconda copia DR / restore reale / RPO-RTO | APERTO | Auth B materiale ok; DR non chiusa | docs DR + Auth B |
| O-S04 | Stripe Live / email reali | HOLD | EXT-006 vietato | registry |
| O-S05 | Restart/redeploy/rollback API commerciale | HOLD | EXT-004 vietato pre-G1 | registry |

---

## D — Fuori scope codice (ops locale)

| ID | Tema | Stato | Nota |
|----|------|-------|------|
| O-D01 | Secret `FAL_KEY` solo locale `.env` | OK ops | **Non** commitare |
| O-D02 | Masse report `.tmp-v4-build` | APERTO policy | Diario locale; non obbligatorio tutto in git — questa lista è il ponte |

---

## Regola di passaggio APERTO → RISOLTO

1. Fix nel codice (+ test se applicabile).  
2. Verifica (test / smoke dichiarato).  
3. Commit sul branch.  
4. Spostare la riga da **questa** lista a `OMNIA_LOCAL_SOLVED_IN_CODE.md`.  
5. Push/merge solo con auth Founder.
