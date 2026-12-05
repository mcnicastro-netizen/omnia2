# Registro autorizzazioni e operazioni esterne

**Regola:** nessuna operazione esterna fuori perimetro senza riga firmata (Founder).  
**Aggiornato:** 2026-12-02 Europe/Rome

| ID | Data (Europe/Rome) | Operazione | Ambiente | Dati | Rischio | Costo | Auth Founder | Eseguito | Esito |
|----|--------------------|------------|----------|------|---------|-------|--------------|----------|-------|
| EXT-001 | 2026-11-30 | Dump commerciale (v2.1) | Commerciale Mongo | DB `omnia` | L4 gap se Mode B | A1 R2 TBD | **AUTORIZZATA** (Founder→Cursor) · **STOP-PREFLIGHT** | No | Vedi `EXT001-EXECUTION-STOP-PREFLIGHT-2026-11-30.md` |
| EXT-001-DEC2 | 2026-11-30 | Preflight topologia/versione Mongo (solo Founder) | Commerciale console RO | Metadati non sensibili | Basso | €0 | **AUTORIZZATA** | **PASS** Founder | standalone 8.0.38; 57 coll.; Mode A N/A |
| EXT-DR-PLAN | 2026-11-30 | Piano DR definitivo (solo docs) | Repo | — | Nullo | €0 | N/A (docs) | Docs only | `OMNIA-DR-FINAL-ARCHITECTURE-AND-EXECUTION-PLAN.md` |
| EXT-DR-COMPLETE | 2026-11-30 | DR complete recovery + GTM readiness (docs) | Repo | — | Nullo | €0 | N/A (docs) | Docs only | `OMNIA-DR-COMPLETE-RECOVERY-AND-GTM-READINESS.md` |
| AUTH-NAMES-57 | 2026-11-30 | Solo `getCollectionNames` (Founder) | Console Mongo RO | Solo nomi | Nullo | €0 | **AUTORIZZATA** | **PASS** | 57 nomi; diff 36/21/15 vs bak JSONL |
| EXT-001-CHECK | 2026-11-30 | Pre-exec final check (docs only) | Repo | — | Nullo | €0 | N/A | Docs | PASS-P0 accettabile; L4 no; dump non eseguito |
| EXT-001-OPS3 | 2026-11-30 | Chiusura ops: media/spazio/wipe locale (docs) | Repo | — | Nullo | €0 | N/A | Docs | §4.1–4.3 FOUNDER-AUTH; ancora non firmato/eseguito |
| EXT-001-STOP | 2026-11-30 | Tentativo exec Cursor: stop preflight | Cloud Agent | — | Nullo | €0 | N/A | Docs | Auth sì; A1/A2/URI/media/df-stats FAIL; nessun dump |
| MEDIA-AUDIT | 2026-11-30 | Code audit dove vivono foto/docs | Repo | — | Nullo | €0 | N/A | Docs | objstore local|/app/.media vs emergent; DB=meta; no R2 |
| MEDIA-COV | 2026-11-30 | Verdetto copertura EXT-001 media | Repo+misure Founder | — | Nullo | €0 | N/A | Docs | A sì; B opz. vuoto; C no; R2 10GB OK vs ~11MB |
| EXT-001-A2 | 2026-12-01 | Runbook A2 Windows BitLocker + tunnel CLI | Founder PC | DB omnia | L4 gap Mode B | €0 (+egress mini) | **PREP ONLY** | Docs | Superato su Win10 Home → VeraCrypt |
| EXT-001-A2V | 2026-12-01 | Runbook A2 VeraCrypt Toshiba NTFS | Founder PC | DB omnia | L4 gap + leak OS | €0 | **PREP ONLY** | Docs | Pronta verifica manuale; no dump; no format D: |
| EXT-001-A2V1 | 2026-12-01 | Completamento runbook v1.1 (anti-link, prompt pwd, age offline) | Repo | — | Nullo | €0 | N/A | Docs | Superato da v1.2 |
| EXT-001-A2V2 | 2026-12-01 | Revisione finale runbook v1.2 (comandi, Railway, solo VeraCrypt) | Repo | — | Nullo | €0 | N/A | Docs | Superato da v1.3 |
| EXT-001-A2V3 | 2026-12-01 | Fix v1.3 dryRun/host, Mongo match, Auth A≠B | Repo | — | Nullo | €0 | N/A | Docs | Superato da v1.3.1 |
| EXT-001-A2V31 | 2026-12-01 | v1.3.1 footprint mongod ~201MB + MSI | Lab+docs | — | Nullo | €0 | N/A | Docs | Superato da v1.4 |
| EXT-001-A2V4 | 2026-12-01 | Chiusura documentale v1.4 FINAL · Auth A/B/C · test statici | Repo+lab | — | Nullo | €0 | N/A | Docs | **PRONTA PER AUTH A**; Auth A/B/C NON concesse; no ops commerciali |
| EXT-001-A2-AUTH-A | 2026-12-01 | Auth A preflight RO tunnel+mongosh | Commerciale `omnia-api`/`production`/`MongoDB` | Metadati DB | Basso (echo tunnel) | €0 | **AUTORIZZATA** Founder | **PASS** | 8.0.38 standalone · 57 coll. · dataSize 10768436 · tunnel chiuso · no dump · report `EXT001-A2-AUTH-A-RESULT-2026-12-01.md` |
| EXT-001-A2-AUTH-B-REQ | 2026-12-01 | Richiesta Auth B dump Mode B (docs only) | Founder PC + Toshiba VeraCrypt | DB `omnia` | L4 gap Mode B + leak OS | €0 | Superata da firma §9 | Docs | §9 @ `4f5945e` |
| EXT-001-A2-AUTH-B-STOP | 2026-12-01 | Auth B tentativo su Cloud Linux | Cursor Cloud ≠ PC Founder | — | Nullo | €0 | N/A (host errato) | **STOP** | Wrong host · dump non avviato · `EXT001-A2-AUTH-B-EXEC-STOP-WRONG-HOST-2026-12-01.md` |
| EXT-001-A2-AUTH-B | 2026-12-02 | Auth B dump Mode B (firma Founder §9) | Founder PC Win10 + WSL2 + Toshiba VeraCrypt | DB `omnia` | L4 gap Mode B + SPOF singolo `.hc` | €0 | **AUTORIZZATA** (§9 `4f5945e`) + checkpoint Founder | **PASS CON LIMITAZIONI** | Archive 2622672 B · SHA-256 `998749cea33d25e549ed236c78fd58ce39ffb64df9375419afb41484fee50ddc` · gzip PASS · dryRun locale 57 ns PASS · tunnel chiuso · V: smontato (conferma Founder) · Mode B non-PIT · no seconda copia · no Auth C · report `EXT001-A2-AUTH-B-RESULT-2026-12-02.md` |
| EXT-001-A3-DOC | 2026-12-02 | Chiusura documentale Auth B + allineo registry SoT | Repo locale only | — | Nullo | €0 | **AUTORIZZATA** Founder (sola docs) | Docs | Report successo + registry aggiornato · no remount/dump/commit |
| EXT-001-G2-A | 2026-12-02 | Evidence reconciliation incidente 30-nov (locale RO) | Repo locale only | — | Nullo | €0 | **AUTORIZZATA** Founder (G2-A) | **PASS CON LIMITAZIONI** | Deploy non intenzionale **PROVATO** · mutazione dati **NON VERIFICATA** · HOLD · rollback non raccom. · Toshiba intatto · report `EXT001-G2A-EVIDENCE-RECONCILIATION-2026-12-02.md` |
| EXT-001-G2B-RAIL-RO-REQ | 2026-12-02 | Richiesta acquisizione Railway RO (log/digest/history/nomi var) | `omnia-api` / `production` / `omnia-api` | Metadati + log scrubbati | Basso se RO · Alto se comando errato | €0 | Superata da firma §9 | Docs | SoT `FOUNDER-AUTH-REQUEST-EXT001-G2B-RAIL-RO.md` |
| EXT-001-G2B-RAIL-RO | 2026-12-02 | Acquisizione Railway RO (status/history/digest/log) | `omnia-api` / `production` / `omnia-api` | Metadati + log scrubbati | Basso (RO) | €0 | **AUTORIZZATA** (`OMNIA — AUTORIZZAZIONE ESPLICITA G2-B-RAIL-RO`) | **PASS CON LIMITAZIONI** | Deploy `a6ad51cf` runtime + digest `7025abf6` coerente status/build · boot indexes/seed/catalog/scheduler osservati · catalog `update=15` · CRM/wallet/billing NON VERIFICABILI · var values non letti · no Mongo · evidenze `/tmp/g2b-rail/` |
| EXT-001-G2B-RAIL-RO-REC | 2026-12-02 | Riconciliazione forense locale G2-B (no remote) | Repo locale + artefatti `/tmp` | — | Nullo | €0 | **AUTORIZZATA** Founder (local-only) | **PASS CON LIMITAZIONI** | Report `EXT001-G2B-RAIL-RO-RECONCILIATION-2026-12-02.md` · HOLD · G2 forensics APERTA · Railway RO chiuso · impatto dati aperto |
| EXT-001-G2B-MONGO-RO-AGG-REQ | 2026-12-02 | Richiesta aggregati Mongo RO (counts/indexes, no documents) | `omnia-api` / `production` / `MongoDB` / DB `omnia` | Solo conteggi e metadati | Basso se RO · Alto se comando errato | €0 | **NON FIRMATA** (operativa) | No | SoT `FOUNDER-AUTH-REQUEST-EXT001-G2B-MONGO-RO-AGG.md` · operativa distinta dalla prep locale |
| EXT-001-G2B-MONGO-RO-AGG-LOCAL | 2026-12-02 | Prep locale runner v2 + test fixture (no remote) | `/tmp` only | — | Nullo | €0 | **AUTORIZZATA** (`… LOCAL RUNNER`) | **PASS** | Runner `/tmp/g2b_mongo_ro_run_v2.sh` · 16/16 test locali · old runner+agg.js intatti · no railway/mongo dati · report `EXT001-G2B-MONGO-RO-AGG-LOCAL-RUNNER-2026-12-02.md` |
| EXT-001-G2B-MONGO-RO-AGG-V3 | 2026-12-03 | Remediation V3 locale (logging/identity/agg/tests) | `/tmp` V3 only | — | Nullo | €0 | **AUTORIZZATA** (implementazione locale mandato remediation) | **PASS CON LIMITAZIONI** | V2 hash invariati · suite 29/29 · operational locked · no Production · report `EXT001-G2B-MONGO-RO-AGG-REMEDIATION-V3-2026-12-03.md` |
| EXT-002 | — | Snapshot Railway Mongo aggiuntivo | Commerciale | Volume `mongodb-volume` | Basso se non overwrite | Piano Railway | Non richiesta | No | — |
| EXT-003 | — | Restore drill isolato (Auth C) da dump | Isolato / dogfood | Copia dump | Basso | Compute | Post-Auth B · Auth C dedicata | No | Mai su Mongo commerciale |
| EXT-004 | — | Restart / redeploy / rollback `omnia-api` | Commerciale API | Runtime | Alto (scheduler/seed) | — | Vietato pre-G1 | No | — |
| EXT-005 | — | Merge PR #249 / #250 | GitHub | Codice | Medio | — | Vietato in mandato | No | — |
| EXT-006 | — | Stripe Live / email reali | Commerciale | Clienti | Alto | — | Vietato | No | — |
| EXT-007 | — | Staging-deep deploy isolato | Staging `23ad930c…` | Sintetici | Medio | — | Da richiedere | No | — |

### Perimetro già autorizzato (mandato 2026-11-30)

Analisi locale · branch/commit · implementazioni/test locali · docs · push · verifiche read-only esterne · staging sintetico solo se isolato e ulteriormente pin-checked.

### Template nuova richiesta

1. Operazione esatta  
2. Ambiente + project/service ID  
3. Dati coinvolti  
4. Rischio  
5. Costo  
6. Verifica  
7. Rollback / interruzione  
