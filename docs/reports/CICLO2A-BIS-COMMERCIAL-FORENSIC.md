# CICLO 2A-BIS — Accertamento forense commerciale (read-only)

**Data (Europe/Rome):** 2026-11-30 ~11:10 CET  
**Autore:** Cursor (Cloud Agent)  
**Priorità:** P0 continuo  
**Mandato Founder:** sola lettura — nessun deploy, rollback, merge, mutazione  
**Classificazione incidente (mantenuta):** **C** — deploy commerciale con codice diverso; impatto dati/utenti **indeterminato** (non danno accertato, non incidente chiuso)  
**Branch:** `cursor/ciclo2-deep-tenant-isolation-b894`  
**PR #249 / #250:** non mergiate

---

## 1. Verdetto forense (in una frase)

L’ambiente commerciale **è stato aggiornato** e **non è una baseline certificata**; l’OpenAPI uguale allo staging **non** prova identità di immagine/codice interno; log Railway e variabili **non riesaminabili in questo passaggio** (API Railway bloccata); restano aperti i rischi di effetti persistenti da boot (`ensure_indexes` / `seed_admin`).

---

## 2. Cosa sappiamo davvero (aggiornato)

| Aspetto | Valutazione 2A-bis | Certezza |
|---------|-------------------|----------|
| Deploy sul commerciale | **Accertato** (`a6ad51cf…` SUCCESS) | Alta |
| Codice commerciale modificato | **Accertato** (digest nuovo ≠ Nov-17; OpenAPI ≠ profilo “vecchio” w4b) | Alta |
| OpenAPI commerciale == staging | **Accertato** (sha256 identico) | Alta |
| Immagine container commerciale == staging | **Negato** (digest diversi) | Alta |
| Health / DB ping / search pubblica | **Ok sul campione** (ripetuto) | Alta |
| SHA Git in esecuzione | **Ignoto** | Alta (sull’assenza) |
| Intent SHA upload | `49e38c3` (log agent) | Media |
| Migrazioni / schema Mongo | **Non escluse** (boot chiama `ensure_indexes`) | Media sul rischio, bassa sull’effetto |
| Mutazioni utente admin a boot | **Possibili in codice** (`seed_admin` update) | Media sul rischio, **non osservate** |
| Danni utenti/dati | **Non dimostrati** | — |
| Log commerciali post-10:33 CET | **Non verificabili qui** (Railway API 403/1010) | Alta (sul blocco) |
| Conferma UI Railway | **Richiesta al Founder** | — |

---

## 3. Limiti di questo ciclo (onesti)

| Canale | Esito |
|--------|-------|
| Railway GraphQL | **403 error code 1010** (blocco egress/API in questa sessione) |
| Railway CLI (`whoami` / `logs` / `deployment list`) | **Unauthorized** |
| HTTP pubblico commerciale | **Disponibile** (usato) |
| Cache GraphQL Ciclo 2A | **Usata** (snapshot ~10:33–10:35 CET) |
| UI Railway | **Non accessibile dall’agent** — conferma Founder obbligatoria |

Quindi: questo è un accertamento **parziale ma sostanziale**, non una chiusura forense completa.

---

## 4. Deploy attivo, digest, recuperabilità

### 4.1 Attivo (da snapshot GraphQL 2A + health HTTP 2A-bis)

| Campo | Valore |
|-------|--------|
| Deploy id | `a6ad51cf-d302-4298-864e-97a56612980d` |
| Status | **SUCCESS** |
| createdAt | 2026-11-30T09:34:45.943Z (= **10:34:45 CET**) |
| reason | `redeploy` |
| cliCaller | `cursor` |
| imageDigest | `sha256:7025abf690ebce75b0adb28e7a5886df3fc4f352f978cf73f54b8fe209de9709` |
| canRedeploy | **true** (snapshot) |
| staticUrl | `api.omniarealestateecosystem.it` |
| instance_id (HTTP health) | `4e29584b4e64:2` (stabile tra 2A e 2A-bis) |
| preDeployCommand | **null** (nessun hook pre-deploy nello serviceManifest) |
| startCommand | `uvicorn server:app …` |
| healthcheckPath | `/api/health` |

### 4.2 Incidente upload

| Campo | Valore |
|-------|--------|
| Deploy id | `01aebb09-0b29-4776-ab87-50d3f8eecf62` |
| Status | **REMOVED** |
| reason | `deploy` |
| imageDigest | **assente** |
| Intent HEAD | `49e38c3` |

