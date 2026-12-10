# OMNIA — Rapporto Prompt 1 · Riallineamento pre-GTM (READ-ONLY)

**Data:** 2026-12-02 Europe/Rome  
**Mandato:** FASE READ-ONLY — VERIFICA FOUNDER — NESSUNA IMPLEMENTAZIONE  
**Esito:** PASS CON LIMITAZIONI

---

## A. Verdetto generale

**PASS CON LIMITAZIONI**

Allineamento sul programma, governance, incidente, EXT-001 e vincoli commerciali: **sufficiente** per revisione Founder.  
Limitazioni: `gh` assente (stato PR live non interrogabile via API); Railway CLI in WSL **non** ri-confermato numericamente in questo ciclo; alcuni documenti EXT-001 ancora stale su Auth B; GTM **NON READY**; impatto dati post-incidente ancora **NON VERIFICATO**.

**Auth B non eseguita. Nessuna operazione remota.**

---

## B. Identità dell'ambiente

| Voce | Valore verificato |
|------|-------------------|
| Host | `DESKTOP-1A1FOI4` · Windows 10.0.19045 · **locale**, non Cloud |
| Workspace | `C:\OMNIA-LOCAL\omnia2` |
| Remote | `https://github.com/mcnicastro-netizen/omnia2` |
| Branch | `cursor/ciclo2-deep-tenant-isolation-b894` |
| HEAD | **`49eeb33`** (`ops(ext001): Auth B STOP — esecuzione vietata su Cloud Linux`) |
| Tracking | `origin/cursor/ciclo2-deep-tenant-isolation-b894` |
| Working tree | **pulito** |
| `origin/main` | `c342fb0` = merge **PR #248** |
| Ahead of main | **41** commit (docs EXT-001/DR + Ciclo 2/RBAC su branch) |

WSL (verifica versioni, senza avvio servizi / senza mount): Ubuntu **22.04.1 LTS** · `mongod` **8.0.38** · Database Tools **100.20.1**. Container `D:\OMNIA-DR\omnia-ext001.hc` = **536 870 912** byte; `/mnt/v` **non** montato (evidenza precedente nello stesso ciclo di lavoro).

---

## C. Architettura OMNIA

OMNIA = **sistema operativo immobiliare** (non solo portale/CRM/MLS).

| Layer | Ruolo |
|-------|--------|
| Backend | FastAPI + MongoDB (`omnia`) |
| Frontend | React · ImmoWeb `/app` · ImmobilCloud `/cloud` · vetrina www |
| Spina dorsale | Persona → Incarico → Listing → Richiesta → Trattativa → Visita |
| Track A/B | Turnkey agenzia vs headless/white-label (API, widget, feed) |
| AI | HAL (CRM/Legal/Knowledge), staging, valuator, mutui |
| Billing | CommercialCustomer (P.IVA) · Membership · wallet · Stripe **Test** |

Dipendenze critiche: tenant/`agency_id` + Membership B01; wallet sul CC non sulla filiale; MLS su deal/collab/visite/chat; matching privato→agenzia fuori paywall; media via `objstore` (`STORAGE_BACKEND=local`).

---

## D. Programma pre-GTM

