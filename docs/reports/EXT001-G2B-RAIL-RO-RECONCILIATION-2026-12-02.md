# EXT-001 G2-B — Riconciliazione finale Railway RO

**Data:** 2026-12-02 Europe/Rome  
**Fase:** LOCAL-ONLY · NO REMOTE · NO MUTATIONS  
**Auth:** `OMNIA — AUTORIZZAZIONE ESPLICITA G2-B-RAIL-RO` (firma Founder)  
**Baseline repo:** `cursor/ciclo2-deep-tenant-isolation-b894` @ `49eeb33`  
**Target Railway:** project `omnia-api` (`1b31e62e-7ba7-4082-b643-72d221ee7fbe`) · env `production` (`4d1606dc-6676-4b09-b088-7fececcd475b`) · service `omnia-api` (`b68b446c-46de-429e-b762-c98b1f88a7c3`)

---

## 0. Verdetto complessivo

| Ambito | Verdetto |
|--------|----------|
| **G2-B complessivo (questa riconciliazione)** | **PASS CON LIMITAZIONI** |
| Acquisizione Railway RO | **PASS CON LIMITAZIONI** |
| Ricostruzione deploy | **PASS CON LIMITAZIONI** |
| Esecuzione startup | **PASS CON LIMITAZIONI** (path critici osservati) |
| Impatto sui dati commerciali | **NON CHIUDIBILE** — mutazione catalogo **provata**; CRM/wallet/billing **non** dimostrati né esclusi |
| Integrità CRM / wallet / billing | **NON VERIFICABILE** |
| Readiness DR | **NON DIMOSTRATO** (Auth B non-PIT · unica copia Toshiba · no Auth C) |
| Stato operativo | **HOLD commerciale** · rollback **NON raccomandato** ora |

**Non** trasformare questo esito in PASS pieno.

---

## 1. Fonti ammesse (solo locali)

| ID | Artefatto | Ruolo |
|----|-----------|--------|
| S1 | `/tmp/g2b-rail/status.json` | Status RO progetto/env (acquisizione G2-B) |
| S2 | `/tmp/g2b-rail/omnia-api-only.json` | Estratto filtrato **solo** service `omnia-api` |
| S3 | `/tmp/g2b-rail/logs/a6ad-deploy.scrubbed.txt` | Log runtime deploy `a6ad51cf…` |
| S4 | `/tmp/g2b-rail/logs/a6ad-build.scrubbed.txt` | Log build `a6ad51cf…` |
| S5 | `/tmp/g2b-rail/logs/01ae-build.scrubbed.txt` | Log build `01aebb09…` |
| S6 | `/tmp/g2b-rail/logs/01ae-deploy.scrubbed.txt` | Vuoto (0 byte) |
| S7 | Output umano `railway deployment list` (sessione G2-B) | History ID/status/timestamp |
| G2A | `docs/reports/EXT001-G2A-EVIDENCE-RECONCILIATION-2026-12-02.md` | Baseline forense pre-log |
| 2AB | `docs/reports/CICLO2A-BIS-COMMERCIAL-FORENSIC.md` | Snapshot GraphQL 2A/2A-bis · digest staging documentale |
| C2 | `docs/reports/CICLO2-DEEP-TENANT-ISOLATION.md` | Contesto incidente / staging `d22253a3…` |
| PI | `docs/reports/POST-INCIDENT-FORENSIC-AND-DR-PLAN.md` | Timeline agent link/up |

Nessun nuovo comando Railway · nessun Mongo · nessuno staging interrogato in questa fase · Toshiba non toccato · script `_tmp_g2b_extract.sh` / `_tmp_g2b_omnia_api_only.js` **non** modificati.

---

## 2. Timeline unica (UTC + Europe/Rome CET)

Fuso 30 nov 2026: **CET = UTC+1**.