### 4.3 Candidato baseline precedente

| Campo | Valore |
|-------|--------|
| Deploy id | `e3b17942-0cb5-4f18-9263-1b7b4c71a69d` |
| createdAt | 2026-11-17T09:44:40.306Z |
| Status in lista | **REMOVED** |
| imageDigest | `sha256:41fc7f882811c1843c4dd5cc683dfab7958f9519d5ff8f5280946a1d1d47b92a` |
| canRedeploy | **true** (snapshot GraphQL 2A) |

**Interpretazione:** un rollback pianificato verso `e3b17942` / digest `41fc7f88…` **potrebbe** essere tecnicamente possibile via UI, ma **non è verificato oggi** (API bloccata; immagine potrebbe essere GC). **Non eseguire rollback** finché Founder non conferma in UI che il deploy/immagine è ancora recuperabile.

### 4.4 Staging (riferimento, non baseline commerciale)

| Campo | Valore |
|-------|--------|
| Deploy | `d22253a3…` SUCCESS |
| Digest | `sha256:0aa38b674e10ac29edfbe8e0e860c59142380e3b25eb079e7039359a5e4a0106` |
| vs commerciale | **digest diverso** nonostante OpenAPI identico |

---

## 5. Prova chiave: OpenAPI ≠ identità del codice eseguito

| Confronto | Esito |
|-----------|-------|
| OpenAPI sha256 commercial vs staging | **uguale** `b63de699…` |
| imageDigest commercial vs staging | **diverso** (`7025abf6…` vs `0aa38b67…`) |
| OpenAPI commercial vs w4b (proxy “più vecchio”) | **diverso** (RBAC assente su w4b; `wipe_crm` default `true`) |

**Conclusione Founder confermata dal dato:** l’uguaglianza OpenAPI è indizio di superficie API simile, **non** certificazione di identità di build, dipendenze, logiche interne o stato DB.

---

## 6. Audit log commerciali post-10:33 CET

| Fonte | Esito |
|-------|-------|
| `railway logs` deploy/build/http | **NON VERIFICABILE** (CLI Unauthorized + GraphQL 403) |
| Log applicativi via HTTP | Non esposti pubblicamente |
| Sample HTTP anomalia | Auth wall 401 atteso; wipe GET→405; search 200; nessun 5xx sul campione |

**Richiesta Founder (UI / log Railway):** filtrare dal **10:33 CET** su service `omnia-api` commerciale: `@level:error`, crash loop, healthcheck fail, messaggi `ensure_indexes`, `Admin password updated`, `security_events`, `wipe`.

---

## 7. Variabili e database (senza segreti)

| Voce | Stato |
|------|-------|
| Re-lettura variabili 2A-bis | **Bloccata** (API) |
| Topologia servizi (cache 2A) | API `omnia-api` + `MongoDB` + `MongoDB-mkOx` nello stesso progetto commerciale |
| Collegamento DB | Health `db=ok` → processo parla con un Mongo; **quale** DB e se condiviso con staging: **non riverificato** qui |
| Valori secret | **Non letti / non stampati** |

**Richiesta Founder (UI Variables, soli nomi):** confermare che `MONGO*` / `DB_NAME` commerciale non puntino allo staging; confrontare elenco nomi pre/post incidente se disponibile uno screenshot/backup.

---

## 8. Migrazioni / effetti persistenti possibili (analisi codice)

All’avvio (`backend/server.py` lifespan) il processo commerciale ha eseguito almeno:

1. **`ensure_indexes()`** — crea indici idempotenti su molte collection (inclusi `memberships`, wallet, ecc.).  
   - Rischio: **modifica schema indici** sul Mongo commerciale.  
   - Non è una migrazione dati massiva, ma **è persistente**.
2. **`seed_admin()`** — se `ADMIN_EMAIL`/`ADMIN_PASSWORD` sono settati, può **creare** o **`$set`** utente super_admin (ruolo, active, eventualmente password hash, `agency_ids`).  
   - Rischio: **mutazione documento utente admin** al boot.  
   - Demo agency seed: off by default su Railway.
3. Altri job startup (publishing catalog seed, scheduler, reaper staging jobs) — effetti collaterali possibili ma tipicamente non CRM wipe.
4. **`security_events`**: scrittura solo su eventi RBAC (non a boot); collection può nascere al primo insert.
5. **Nessun `preDeployCommand`** nel manifest → niente script migrate esplicito al deploy.

