# CICLO 2 — Deep Tenant Isolation e verifica RBAC integrata

**Data (Europe/Rome):** 2026-11-30 ~10:35 CET  
**Autore:** Cursor (Cloud Agent)  
**Autorizzazione:** `OMNIA — AUTORIZZAZIONE ESPLICITA ALL'IMPLEMENTAZIONE`  
**Branch:** `cursor/ciclo2-deep-tenant-isolation-b894`  
**PR #249:** **NON mergiata** (rispettato)

---

## 1. Obiettivo

Verificare e rafforzare l’isolamento multi-tenant su backend/CRM, integrando i controlli RBAC del ciclo 1B, senza introdurre multi-membership (B01) e senza merge di #249.

---

## 2. Baseline e SHA (ricostruiti, non assunti)

| Voce | Valore |
|------|--------|
| Worktree | `/agent/repos/omnia2` |
| `origin/main` | `c342fb057ddb31b3b490c5c99d59edd6e7ca8403` |
| Differenza vs `5fba9f5…` | `5fba9f5` era `main` **pre-merge #248**; `c342fb0` è il **merge commit** di #248 (B2C D01–D04 + Ops wipe). Ancestry: `5fba9f5` → … → `c549552` → `c342fb0`. |
| PR #248 | **MERGED** · merge `c342fb0` · head tip Ops `c549552` |
| PR #249 | **OPEN** · head `49e38c38718d98e94bd09f9866ea4fc6c9aac217` · base `main` · CI SUCCESS · MERGEABLE — **non alterata / non mergiata** |
| Ancestry #249 vs `main` | `main` **is ancestor** of #249 (`c342fb0` = merge-base) |
| Branch Ciclo 2 | creato da tip #249 `49e38c3` (include RBAC 1B senza push su branch #249) |

### Staging vs `main` vs vault URL

| Ambiente | Host / progetto | Codice osservato |
|----------|-----------------|------------------|
| Staging Railway | `omnia-api-staging` · host `omnia-api-production-85845f42.up.railway.app` · DB `omnia_staging_e2e` | Post-#248: `wipe_crm` default **false**, `WipeAgencyCrmBody` presente; **senza** endpoint RBAC 1B (role/suspend) prima del redeploy Ciclo 2 |
| Vault `OMNIA_API_PUBLIC_URL` | `api.omniarealestateecosystem.it` | Codice **pre-#248** (`wipe_crm` default **true**, no WipeBody) — trattato come **host commerciale**; **nessuna mutazione autorizzata** |
| Incident operativo | `railway link` via `RAILWAY_PROJECT_ID` vault ha agganciato `omnia-api` (commerciale) e avviato un `railway up` BUILDING (`01aebb09…`) | **Interrotto il lavoro su quel progetto**; OpenAPI commerciale monitorato 60s: ancora `wipe_crm=true` (deploy non andato live nel monitoraggio). Redeploy/cancel CLI instabile post-reinstall. **Residuo: Founder deve verificare deploy list commerciale e annullare/ripristinare se necessario.** |

---

## 3. Matrice superfici esaminate

| Area | Filtro tenant | AuthZ | Note / esito Ciclo 2 |
|------|---------------|-------|----------------------|
| Immobili / clienti / leads / activities / calendar / modulistica / trash / fascicolo | `TENANT_COLLECTIONS` + handler `agency_id` | require_roles / agency | **OK** (guard W3 + inject overwrite) |
| Dashboard / stats agency | filtro esplicito `agency_id` | CRM unlock | **OK** codice |
| Wallet / crediti CC | `require_roles_exact` (no branch_admin) | DES-08 | **regressione unit PASS** |
| Deal / MLS / collab | handler `$or` owner/partner + get_raw intenzionale | gate MLS | **non alterato** (A4/CMJ) |
| Videos / property_stat_days | **fuori** TENANT_COLLECTIONS (UGC null / property_id) | handler | **lasciato fuori** (inject romperrebbe UGC) |
| listing_inquiries | owner_user_id B2C | — | intenzionale non-agency |
| Inviti / accept | get_raw pubblico | status/expiry | covered 1B |
| Super Admin Ops | bypass tenant | ops | wipe policy su main |
| Job/webhook/Stripe | path senza tenant | Test only | non mutati |
| security_events | append-only server | no API user write | **hardening anti-forgery** |
| Active agency switch | era solo `agency_ids` | **GAP chiuso** | B01 membership bind |

---

## 4. Vulnerabilità dimostrata e correzione