| # | UTC | CET | Evento | ID / dettaglio | Fonte | Verdetto |
|---|-----|-----|--------|----------------|-------|----------|
| 1 | 09:33:40 | 10:33:40 | `railway link` su commerciale | project/env/service `omnia-api` | PI / G2A | **PROVATO** (storico) |
| 2 | 09:33:41 | 10:33:41 | Creazione deploy upload | `01aebb09-0b29-4776-ab87-50d3f8eecf62` · reason=`deploy` | PI / 2AB / S7 | **PROVATO** |
| 3 | ~09:33 | ~10:33 | Intent tip Git | `49e38c3` | G2A / PI | **PROVATO come intent** · ≠ SHA runtime |
| 4 | ~09:34 | ~10:34 | Tentativi cancel / “previous good” | esito CLI non attestato in artefatti RO G2-B | G2A / PI | **Intent storico** · catena cancel **NON VERIFICABILE** nei soli log RO |
| 5 | 09:34:30–09:35:28 | 10:34:30–10:35:28 | Build `01aebb09…` | image name con tag deploy; **nessun** runtime log | S5 / S6 | Build **PROVATO** · runtime **NON PROVATO** |
| 6 | 09:34:45.943 | **10:34:45** | Deploy SUCCESS / attivo | `a6ad51cf-d302-4298-864e-97a56612980d` · reason=`redeploy` · cliCaller=`cursor` | S2 / S7 / 2AB | **PROVATO** |
| 7 | 09:35:20–09:36:20 | 10:35–10:36 | Build `a6ad51cf…` | `containerimage.digest: sha256:7025abf6…` · `image.name: …:a6ad51cf-…` | S4 | **PROVATO** |
| 8 | 09:36:46 | 10:36:46 | Container start + volume mount | instance legata al deploy attivo | S3 | **PROVATO** |
| 9 | 09:36:49 | 10:36:49 | Uvicorn + `Connected to MongoDB: omnia` | DB name `omnia` | S3 | **PROVATO** |
| 10 | 09:36:50 | 10:36:50 | `MongoDB indexes ensured` | ensure_indexes | S3 | **ESECUZIONE PROVATA** |
| 11 | 09:36:50 | 10:36:50 | seed_admin | admin exists · password matches · membership → agency preferita · demo seed skipped | S3 | **ESECUZIONE PROVATA** |
| 12 | 09:36:50 | 10:36:50 | publishing_catalog | `insert=0 update=15` | S3 | **MUTAZIONE PROVATA** (catalogo) |
| 13 | 09:36:51 | 10:36:51 | Scheduler start | trash/orphan **Added job** · private-listing tick eseguito `scanned=0 new=0` | S3 | **PROVATO** (con limiti sotto) |
| 14 | 09:36:51–09:36:53 | 10:36:51–10:36:53 | Startup complete · healthcheck OK · `/api/health` 200 | — | S3 / S4 | **PROVATO** |
| 15 | 09:40→11:55 | 10:40→12:55 | Cron saved_searches / tick periodici | nessun orphan/trash **Running** nel campione | S3 | Job periodici osservati; GC **non** eseguiti in finestra |
| 16 | post (doc) | post | Staging `d22253a3…` digest `0aa38b67…` | progetto **distinto** | G2A / 2AB / C2 | **PROVATO** (documentale pregresso) · non riosservato in G2-B |

### Sequenza `01aebb09` → `a6ad51cf` (distinzioni)

| Passo | Cosa è dimostrato | Cosa non lo è |
|-------|-------------------|---------------|
| Creazione `01aebb09` | Timestamp history + build log | — |
| Cancel esplicito | — | **NON VERIFICABILE** come evento ID dedicato nei soli artefatti RO G2-B |
| Stato finale `01aebb09` | **REMOVED** (S7 / 2AB) | Motivo REMOVED (cancel vs superseded) non attestato nei log deploy (S6 vuoto) |
| Creazione `a6ad51cf` | `redeploy` · `cliCaller=cursor` · SUCCESS | Non prova da sola l’intento umano “ripristino safe” |
| Runtime effettivo | Solo `a6ad51cf` ha log container + health | `01aebb09` **non** ha evidenza di processo applicativo avviato |

