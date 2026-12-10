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
| Tip PR #250 | `9917f0b52b19ad30355548f4827151543f2cb6e9` (P1 fail-closed + report) |
| Tip codice P1 | `17efc4bd7dae4c000abd619da12bae433b64771d` |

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
| Deal / MLS / collab | handler `$or` owner/partner + get_raw intenzionale | gate MLS | **P1 chiuso**: getter scoped → 404 outsider |
| Videos / property_stat_days | **fuori** TENANT_COLLECTIONS (UGC null / property_id) | handler | video download fail-closed 404; UGC resta fuori TENANT |
| AI client import drafts | query `id`+`agency_id` | require_roles | **P1 chiuso**: 404 cross-tenant (no 403 oracle) |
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

### V2 — Oracle IDOR MLS / Deal / Visit / Chat (P1 audit)

**Problema:** `get_deal` / `get_visit` / `get_collaboration` / `get_thread` caricavano per ID senza filtro agency → outsider riceveva 403 dopo load (existence oracle). `require_agency_in_collaboration` e `require_thread_access` esponevano lo stesso fingerprint. Create collab su listing privata rispondeva `property_not_shared_on_mls` (400).

**Causa:** gate post-load invece di fail-closed in query.

**Correzione:**
1. Getter opzionali con `agency_id` → filtro `$or` owner/partner (o `agency_ids`) → **404**.
2. Call-site `deals.py` / `collaborations.py` passano `aid`.
3. `require_agency_in_collaboration` / thread outsider → **404**.
4. Create collab: listing non MLS-shareable / owner non in MLS → **404** `property_not_found`.

**File:** `shared/mls_collab/service.py`, `apps/immoweb/deals.py`, `apps/immoweb/collaborations.py`, test W3/D175/Ciclo2.

### V3 — Video download oracle + AI draft 403 oracle (P1)

**Problema:** download video agency → 401/403 se unauth/wrong tenant; draft AI → 403 `not_your_draft` se id indovinato.

**Correzione:** entrambi **404** uniforme; draft `find_one`/`update_one` con `{id, agency_id}`.

**File:** `micro_tour_video.py`, `clients_ai_import.py`.

---

## 5. Test locali

| Suite | Esito |
|-------|-------|
| `test_ciclo2_deep_tenant_isolation` + RBAC matrix + tenant_guard + Ops wipe + slice1 overlay | **62 passed** (baseline Ciclo 2 pre-P1) |
| Post-P1: ciclo2 + W3 outsider + D175 deal/collab + pr240 remediation | **55 passed**, 0 fail |

Log: `/opt/cursor/artifacts/ciclo2-p1-pytest-broad.log`

Casi aggiunti P1: scoped get_* 404 · AI draft cross-tenant 404 · video download unauth/wrong-tenant 404 · FIX-06 create collab → `property_not_found`.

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
| P1 | Redeploy **solo staging** tip Ciclo 2 (post-P1) + smoke HTTP RBAC/sospensione/sessioni + A/B autenticato |
| P1 | Documenti/fascicolo download + chat attachment deep (prossimo perimetro; getter chat già 404) |
| P2 | FE test automatizzati MembersPage |
| — | Multi-membership parallele | **non introdotte** (B01) |

---

## 9. Decisioni Founder

1. Confermare stato deploy commerciale Railway post-incidente CLI.  
2. Merge #249: **ancora non richiesto** (come da mandato).  
3. Allineare vault `OMNIA_API_PUBLIC_URL` / `RAILWAY_PROJECT_ID` allo staging per evitare agganci commerciali.

---

## 10. Verdetto ciclo

**Implementato + testato localmente.** B01 bind (V1) + fail-closed MLS/Deal/Visit/Chat/Video/AI-draft (V2–V3). Suite P1 correlata **55 PASS**.  
**Staging HTTP autenticato A/B:** ancora **NOT VERIFIED** su tip post-P1 (serve redeploy staging dedicato).  
**NON GTM READY.**  
**#249 resta aperta e non alterata.** Lavoro su PR **#250**.

### Prossimo intervento immediatamente eseguibile

1. Founder/ops: safe-check deploy commerciale.  
2. Redeploy tip Ciclo 2+P1 **solo** `omnia-api-staging` + smoke A1/A2/B1 + RBAC suspend/revoke/session.  
3. Deep documenti/fascicolo/storage (senza overlap MLS già chiuso).
