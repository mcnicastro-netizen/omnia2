# CICLO 2A — Incident response Railway e safe-check commerciale

**Data (Europe/Rome):** 2026-11-30 ~11:00 CET  
**Autore:** Cursor (Cloud Agent)  
**Priorità:** P0  
**Mandato:** sola lettura — nessun deploy, rollback, restart, merge, mutazione variabili/DB  
**Branch lavoro:** `cursor/ciclo2-deep-tenant-isolation-b894` @ `89c7d33`  
**PR #249 / #250:** non mergiate; nessuna azione merge in questo ciclo

---

## 1. Sintesi esecutiva

Il `railway up` del Ciclo 2 **ha colpito il progetto commerciale** `omnia-api` (dominio `api.omniarealestateecosystem.it`), non lo staging.

Esito ricostruito:

1. Upload/deploy incidente `01aebb09…` (reason=`deploy`) → stato attuale **REMOVED** (senza `imageDigest`).
2. Deploy attivo commerciale `a6ad51cf…` (reason=`redeploy`, `cliCaller=cursor`) → **SUCCESS**, imageDigest **nuovo** rispetto a tutti i deploy precedenti in cronologia.
3. OpenAPI commerciale **byte-identico** allo staging post-Ciclo2 (`sha256` uguale). Marker post-hardening presenti (`wipe_crm` default `false`, endpoint role/suspend).
4. Health commerciale **ok**, DB ping **ok**, search cloud pubblica risponde 200.
5. Git SHA runtime **non esposto** da Railway meta (`commitHash` assente). Intent locale al momento dell’upload: `HEAD for deploy: 49e38c3` (#249 tip).

**Classificazione: C** — deploy commerciale effettuato con codice differente dalla versione precedente; impatto su dati/utenti **non dimostrato** in sola lettura. Cambio di superficie API **dimostrato**.

**Nessun rollback e nessun redeploy staging eseguiti in questo ciclo.**

---

## 2. Timeline (UTC → Europe/Rome)

| UTC | Europe/Rome | Evento | Evidenza |
|-----|-------------|--------|----------|
| 09:33:40 | 10:33:40 | `railway link` → progetto **`omnia-api`**, env `production`, service `omnia-api` | `ciclo2-railway-link.log` |
| 09:33:41 | 10:33:41 | `railway up --detach --ci` crea deploy **`01aebb09-0b29-4776-ab87-50d3f8eecf62`** su service `b68b446c…` | `ciclo2-railway-up.log` · GraphQL |
| ~09:33 | ~10:33 | Intent dichiarato in shell: deploy Ciclo2 worktree; `HEAD for deploy: **49e38c3**` | transcript agent |
| ~09:34 | ~10:34 | Tentativo cancel/down su `01aebb09` + tentativo `railway deployment redeploy` “previous good `e3b17942`” | transcript · `ciclo2-commercial-rollback-attempt.log` (output quasi vuoto) |
| 09:34:45 | 10:34:45 | Deploy **`a6ad51cf-d302-4298-864e-97a56612980d`** → **SUCCESS** (reason=`redeploy`, digest nuovo) | GraphQL deployments |
| 09:34:13 | 10:34:13 | Relink a **`omnia-api-staging`** | `ciclo2-staging-relink.log` |
| 09:37:21 | 10:37:21 | Staging deploy **`d22253a3…` SUCCESS** (service staging `cebad879…`) | `ciclo2-staging-up.log` · GraphQL |
| 09:56–09:58 | 10:56–10:58 | Safe-check HTTP OpenAPI/health (questo ciclo) | `ciclo2a-openapi-fingerprint.json` |

---

## 3. Ricostruzione incidente

| Campo | Valore |
|-------|--------|
| Comando | `RAILWAY_DOCKERFILE_PATH=Dockerfile.railway railway up --detach --ci` (intent: staging) |
| CWD | `/agent/repos/omnia2` |
| Contesto CLI reale | link su progetto **`omnia-api`** (commerciale), non staging |
| Causa radice | vault/`RAILWAY_PROJECT_ID` e/o `railway link` interattivo hanno agganciato il progetto commerciale; nome servizio `omnia-api` è **omonimo** in staging e commerciale |
| Ambiente Railway | etichetta tecnica `production` su **entrambi** i progetti (staging e commerciale) — **non** discrimina |
| Service ID commerciale | `b68b446c-46de-429e-b762-c98b1f88a7c3` |
| Deploy incidente | `01aebb09-0b29-4776-ab87-50d3f8eecf62` · status **REMOVED** · reason `deploy` · **no imageDigest** |
| Deploy attivo | `a6ad51cf-d302-4298-864e-97a56612980d` · **SUCCESS** · reason `redeploy` · digest `sha256:7025abf690ebce75…` |
| Sessione CLI | `cliAgentSessionId=43e8df27-5a87-4af1-98d5-ca7e4b8c2f30` (stessa su entrambi) |
| Risultato comando up | Upload accettato; URL deploy commerciale restituito |

---

## 4. Stato attuale servizio commerciale

| Voce | Stato | Certezza |
|------|-------|----------|
| Progetto | `omnia-api` (id presente via GraphQL; non stampato se redacted dal host) | Alta |
| Env Railway | `production` (`4d1606dc…`) | Alta |
| Service API | `omnia-api` (`b68b446c…`) | Alta |
| Dominio | `api.omniarealestateecosystem.it` | Alta |
| Deploy attivo | `a6ad51cf…` SUCCESS | Alta |
| Instance health | `4e29584b4e64:2` · status ok · db ok | Alta |
| Servizi collaterali | `MongoDB`, `MongoDB-mkOx` presenti nel progetto | Alta |
| Variabili | Nomi/valori **non riesaminati** in questo passaggio (GraphQL rate-limit 403 dopo inventario iniziale) | Media / parziale |
| Git SHA runtime | **NON RICOSTRUIBILE** da meta Railway (`commitHash` null; file-upload) | Alta (sul fatto dell’assenza) |
| Intent SHA upload | `49e38c3` (tip #249 al momento del comando) | Media (log agent, non pin Railway) |

### Cronologia rilevante (commericale, ultimi deploy)

| createdAt UTC | id | status | reason | digest |
|---------------|-----|--------|--------|--------|
| 2026-11-30 09:34:45 | `a6ad51cf…` | SUCCESS | redeploy | `7025abf6…` (**nuovo**) |
| 2026-11-30 09:33:41 | `01aebb09…` | REMOVED | deploy | (nessuno) |
| 2026-11-17 09:44:40 | `e3b17942…` | REMOVED | deploy | `41fc7f88…` (precedente “good” citato) |

Il digest attivo **non coincide** con `e3b17942` né con altri digest storici nella finestra analizzata → **non** è un ripristino dell’immagine del 17-Nov.

---

## 5. Confronto staging / commerciale / w4b

| Host | Ruolo reale | Deploy tip osservato | OpenAPI sha256 | Marker RBAC / wipe |
|------|-------------|----------------------|----------------|--------------------|
| `api.omniarealestateecosystem.it` | **Commerciale** | `a6ad51cf…` | `b63de699…` | role/suspend sì · `wipe_crm` default **false** |
| `omnia-api-production-85845f42.up.railway.app` | **Staging** (`omnia-api-staging`) | `d22253a3…` | `b63de699…` (**identico**) | uguali |
| `omnia-api-w4b-production.up.railway.app` | Staging twin B | (non rianalizzato deploy id) | `6fb84720…` | **no** role/suspend · `wipe_crm` default **true** |

Nota: l’etichetta Railway env=`production` sullo staging **non** significa commerciale. Il discrimine è **project id/name** + dominio custom.

Link locale attuale della workspace: progetto `omnia-api-staging` (service link residuo punta a id Mongo staging — non mutato in questo ciclo).

---

## 6. Impatto

| Domanda | Esito | Note |
|---------|-------|------|
| Servizio aggiornato? | **Sì** | Nuovo deploy SUCCESS + digest nuovo |
| Codice attivo cambiato? | **Sì** | OpenAPI ≠ profilo pre-incidente atteso (w4b ancora “vecchio”); commerciale == staging post-hardening |
| Database invariato? | **Non verificabile a fondo** | Health `db=ok`; nessuna migrazione osservata da fuori; **nessuna query mutativa** |
| Migrazioni eseguite? | **Non dimostrate / non escluse** | Solo evidenza indiretta (app up) |
| Errori applicativi? | **Non osservati** su health + `/api/cloud/search` | Campione pubblico minimo |
| API principali operative? | **Sì** (campione read-only) | health 200 · search 200 |
| Impatto dati/utenti? | **Non dimostrato** | Nessuna prova di perdita/corruzione in sola lettura |
| Superficie API | **Cambiata** | Endpoint RBAC 1B e schema wipe post-#248 **esposti** in produzione |

---

## 7. Classificazione A–E

### **C — Deploy effettuato con codice differente, impatto (dati/utenti) non dimostrato**

**Livello di certezza:** alta sul fatto del deploy/codice diverso; media sul meccanismo esatto `01aebb09` REMOVED → `a6ad51cf` redeploy; bassa sull’impatto dati.

Non **A** (deploy commerciale c’è stato).  
Non **B** (digest e OpenAPI ≠ versione precedente; non identici a `e3b17942`).  
Non **D** finché non c’è regressione/danno dati dimostrato (health ok; nessun incidente utente documentato qui).  
Non solo **E**: le evidenze bastano per C.

---

## 8. Azioni consigliate (NON eseguite)

1. **Founder:** aprire dashboard Railway progetto `omnia-api` e confermare UI deploy `a6ad51cf` + eventuali alert.
2. **Decidere esplicitamente** se accettare il codice commerciale attuale (post-#248/#249 tip `49e38c3` intent) oppure pianificare **rollback controllato** all’immagine `e3b17942` / digest `41fc7f88…` — solo dopo conferma che quella immagine è ancora recuperabile e corretta.
3. **Non** fare rollback automatico da agent.
4. Solo dopo chiusura P0: redeploy **esclusivo** `omnia-api-staging` tip P1 `#250`, poi smoke A/B autenticato.
5. Audit log applicativi commerciali post-10:33 CET (errori 5xx, auth, wipe) — read-only.
6. Verificare che variabili commerciali (Mongo, Stripe, Resend) non siano state toccate — UI Railway / backup config.

---

## 9. Controlli preventivi proposti (solo proposta)

| Controllo | Dettaglio |
|-----------|-----------|
| Safe-deploy script | Richiede `--project` esplicito + allowlist (`omnia-api-staging` only) + refuse se dominio custom contiene `omniarealestateecosystem.it` |
| Preflight | `railway status --json` deve matchare project id staging hardcodato `23ad930c…` prima di `up` |
| Vault | `RAILWAY_PROJECT_ID` My Secrets **non** deve puntare al commerciale nei cloud agent GTM; secret separato `RAILWAY_STAGING_PROJECT_ID` |
| Omonimia | Rinominare servizio staging (es. `omnia-api-staging-svc`) **oppure** vietare link interattivo |
| Kill-switch | Variabile `OMNIA_ALLOW_COMMERCIAL_DEPLOY=false` letta dallo script; commerciale solo con flag Founder |
| CI | Deploy Railway commerciale solo da workflow `workflow_dispatch` protetto, mai da agent ad-hoc |

**Nessuno di questi controlli è stato modificato in questo ciclo.**

---

## 10. Evidenze (artifact)

| File | Contenuto |
|------|-----------|
| `/opt/cursor/artifacts/ciclo2-railway-link.log` | link commerciale |
| `/opt/cursor/artifacts/ciclo2-railway-up.log` | deploy `01aebb09` |
| `/opt/cursor/artifacts/ciclo2-commercial-rollback-attempt.log` | tentativo redeploy (output minimo) |
| `/opt/cursor/artifacts/ciclo2-staging-up.log` | staging `d22253a3` |
| `/opt/cursor/artifacts/ciclo2a-railway-readonly.json` | inventario GraphQL (può contenere id interni) |
| `/opt/cursor/artifacts/ciclo2a-deploy-focus.json` | meta scrubbed 01aebb09 / a6ad51cf |
| `/opt/cursor/artifacts/ciclo2a-commercial-deploy-timeline.json` | timeline digest |
| `/opt/cursor/artifacts/ciclo2a-openapi-fingerprint.json` | health + marker OpenAPI |

---

## 11. Divieto rispettato / stop

In questo ciclo **non** sono stati eseguiti: deploy, rollback, restart, modifica variabili, merge, email, transazioni, cleanup DB.

**STOP.** Attendo valutazione Founder prima di qualsiasi redeploy staging o intervento commerciale.

---

## 12. Verdetto

| Voce | Stato |
|------|--------|
| P0 safe-check | **Eseguito (read-only)** |
| Classificazione | **C** |
| Commerciale integro pre-incidente? | **No** — codice attivo diverso |
| Rischio concreto dati | **Non dimostrato**; superficie API cambiata; **segnalato al Founder** |
| GTM | **NON GTM READY** |
| Prossimo passo | Solo dopo decisione Founder su C (accettare / rollback pianificato) → poi staging tip P1 |