---

## 3. Matrice completa evento / fonte / timestamp / evidenza / verdetto

| Evento | Fonte | Timestamp | Evidenza (scrubbata) | Verdetto |
|--------|-------|-----------|----------------------|----------|
| Deploy commerciale non intenzionale (contesto) | PI / G2A | 10:33 CET | link/up su commerciale | **PROVATO** (contesto) |
| Deploy `01aebb09` creato | S7 / 2AB | 10:33:41 CET | ID + REMOVED | **PROVATO** |
| Runtime `01aebb09` | S6 | — | 0 log deploy | **NON PROVATO** |
| Deploy `a6ad51cf` attivo | S2 / S7 | 10:34:45 CET | SUCCESS · ancora attivo al momento acquisizione | **PROVATO** |
| Digest status = `7025abf6…` | S2 | meta attivo | `sha256:7025abf690ebce75b0adb28e7a5886df3fc4f352f978cf73f54b8fe209de9709` | **PROVATO** |
| Digest build = stesso | S4 | 09:36:20 UTC | `containerimage.digest: sha256:7025abf6…` | **PROVATO** · **coerente** status↔build |
| Digest ↔ immagine tag deploy | S4 | idem | `image.name: …/b68b446c…:a6ad51cf-…` | **PROVATO** (tag=deploy ID) |
| Digest ↔ commit Git | — | — | nessun `commitHash`/SHA repo in S2–S5 | **NON VERIFICABILE** |
| Intent Git `49e38c3` | G2A | tip agent | intent ≠ attestazione digest | **NON** usare come SHA runtime |
| Confronto digest vs staging `0aa38b67…` | 2AB / G2A | post-incidente | documentale pregresso; **non** riosservato in G2-B | **PROVATO come evidenza documentale pregressa** · riosservazione live **NON ACQUISITA — FUORI PERIMETRO** |
| DB connect `omnia` | S3 | 10:36:49 CET | `Connected to MongoDB: omnia` | **PROVATO** |
| ensure_indexes | S3 | 10:36:50 CET | `MongoDB indexes ensured` | **ESECUZIONE PROVATA** · ≠ wipe CRM |
| seed_admin | S3 | 10:36:50 CET | exists + password matches | **ESECUZIONE PROVATA** · update password **NON PROVATO** |
| membership → agency preferita | S3 | 10:36:50 CET | messaggio seed | **PERCORSO ESEGUITO** · effetto persistente membership **NON DIMOSTRATO** |
| Demo seed | S3 | 10:36:50 CET | skipped · nome `OMNIA_SEED_DEMO_AGENCY` off | **NON ESEGUITO** (registrato) |
| publishing_catalog | S3 | 10:36:50 CET | `insert=0 update=15` | **MUTAZIONE PROVATA** del **catalogo** · **non** = 15 record CRM |
| Scheduler | S3 | 10:36:51 CET | started + job list | **PROVATO** |
| private_listing_match_tick | S3 | 10:36:51 CET | executed · scanned=0 new=0 | **ESECUZIONE PROVATA** · impatto dati **nullo nel log** |
| trash / orphan GC | S3 | 10:36:51 CET | solo `Added job` · cron 04:15/04:30 UTC | **Schedulazione PROVATA** · **esecuzione in finestra NON PROVATA** |
| reap_stale_jobs | S3 | — | 0 hit | **NON PROVATO / NON LOGGATO** nel campione |
| Wipe CRM | S3 | ~11:06 CET | GET wipe → 405 | Wipe via quel path **NON PROVATO** |
| Mutazione wallet/billing/CRM docs | — | — | assente nei log | **NON DIMOSTRATO** |
| Nomi `ORPHAN_GC_*` | — | — | CLI values-unsafe; non nei log | **NON ACQUISITO — FUORI PERIMETRO / NON ACQUISIBILE IN SICUREZZA** |
| Baseline pre `e3b17942` / digest `41fc7f88…` | 2AB / S7 | 17-nov | REMOVED in history · canRedeploy storico | Esistenza storica **PROVATA** · recuperabilità oggi **NON VERIFICABILE** qui |