### V1 — Stale `agency_ids` multi-org allargano il tenant (B01 bypass)

**Problema:** `get_current_user` poteva lasciare `agency_ids` legacy multipli; `POST /auth/active-agency` accettava qualsiasi id in lista anche senza membership attiva → rischio switch CRM verso org non autorizzata (stesso CC A1/A2 o altro).

**Causa:** SoT membership B01 non vincolava il contesto request-scoped.

**Correzione:**
1. Con membership attiva: bind request-scoped `agency_ids=[org]`, `active_agency_id=org`, `role=operational_role`.
2. `set_active_agency`: richiede `agency_not_active_membership` se org ≠ membership; audit `active_agency_set`.
3. `security_audit`: strip chiavi forged da `detail`; `source=server`.

**File:** `dependencies.py`, `auth.py`, `security_audit.py`, `tenant_guard.py` (commenti SoT), `MembersPage.jsx`, test.

---

## 5. Test locali

| Suite | Esito |
|-------|-------|
| `test_ciclo2_deep_tenant_isolation` + RBAC matrix + tenant_guard + Ops wipe + slice1 overlay | **62 passed**, 0 fail |

Log: `/opt/cursor/artifacts/ciclo2-unit3.log`

Casi: bind A1-only · reject switch A2 · inject overwrite A/B · same-CC A1/A2 isolate · RBAC cross-org 404 · branch_admin blocked · security_events anti-forge · wallet-style exact roles.

---

## 6. Frontend RBAC

`MembersPage.jsx`: select ruolo, Sospendi/Riattiva, messaggi 403. Barriera resta backend.

Test FE automatizzato dedicato: **non presente** (nessun harness MembersPage); verifica codice + testid.

---

## 7. Staging

| Voce | Stato |
|------|--------|
| Host usato per lettura | Railway staging `…85845f42…` |
| Host commerciale vault | **solo lettura OpenAPI** — no mutazioni |
| Redeploy staging Ciclo 2 | **eseguito** su `omnia-api-staging` · deploy `d22253a3-90a0-4d21-97c8-9fa3699cf7e6` · instance `1583f4cbae08:2` |
| Smoke RBAC HTTP staging | OpenAPI role/suspend **PASS** · unauth 401 su role/suspend/clients/properties/active-agency **PASS** (6/6) · seed Mongo autenticato A/B **NOT VERIFIED** (CLI variables Mongo non disponibili in sessione) |
| Isolamento A/B HTTP staging | unit inject + bind B01 **PASS**; HTTP autenticato cross-tenant **NOT VERIFIED** in questo ciclo |
| Incident commerciale | OpenAPI su `api.omniarealestateecosystem.it` ha iniziato a mostrare `wipe_crm=false` + role endpoints dopo `railway up` errato — **P0 Founder**: verificare/ripristinare deploy progetto `omnia-api` |

---

## 8. Residui / non verificati

| Priorità | Voce |
|----------|------|
| P0 operativo | Verificare/annullare deploy accidentale su progetto Railway `omnia-api` (commerciale) `01aebb09…` |
| P1 | Redeploy **solo staging** tip Ciclo 2 + smoke HTTP RBAC/sospensione/sessioni |
| P1 | Isolamento deep su chat MLS document download (handler-level già presente; retest staging) |
| P1 | Documenti/storage deep (prossimo perimetro programma) |
| P2 | FE test automatizzati MembersPage |
| — | Multi-membership parallele | **non introdotte** (B01) |

---

## 9. Decisioni Founder

1. Confermare stato deploy commerciale Railway post-incidente CLI.  
2. Merge #249: **ancora non richiesto** (come da mandato).  
3. Allineare vault `OMNIA_API_PUBLIC_URL` / `RAILWAY_PROJECT_ID` allo staging per evitare agganci commerciali.

---

## 10. Verdetto ciclo

**Implementato + testato localmente (62 PASS).** Isolamento rafforzato sul binding B01 membership→tenant.  
**Staging HTTP Ciclo 2:** non certificato (endpoint RBAC assenti sul deploy staging pre-redeploy; commerciale non toccato mutativamente oltre tentativo errato documentato).  
**NON GTM READY.**  
**#249 resta aperta.**

### Prossimo intervento immediatamente eseguibile

1. Founder/ops: safe-check deploy commerciale.  
2. Redeploy tip Ciclo 2 **solo** `omnia-api-staging` + smoke sintetico A1/A2/B1 + RBAC.  
3. Poi audit documenti/chat/storage.