| Area | Stato | Note |
|------|--------|------|
| Sprint prodotto 1–4 / M1–M3 base | **Completati** (docs `PROGRAMMA_OMNIA`) | SoT prodotto storico; non = readiness GTM 2026-11/12 |
| Hardening W3/W4 tenant + sessioni | **Implementato verificato** locale; staging **A con residui** | `docs/pre-gtm/02-security-multitenant.md` |
| B2C public hardening D01–D04 | **Su `main` via #248** | Codice: strip agency ID, contact `{"ok":true}`, photo ACL |
| RBAC Ciclo 1B (#249) | **Su branch**, **non** merge `main` | Tip storico `49e38c3` |
| Deep tenant Ciclo 2 (#250 / questo branch) | **Implementato + test locali**; **non** merge | Fail-closed MLS/deal/oracle |
| EXT-001 copia off-box | **Auth A PASS**; **Auth B firmata, dump assente** | Priorità G1 |
| DR / restore dimostrati | **NON PASS** | Mode B non-PIT; Auth C no |
| Staging-deep controllato | **Da autorizzare** | EXT-007 |
| Stripe Live / email reali / merge #249#250 | **Vietati** | Registry EXT-005/006 |
| GTM (G8) | **NON READY** | Security master |

`PROGRAMMA_OMNIA.md` (chiusura Sprint set-2026) **non** sostituisce il programma sicurezza post-incidente: priorità attuale = G0–G1/EXT-001 → forensics → isolation merge decision → staging → GTM.

---

## E. Sicurezza e isolamento

**Documentato/implementato sul branch (test locali):** tenant guard fail-closed; B01 membership bind su active-agency; MLS/Deal/Visit/Chat 404 outsider; anti-forgery `security_events`; session revoke B14.

**Rischi residui:** #249/#250 non su `main` ⇒ produzione può divergere dal branch hardening; incidente SHA↔digest aperto; G1 backup fresco assente; Super Admin Ops wipe su `main` (policy post-#248); documenti/storage deep “successivo” in roadmap Ciclo 2.

---

## F. ImmobilCloud e MLS

**Regole (Founder / D01–D04):** no ID interni agenzia in pubblico; foto solo se listing pubblicabile sulla superficie; contatto anonimo opaco; matching privato–agenzia gratuito / no pay-to-unlock.

**Prove codice (questo HEAD, lettura):**
- `public_agency_card` / `strip_internal_property_fields` rimuovono `agency_id` ecc.
- `portal_contact` → `return {"ok": True}` (D03)
- Photo filters per superficie in `public_visibility.py`
- Matching: modulo `private_listing_matching` + job; **nessun** pay-to-unlock trovato come feature

**Limiti prova:** audit dinamico staging con inventario reale **non** ripetuto qui (no Railway). Su `main` hardening #248 c’è; regressione live commerciale **NON VERIFICATA** in questo incarico.

MLS: gate owner/partner, fail-closed Ciclo 2 su branch; **non** in `main` finché non merge.

---

## G. Billing e wallet

Da `DECISIONS` / servizi billing (evidenza codice + decisioni):

| Vincolo | Stato ricostruito |
|---------|-------------------|
| 1 P.IVA → 1 CC → 1 subscription/wallet | Design B01/B04 + `stripe_customer_service` 1:1 |
| Filiali stessa P.IVA ≠ nuovo CC/wallet | Organization sotto stesso CC |
| Main Admin = pagamenti/wallet; Branch Admin = org | D-173 / B02; `main_admin_service` |
| Membership ≠ Representation | B01-DEC-03 |
| Stripe Live | **Non autorizzato** (EXT-006) |
| Matching gratuito | Vincolo prodotto; non trasformato in paywall nel codice ispezionato |

Verifica end-to-end commerciale live: **non eseguita** (vietata).

---

## H. Stato Git e PR

| Voce | Evidenza |
|------|----------|
| PR #248 | **MERGED** · merge commit `c342fb0` = `origin/main` |
| PR #249 | Branch tip `49e38c3` presente in ancestry di questo branch; docs: **non mergiata**; `gh` **assente** → stato GitHub live **NON RI-VERIFICATO via API** |
| PR #250 | Tip storico `9917f0b` in log branch; merge **non** su `main` |
| Questo branch | = tip remoto `49eeb33` · 41 commit sopra `main` |
| Working tree | clean |
| `main` ≠ staging ≠ produzione | **Confermato come regola**; nessuna uguaglianza assunta |

---

## I. Railway e incidente (30 nov 2026)

Fonte: `POST-INCIDENT-FORENSIC-AND-DR-PLAN.md` + Ciclo 2 reports.

| Classe | Contenuto |
|--------|-----------|
| **PROVATO** | `railway link/up` su commerciale `omnia-api`/`production`; deploy SUCCESS; intent tip `49e38c3`; OpenAPI allineata a tip staging ma digest ≠; health campione ok |
| **PROBABILE** | `ensure_indexes`; seed admin; update `publishing_catalog`; effetti job boot |
| **NON VERIFICATO** | Danno CRM/wallet/utenti bit-a-bit; SHA runtime esatto; esecuzione trash/orphan; utilità backup ~16g |
| **Rischio aperto** | P0 forensics; RPO; codice non-baseline in prod; vault project id commerciale; G2 incompleto |

**Non dichiarato:** assenza di impatto su dati/utenti.

Nessun accesso Railway in questo incarico.

---

## J. EXT-001 / Auth B

| Voce | Stato |
|------|--------|
| Mongo | 8.0.38 standalone · `omnia` · 57 coll. (DEC-2 + Auth A) |
| Auth A | **PASS** |
| Auth B legale | **AUTORIZZATA** §9 @ `4f5945e` · Mode B non-PIT accettato |
| Auth B esecuzione | **NON fatta** (STOP Cloud; poi STOP tool Win; path WSL preparato Founder) |
| Runbook | v1.4 FINAL |
| Container | `omnia-ext001.hc` 512 MiB · **senza dump** · smontato |
| Tool WSL | mongod 8.0.38 · Tools 100.20.1 (**verificati**); railway **dichiarato Founder**, non ri-letto qui dopo blocco auto-review |
| Auth C | **non** autorizzata |

Rischi residui EXT-001: singolo supporto; non-PIT; skew cross-collection; pagefile/Prefetch/tunnel echo; hash installer VC aperto; RPO/RTO non dimostrati.

**Questo incarico: Auth B non avviata.**

---

## K. Matrice test-evidenza-verdetto

| Verifica | Evidenza concreta | Fonte | Verdetto |
|----------|-------------------|-------|----------|
| Host locale Win | hostname / OS 19045 | shell | **PASS** |
| Repo/branch/HEAD | `omnia2` / ciclo2 / `49eeb33` clean | git | **PASS** |
| `#248` su main | merge `c342fb0` | git log | **PASS** |
| `#249/#250` non su main | `main` tip = solo #248; branch contiene tip | git | **PASS** (live `gh` N/D) |
| Architettura / tenancy | README, DECISIONS, manuale, Ciclo2 | docs+codice | **PASS** ricostruzione |
| ImmobilCloud D01/D03 codice | `public_agency_card`, `return {"ok": True}` | backend | **PASS codice** |
| Foto ACL codice | `portal_photo_filter` / brand filters | `public_visibility.py` | **PASS codice** |
| No pay-to-unlock matching | assenza feature; matching job presente | grep/codice | **PASS CON LIMITAZIONI** (no test live) |
| Billing 1 P.IVA / MA | DECISIONS + billing services | docs+codice | **PASS design/codice** |
| Stripe Live vietato | registry EXT-006 | docs | **PASS** |
| Incidente delimitato | report forense | docs | **PASS doc** · impatto dati **NON VERIFICATO** |
| G1 backup fresco | nessun archive | docs + stato | **FAIL capacità** (atteso) |
| Auth A/B stato | report + registry | docs | **PASS** (B firmata, non eseguita) |
| WSL Mongo tools | 8.0.38 / 100.20.1 | `wsl` version | **PASS** |
| Container smontato | V_NOT_MOUNTED; size `.hc` | verifica ciclo | **PASS** |
| GTM ready | G8 NON READY | security master | **FAIL GTM** (atteso) |

---

## L. Contraddizioni e lacune

1. Runbook v1.4 §0/§16: «Auth B non concessa» vs registry/request: **AUTORIZZATA** → **stale runbook**.  
2. Auth A result storico: «Auth B non concessa» → superato da `4f5945e`.  
3. `PROGRAMMA_OMNIA.md` (prodotto Sprint) vs priorità post-incidente (G0–G8) → due timeline; non confonderle.  
4. Manuale Cap.00: modello B01 «NON ancora in codice» vs Ciclo 2 che ha chiuso pezzi B01 su **branch** → doc parzialmente obsoleta rispetto al branch, **non** rispetto a `main`.  
5. `gh` assente → PR open state GitHub non fresco.  
6. Railway CLI WSL: dichiarazione Founder sì; conferma versione agente in questo Prompt **incompleta**.  
7. `main` / staging / commerciale possono divergere — **non** assumere allineamento.

---

## M. Priorità pre-GTM (ordinate, **non eseguite**)

1. **EXT-001 Auth B** (WSL + VeraCrypt `V:`/`/mnt/v`) → copia L1–L3 off-box  
2. Chiudere lacune G2 forensics (log/SHA) **senza** mutate prod  
3. Decisione hold vs rollback commerciale (solo post-G1)  
4. Lab/Auth C restore isolato (auth dedicata)  
5. Staging-deep pin-checked (EXT-007) per #249/#250  
6. Merge #249/#250 **solo** decisione Founder  
7. Schedule snapshot Railway (EXT-002a) dopo off-box  
8. GTM solo se G0–G7 PASS con evidenza  

---

## N. Dichiarazione finale

Confermo espressamente:

- **nessun file modificato** al momento della redazione del rapporto in chat (salvo eventuale salvataggio successivo del solo report su richiesta Founder per copia)
- **nessun commit creato**
- **nessun accesso remoto** Railway effettuato
- **nessun tunnel aperto**
- **nessun dump eseguito**
- **nessuna operazione sul MongoDB commerciale**
- **nessuna operazione di mount/dump sul contenitore VeraCrypt** in questo incarico

---

**Chiusura Prompt 1.** In attesa revisione Founder. Non passo ad Auth B.