---

## 4. Riconciliazione startup (livelli obbligatori)

| Operazione | Codice presente (G2-A) | Codice/immagine distribuita | Esecuzione osservata | Mutazione dimostrata | Impatto commerciale verificato |
|------------|------------------------|-----------------------------|----------------------|----------------------|--------------------------------|
| ensure_indexes | Sì (lifespan) | Digest `7025abf6…` su `a6ad51cf` | **Sì** | Indici ensured (effetto schema/indici) | Documenti CRM **non** quantificati |
| seed_admin | Sì | idem | **Sì** | Password **non** aggiornata (matches); membership path loggato | Persistenza membership **non** dimostrata |
| publishing_catalog | Sì | idem | **Sì** | **update=15** sul catalogo | Catalogo publishing **sì** · CRM listings **no** |
| scheduler | Sì | idem | **Sì** | N/A (control plane job) | — |
| private_listing_match_tick | Sì | idem | **Sì** | scanned=0 new=0 | **Nessuna** nuova relazione nel log |
| trash / orphan GC | Sì (job) | idem | Solo schedule | **No** in finestra | **Non** dimostrato |
| reap_stale_jobs | Possibile in codice | idem | **No** nel campione | **No** | **Non** dimostrato |

---

## 5. Coerenza digest status ↔ build

| Campo | status / omnia-api-only (S2) | build log a6ad (S4) | Esito |
|-------|------------------------------|---------------------|-------|
| Deploy ID | `a6ad51cf-d302-4298-864e-97a56612980d` | tag immagine `…:a6ad51cf-…` | **Allineato** |
| Digest | `sha256:7025abf690ebce75b0adb28e7a5886df3fc4f352f978cf73f54b8fe209de9709` | `containerimage.digest: sha256:7025abf6…` (stesso hash completo) | **Coerente · PROVATO** |
| reason | `redeploy` | — | Solo status |
| cliCaller | `cursor` | — | Solo status |

---

## 6. Confronto commerciale / staging

| Voce | Valore | Stato in G2-B riconciliazione |
|------|--------|-------------------------------|
| Digest commerciale | `7025abf6…` | **Osservato** (S2+S4) |
| Digest staging `0aa38b67…` | da 2AB / G2A | **Solo documentale pregresso** · non riosservato (auth staging non usata) |
| Conclusione | digest diversi in evidenze pregresse | **PROVATO documentale** che OpenAPI uguale ≠ stessa immagine · **NON** nuova misura live |

---

## 7. Registro lacune e prove ancora necessarie

| Priorità | Lacuna | Perché conta | Auth proposta (non eseguita) |
|----------|--------|--------------|------------------------------|
| P0 | Aggregati Mongo RO (counts/indexes critici) | Unici a restringere impatto CRM/wallet | **G2-B-MONGO-RO-AGG** |
| P0 | Recuperabilità baseline `e3b17942` / `41fc7f88…` | Condizione minima per valutare rollback | UI/RO dedicato o EXT-004 prep |
| P1 | Catena cancel/redeploy con ID evento | Chiusura narrativa `01ae`→`a6ad` | Eventualmente UI RO / export events |
| P1 | Digest ↔ commit Git attestato | Chiudere intent vs runtime | Solo se Railway/attestation espone SHA senza mutate |
| P1 | Cronologia backup Railway ~16g | Alternativa forense | **G2-B-BAK-UI** |
| P2 | `ORPHAN_GC_*` names-only sicuro | Condizioni GC | Solo se UI/API names-only |
| P2 | Build log prima del cap `-n 500` | Completare coda build | Nuova acquisizione log (stessa auth se Founder riapre finestra) |
| P2 | Log deploy `01aebb09` | Confermare assenza runtime | Probabilmente irrecuperabili (REMOVED) |

