# OMNIA-LOCAL — Problemi **ancora da affrontare** (lista consultabile)

**Regola Founder (10-Dic-2026):** ciò che **non** è ancora risolto **non** si finge chiuso nel codice. Resta qui, consultabile, finché non c’è fix verificato → allora migra in `memory/OMNIA_LOCAL_SOLVED_IN_CODE.md` + commit.

**Questa lista non sostituisce** i report dettagliati in `.tmp-v4-build/` o `docs/reports/`: è l’**indice operativo** Founder.

**Aggiornato:** 2026-12-14 · GTM-13 / O-P07 **CHIUSO** (staging verificato · S-10) · residuo OPEN solo overlap grafico badge/copertina (O-P08, non bloccante)

---

## Legenda stato

| Stato | Significato |
|-------|-------------|
| APERTO | da fare / da decidere |
| BLOCCATO | serve auth o dipendenza esterna |
| HOLD | volutamente non toccare (gate) |
| PARZIALE | pezzo fatto, chiusura non dichiarabile |
| CHIUSO ops | verificato su staging / report; codice su `main` solo se indicato |

---

## A — Prodotto / pilot (GTM)

| ID | Tema | Stato | Nota breve | Evidenza |
|----|------|-------|------------|----------|
| O-P03 | Backfill righe `cc_credit_ledger` storiche senza `assignee_user_id` | APERTO | **Non** fatto di proposito; Founder non autorizza backfill solo per uniformare storico | V5-R1/R2 · gate ChatGPT |
| O-P04 | Reindex live HAL Knowledge post v0.59 | APERTO | YAML/md aggiornati in commit; reindex ambiente = dopo | IMPORT_HAL v0.59 |
| O-P05 | Working tree sporco residuo (script, yarn.lock, ci, rumore `.tmp`) | PARZIALE | Helper/report GTM in `.tmp-v4-build` (non obbligatori in git); delivery hardening già in commit locale | `git status` |
| O-P06 | VS delivery agency-wide + save-to-listing E2E | CHIUSO ops | Peer `info@nicastroimmobiliare.it` agent su ag-A: get/history/download + UI reopen PASS · FE tip `8bd8b0e` · API già PASS · B isolation pregressa PASS · residuo: DELETE peer non riprovato runtime (skip) | REPORT-O-P06-PEER-E2E-CLOSURE |
| O-P07 | GTM-13 (VS asset → scheda immobile) | CHIUSO ops | Migrato in SOLVED **S-10** · commit `00a8108` · Railway `087b2a3d…` · Vercel `dpl_5HuTjVkttpUe9aRtz5Pnj5NT6Wkt` · smoke API+UI PASS · **non** blocker funzionale | REPORT-GTM-13-PUSH-DEPLOY-SMOKE · S-10 |
| O-P08 | Overlap grafico badge «Render VS» / pulsante copertina | APERTO | Cosmetico · **non bloccante** · **non** riapre GTM-13 / O-P07 | Founder attest 14-Dic-2026 |

### Track staging GTM (10-Dic-2026) — chiusure operative

| Step | Esito | Nota |
|------|-------|------|
| GTM-10B | **PASS** | VS fal una generate · A 18→0 · B=0 · job precedente a 11E |
| GTM-11 → 11E | **PASS** | Gemini critic reale · job `0b0c7176…` · funding `gtm11-*-v1` · path secret-safe Mongo |
| GTM-12 | **PASS** | Retrieve/download/history A OK · B 404 · nessuna nuova generate |
| GTM-13 | **PASS** | VS→scheda · save/`property_id`/fascicolo/badge/ACL · tip `00a8108` · Railway `087b2a3d…` · Vercel `dpl_5HuTjVk…` · no generate smoke · Production non toccata · residuo UI O-P08 |
| Pin staging | `23ad930c…` / env `0c3a72f1…` / svc `cebad879…` · tip noto `3b2f155e…` | canonical URL Railway (label «production» ≠ commerciale) |

**Esclusioni ancora HOLD:** Production · Stripe Live · DR/30-nov · backfill · deploy remoto senza auth · seconda generate non autorizzata.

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