**Non dimostrato** se indici/admin siano stati effettivamente alterati: richiederebbe lettura Mongo read-only (non fatta; non autorizzata come mutazione, e senza canale sicuro in questo blocco API).

File di prodotto toccati tra baseline storica `5fba9f5` e intent `49e38c3` (persistenza rilevante): Ops wipe policy, B2C public hardening, membership/RBAC/`security_audit` — **nessuna** modifica a `connection.py` `ensure_indexes` in quel range (#249 non tocca gli indici globali).

---

## 9. Sample HTTP commerciale (ripetuto ~11:06 CET)

| Path | Status | Nota |
|------|--------|------|
| `/api/health` | 200 | `db=ok`, instance `4e29584b4e64:2` |
| `/api/auth/me` | 401 | atteso |
| `/api/app/clients` | 401 | atteso |
| `/api/app/properties` | 401 | atteso |
| `/api/billing/wallet` | 401 | atteso |
| `/api/app/ops/wipe-agency-crm` | 405 | metodo GET non permesso (endpoint esiste) |
| `/api/cloud/search?limit=1` | 200 | operativo |
| OpenAPI | 200 | marker RBAC + wipe default false |

Nessun 5xx sul campione. **Non** equivale ad assenza di errori nei log.

---

## 10. Compatibilità con baseline commerciale precedente

| Domanda | Risposta |
|---------|----------|
| Il codice attuale è la baseline commerciale precedente? | **No** |
| È “uguale” allo staging tip Ciclo2? | **Solo in OpenAPI**; **immagine diversa** |
| È compatibile in modo sicuro con dati prodotti pre-incidente? | **Non certificabile** senza log + lettura indici/admin + eventuale confronto funzionale autenticato (non fatto) |
| Accettare come nuova baseline? | **No** (come da decisione Founder) |

---

## 11. Classificazione e stato incidente

- Classificazione **C** **confermata**.  
- Severità operativa: **P0 aperto**.  
- Impatto applicativo: **dimostrato**.  
- Impatto dati/utenti: **indeterminato**.  
- Incidente: **non chiuso**.

---

## 12. Azioni consigliate (non eseguite)

1. **Founder — UI Railway progetto `omnia-api`:**  
   - confermare deploy attivo `a6ad51cf…` e digest `7025abf6…`;  
   - verificare se `e3b17942…` / digest `41fc7f88…` è ancora **Redeploy**-abile;  
   - scaricare/filtrare log dal 10:33 CET.
2. **Founder — Variables (solo nomi):** screenshot elenco variabili Mongo/DB/URL.  
3. **Opzionale read-only Mongo** (solo se Founder autorizza canale sicuro): list indexes su `users`/`memberships`/`security_events`; count `security_events` post-incidente; **nessuna scrittura**.  
4. **Solo dopo** punti 1–3: scegliere consapevolmente tra  
   - **mantenimento controllato** del codice attuale, oppure  
   - **rollback pianificato** a digest precedente se recuperabile.  
5. Fino ad allora: **nessun** deploy staging/commerciale, **nessun** merge #249/#250.

---

## 13. Controlli preventivi (proposta, non implementati)

Invariati rispetto a Ciclo 2A: safe-deploy allowlist staging project id; refuse dominio `api.omniarealestateecosystem.it`; vault agent senza `RAILWAY_PROJECT_ID` commerciale; omonimia servizio da eliminare.

---

## 14. Evidenze

| Artifact | Contenuto |
|----------|-----------|
| `/opt/cursor/artifacts/ciclo2a-bis-summary.json` | sintesi macchina |
| `/opt/cursor/artifacts/ciclo2a-bis-deploy-forensics.json` | meta deploy scrubbed |
| `/opt/cursor/artifacts/ciclo2a-bis-http-fingerprint.json` | health/probes |
| `/opt/cursor/artifacts/ciclo2a-bis-openapi-compare.json` | commercial/staging/w4b |
| Cache 2A `ciclo2a-railway-readonly.json` | inventario GraphQL pre-blocco |

---

## 15. Stop

Nessun deploy, rollback, restart, merge o modifica variabili/DB in questo ciclo.

**STOP.** Attendo conferma UI Founder e decisione consapevole mantenimento vs rollback pianificato.