**Regola:** assenza di riga di log ≠ prova di mancata esecuzione fuori campione.

---

## 8. Verdetti separati (richiesti)

### 8.1 Acquisizione Railway RO
**PASS CON LIMITAZIONI** — status, history umana, digest, log build/deploy `a6ad` acquisiti e scrubbati; variable values evitati; Mongo non toccato; staging non interrogato; campioni con cap `-n` e deploy `01ae` vuoto.

### 8.2 Ricostruzione deploy
**PASS CON LIMITAZIONI** — sequenza creazione `01aebb09` (REMOVED, build sì / runtime no) → `a6ad51cf` (SUCCESS, digest, runtime sì) **riconciliata**; dettaglio ID cancel **non** chiuso.

### 8.3 Esecuzione startup
**PASS CON LIMITAZIONI** — indexes, seed_admin, publishing_catalog, scheduler, private-listing tick **osservati**; trash/orphan solo schedulati; reap assente nel campione.

### 8.4 Impatto sui dati commerciali
**NON CHIUDIBILE / PASS CON LIMITAZIONI forense** — **unica mutazione quantitativa provata:** publishing_catalog `update=15`. Connessione DB e indexes **provati**. CRM documenti, wallet, billing, wipe: **non** dimostrati.

### 8.5 Integrità CRM / wallet / billing
**NON VERIFICABILE** — vietato dichiararli integri.

### 8.6 Readiness DR
**NON DIMOSTRATO** — Auth B Mode B post-evento non-PIT; Toshiba unica copia verificata; Auth C non autorizzata; rollback non raccomandato.

---

## 9. Precisazioni vincolanti (anti falsa certezza)

1. `update=15` = aggiornamenti **catalogo publishing**, non 15 record CRM.  
2. `membership → agency preferita` = path eseguito; persistenza membership **non** dimostrata dal solo log.  
3. `indexes ensured` ≠ wipe / rewrite documenti CRM.  
4. `password matches` ≠ prova di cambio password.  
5. Intent `49e38c3` ≠ commit nell’immagine `7025abf6…`.  
6. OpenAPI simile allo staging ≠ stesso digest.  
7. HOLD resta; rollback resta **non** raccomandato senza recuperabilità + seconda copia + auth EXT-004.

---

## 10. Proposta del successivo passo autorizzativo (**non eseguito**)

Ordine motivato:

1. **G2-B-MONGO-RO-AGG** — counts/indexes aggregati RO sul DB `omnia` commerciale (no documenti, no dump): massimo valore per restringere l’impatto dati.  
2. **G2-B-BAK-UI** — cronologia backup Railway (metadati): capire se esiste alternativa forense oltre Auth B.  
3. Solo dopo: valutazione documentata recuperabilità (`e3b17942` / digest `41fc7f88…`) e decisione HOLD vs altre misure.  
4. **A3-COPY** (secondo supporto) resta parallelo raccomandato prima di qualsiasi restore/Auth C.

**Non** eseguire Mongo, backup UI, rollback, restore, remount Toshiba in assenza di firma dedicata.

---

## 11. Checkpoint chiusura documentale G2-B Railway RO

| Controllo | Esito |
|-----------|-------|
| Nuove chiamate Railway in questa fase | **No** |
| Accesso Mongo | **No** |
| Lettura valori variabili | **No** |
| Toshiba / VeraCrypt | **Non toccati** |
| Commit / push | **No** |
| Artefatti `/tmp` originali | **Preservati** |
| Script tmp extract | **Non modificati** |

**Fine riconciliazione G2-B-RAIL-RO.**  
Forensics G2 globale: **APERTA** fino a Mongo aggregati / backup UI / decisione Founder.
