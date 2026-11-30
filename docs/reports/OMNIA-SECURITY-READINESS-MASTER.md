# OMNIA — Security & Continuity Readiness Master

**Aggiornato:** 2026-11-30 Europe/Rome  
**Branch tip:** `cursor/ciclo2-deep-tenant-isolation-b894`  
**Mandato:** chiusura incidente + ripresa hardening locale · **no** merge · **no** deploy commerciale  

---

## Gate G0–G8

| Gate | Condizione | Stato | Evidenza |
|------|------------|-------|----------|
| G0 | Freeze e conservazione evidenze | **IN CORSO / consolidato in docs** | Report forense + artifact agent; freeze commerciale rispettato da agent |
| G1 | Copia fresca commerciale verificata | **BLOCCATO da autorizzazione** | `docs/ops/FOUNDER-AUTH-REQUEST-COMMERCIAL-MONGO-COPY.md` |
| G2 | Incidente forensicamente delimitato | **APERTO** | SHA↔digest NON VERIFICATO; log UI Founder; CRM integrity BLOCCATO |
| G3 | Backup e DR dimostrati | **NON PASS** | RPO osservato ~16g; bak app esteso in codice ma non dimostrato in prod |
| G4 | RBAC + tenant isolation locali | **IN AVANZAMENTO** | #249 / #250 aperte; test locali; no merge |
| G5 | Regressione e resilienza locale | **PARZIALE** | Unit/regressione sì; carico sintetico da eseguire solo su isolato |
| G6 | Staging-deep isolato | **Da autorizzare** | Safe-deploy script + pin D7 pronti |
| G7 | Promozione controllata | **NON AUTORIZZATA** | — |
| G8 | GTM readiness | **NON READY** | — |

---

## Documenti operativi

| Documento | Ruolo |
|-----------|-------|
| `docs/reports/POST-INCIDENT-FORENSIC-AND-DR-PLAN.md` | Forense + DR piano |
| `docs/ops/BACKUP_AND_DISASTER_RECOVERY.md` | Runbook backup/restore |
| `docs/ops/SAFE_DEPLOY_RAILWAY.md` | Deploy pin-checked |
| `docs/ops/FOUNDER-AUTH-REQUEST-COMMERCIAL-MONGO-COPY.md` | Auth EXT-001 |
| `docs/ops/EXTERNAL-OPERATIONS-AUTH-REGISTRY.md` | Registro EXT-* |
| `docs/reports/CICLO1B-RBAC-MEMBERSHIP-MATRIX.md` | RBAC #249 |
| `docs/reports/CICLO2-DEEP-TENANT-ISOLATION.md` | Tenant #250 |
| `docs/reports/MANDATO-UNICO-PROGRESS-2026-11-30.md` | Progresso ciclo corrente |

---

## Priorità residuali (ordine)

1. Approvazione Founder EXT-001 → copia fresca + verifica.  
2. Completare G2 con log UI + SHA↔digest.  
3. Decisione hold vs rollback (solo post-G1).  
4. Schedule backup Railway ≤24h (auth).  
5. Staging-deep con safe-deploy (auth).  
6. Merge #249/#250 solo su decisione Founder.  
7. GTM solo se G0–G7 PASS con evidenza.  

**Nessun gate avanzato automaticamente da report precedenti.**
