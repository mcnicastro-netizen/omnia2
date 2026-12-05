# Mandato unico — progresso operativo 2026-11-30

**Europe/Rome** · Branch `cursor/ciclo2-deep-tenant-isolation-b894`  
**Perimetro:** locale + read-only · STOP su ops commerciali non autorizzate  

---

## Deliverable richiesti (stato)

| # | Output | Stato |
|---|--------|-------|
| 1 | Forense aggiornato | Aggiornato (sezione mandato + freeze scheduler) |
| 2 | `BACKUP_AND_DISASTER_RECOVERY.md` | Creato |
| 3 | `SAFE_DEPLOY_RAILWAY.md` | Creato |
| 4 | `OMNIA-SECURITY-READINESS-MASTER.md` | Creato |
| 5 | Report RBAC/tenant | Vedi CICLO1B + CICLO2 + test run sotto |
| 6 | Report resilienza | `RESILIENCE-PREP-LOCAL.md` (prep; no load su prod) |
| 7 | Registro auth esterne | `EXTERNAL-OPERATIONS-AUTH-REGISTRY.md` |

---

## Matrice attività

| Attività | Ambiente | Test | Evidenza | Verdetto | Rischio residuo |
|----------|----------|------|----------|----------|-----------------|
| Procedura copia fresca Mongo `omnia` | Prep locale | N/A (no exec) | `FOUNDER-AUTH-REQUEST-…` | **READY FOR FOUNDER AUTH** | Dump non ancora eseguito |
| Estensione `BACKUP_COLLECTIONS` DR | Locale | `test_backup_scope` | codice + pytest | **PASS locale** | Prod BACKUP_ROOT NON VERIFICATO |
| Safe-deploy staging allowlist | Locale script | `--check-only` richiede token | `railway-safe-deploy-staging.sh` | **IMPLEMENTATO** | Non ancora usato su staging live |
| Hardening `railway-deploy.sh` | Locale | gate exit 42 | script | **PASS logica** | Vault commerciale ancora da ripulire (Founder) |
| RBAC #249 locale | Locale | `test_rbac_membership_role_matrix` | pytest 40/40 suite mirata | **PASS locale** | No merge; prod non testata |
| Tenant #250 locale | Locale | `test_ciclo2_deep_tenant_isolation` | stesso run | **PASS locale** | No merge; prod non testata |
| MembersPage FE contract | Locale | scan testid | `test_members_page_contract.py` | **PASS locale** | E2E browser non in questo ciclo |
| Guard `railway-deploy` | Locale | exit 42 senza flag | shell | **PASS** | Durante un test intermedio è avvenuto un `railway link` staging (SIGPIPE prima di `up`); nessun deploy commerciale |
| Carico/resilienza | Sintetico | script refuse-prod | prep doc | **NON ESEGUITO su remoto** | Capacità traffico non dichiarata |
| mongodump commerciale | Commerciale | — | — | **BLOCCATO** | G1 |
| Merge #249/#250 | GitHub | — | — | **NON AUTORIZZATO** | — |
| Deploy/rollback commerciale | Prod | — | — | **NON AUTORIZZATO** | P0 aperto |

---

## Richiesta Founder (unica, specifica)

Vedi testo completo in `docs/ops/FOUNDER-AUTH-REQUEST-COMMERCIAL-MONGO-COPY.md` (EXT-001).  
**Nessuna operazione commerciale eseguita in attesa.**
