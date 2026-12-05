# OMNIA — GTM-01 — GAP LIST PER AGENZIA PILOTA

**Data:** 2026-12-05 Europe/Rome  
**Tipo:** analisi decisionale · **READ-ONLY** · nessuna connessione remota · nessun Mongo · nessun codice modificato  
**Branch di contesto:** `cursor/ciclo2-deep-tenant-isolation-b894` @ `49eeb33`  
**`origin/main`:** `c342fb0` (merge #248)  
**Criterio di successo:** impedimenti alla prova pilota eliminabili, non quantità di controlli.

---

## 0. Verdetto in una riga

**No:** oggi un’agenzia reale **non** può usare in sicurezza OMNIA su **produzione commerciale** come prova pilota controllata. Esiste invece un percorso tecnico su **staging** (già collaudato su un tip precedente) e un hardening isolamento/RBAC **locale** non ancora portato sull’ambiente del pilota.

---

## 1. Metodo e limiti

| Regola | Applicata |
|--------|-----------|
| Solo evidenze già in repo / report | Sì |
| Nessuna Railway / Mongo / RO / deploy / codice | Sì |
| Non riaprire G2B-21/44 connettività | Sì — `MONGOSH_CONNECTED` è **strumento**, non obiettivo |
| PASS ≠ «c’è il codice» · FAIL ≠ «manca prova recente» | Sì |
| Distinzione fatto / lacuna documentale / ipotesi | Per voce |

**Fonti principali usate**

| ID | Fonte |
|----|--------|
| S-SEC | `docs/reports/OMNIA-SECURITY-READINESS-MASTER.md` |
| S-P1 | `docs/reports/PROMPT1-RIALLINEAMENTO-PRE-GTM-2026-12-02.md` |
| S-C2 | `docs/reports/CICLO2-DEEP-TENANT-ISOLATION.md` |
| S-C1B | `docs/reports/CICLO1B-RBAC-MEMBERSHIP-MATRIX.md` |
| S-RBAC | `docs/reports/RBAC-TENANT-LOCAL-REGRESSION-2026-11-30.md` |
| S-W3 | `docs/pre-gtm/02-security-multitenant.md` |
| S-STG | `docs/reports/STAGING-DEEP-INTEGRATO-D193-CMJ-A4.md` |
| S-G2A | `docs/reports/EXT001-G2A-EVIDENCE-RECONCILIATION-2026-12-02.md` |
| S-G2B | `docs/reports/EXT001-G2B-RAIL-RO-RECONCILIATION-2026-12-02.md` |
| S-PI | `docs/reports/POST-INCIDENT-FORENSIC-AND-DR-PLAN.md` |
| S-AUTHB | `docs/reports/EXT001-A2-AUTH-B-RESULT-2026-12-02.md` + registry EXT |
| S-PAM | `memory/PRODUCT_ACCEPTANCE_MATRIX.md` |
| S-C4 | `docs/dogfood/C4-STRUCTURE.md` · `memory/DECISIONS.md` (D-193, D-145, B01) |
| S-S10 | `docs/audit/OMNIA_S10_GTM_01.md` |
| S-44R2 | `.tmp-v4-build/REPORT-G2B-44R2-DIRECT-SSH-EXPERIMENT.md` |

**Fuori perimetro di questa lista:** estetica UI, outreach commerciale, Stripe Live, multi-P.IVA network tipo Tecnocasa come requisito pilota singolo.

---

## 2. Matrice lacune (cinque aree)

### Area 1 — Isolamento tenant / agenzie

#### V1.1 — Hardening deep isolation (#250) non su `main` e non attestato sull’ambiente pilota

| Campo | Contenuto |
|-------|-----------|
| **Stato** | **BLOCCANTE** |
| **Problema** | Su branch sono chiusi V1 (bind B01 `active-agency` / stale `agency_ids`) e V2–V3 (fail-closed MLS/Deal/Visit/Chat/Video/AI-draft → 404). Su `main` resta solo #248. Staging Ciclo 2: HTTP A/B autenticato **NOT VERIFIED**. Produzione: tip runtime ≠ tip branch; isolamento deep **non** dichiarato. |
| **Evidenza** | S-C2 §4–§8 · S-RBAC (40 passed locale) · S-P1 §D/H · git: `main=c342fb0`, branch tip `49eeb33` |
| **Conseguenza pilota** | Rischio IDOR/oracle o switch agency non autorizzato se più tenant condividono l’istanza del pilota. |
| **Soluzione** | Portare tip Ciclo 2 (+#249) sull’ambiente scelto per il pilota (staging prima) e rieseguire smoke A↔B autenticato. |
| **Verifica minima chiusura** | Due agenzie sintetiche: outsider su deal/visit/thread/property → **404**; `active-agency` senza membership → deny; audit `security_events` coerente. |
| **Classe** | **Fatto** (gap merge/attestazione) · non ipotesi |

#### V1.2 — Isolamento CommercialCustomer / wallet A↔B su staging (tip precedente)

| Campo | Contenuto |
|-------|-----------|
| **Stato** | **GIÀ VERIFICATO** (con limite di tip) |
| **Problema / comportamento** | Su staging-deep D-193+CMJ+A4: isolamento CC A↔B HTTP+UI **PASS**; wallet B non legge A; CRM cross-tenant deny. |
| **Evidenza** | S-STG §0, §7, §13 · harness 38/38 · browser 10/10 |
| **Conseguenza** | Prova che il modello isolamento commerciale **funziona** su quel tip (`9b695b1…`), non che sia quello in commerciale oggi. |
| **Soluzione** | Nessuna, salvo **ripetizione** sul tip Ciclo 2 se il pilota usa staging aggiornato. |
| **Verifica minima** | Già chiusa per tip S-STG; da ripetere solo dopo cambio tip. |
| **Classe** | **Fatto** · limite = tip ≠ Ciclo 2 |

#### V1.3 — Documenti / fascicolo / attachment deep

| Campo | Contenuto |
|-------|-----------|
| **Stato** | **RESIDUALE ACCETTABILE** |
| **Problema** | Ciclo 2 elenca deep documenti/fascicolo/storage come residuo P1 successivo; getter chat già 404. |
| **Evidenza** | S-C2 §8 |
| **Conseguenza** | Rischio residuo su download fascicolo se usato in pilota; non blocca CRM core se il pilota evita fascicolo sensibile o usa solo dati sintetici. |
| **Mitigazione** | Policy pilota: niente documenti sensibili reali finché deep non chiuso; oppure smoke download cross-tenant dedicato. |
| **Verifica minima** | Cross-tenant download fascicolo/attachment → 404 uniforme. |
| **Classe** | **Fatto** documentato come residuo |

---

### Area 2 — AuthN / AuthZ

#### V2.1 — RBAC membership (#249) implementato in locale, non mergeato su `main`

| Campo | Contenuto |
|-------|-----------|
| **Stato** | **BLOCCANTE** (per cabina ruoli / sospensione affidabile sul pilota) |
| **Problema** | Role/suspend/unsuspend, dual-write, audit, `membership_suspended` → 403: testati in unit. FE MembersPage aggiornata in Ciclo 2. Non su `main`. Staging mutativo ruoli storicamente **non verificato** in 1B; smoke OpenAPI unauth 401 sì in Ciclo 2 staging. |
| **Evidenza** | S-C1B · S-C2 §6–§7 · S-RBAC · S-SEC G4 «IN AVANZAMENTO» |
| **Conseguenza** | Senza tip sul runtime pilota: gestione collaboratori (ruolo/sospensione/session revoke) incompleta o divergente. |
| **Soluzione** | Stesso intervento di V1.1: tip #249+#250 sull’ambiente pilota + smoke ruolo/sospensione. |
| **Verifica minima** | Branch admin denied role change; suspend → 403; cross-org member 404; session revoke effettivo. |
| **Classe** | **Fatto** |

#### V2.2 — Session revocation B14 / tenant guard W3

| Campo | Contenuto |
|-------|-----------|
| **Stato** | **GIÀ VERIFICATO** (locale + W4 staging pre-Ciclo2) |
| **Problema / comportamento** | Sessioni `sid`/`sv` + revoke multi-processo PASS; tenant guard fail-closed; HTTP dual-tenant 19 scenari PASS; W4 «A con residui». |
| **Evidenza** | S-W3 · D-193 in `memory/DECISIONS.md` |
| **Conseguenza** | Base auth session/tenant **affidabile** sul codice di quel percorso; non sostituisce V1.1/V2.1 sul tip commerciale post-incidente. |
| **Soluzione** | Nessuna per chiusura storica. |
| **Verifica minima** | Già chiusa nei report W3/W4. |
| **Classe** | **Fatto** |

#### V2.3 — Superficie RBAC osservata in OpenAPI commerciale post-incidente

| Campo | Contenuto |
|-------|-----------|
| **Stato** | **RESIDUALE ACCETTABILE** (solo se si resta in HOLD e non si espone il commerciale a terzi) |
| **Problema** | Post-incidente: path role/suspend **presenti** in OpenAPI commerciale; ≠ testati. Codice runtime digest `7025abf6…` / deploy `a6ad51cf…` ≠ tip branch attuale. |
| **Evidenza** | S-PI §8 · S-G2A · S-G2B timeline |
| **Conseguenza** | Ipotesi operativa: superficie RBAC **probabile** in prod senza batteria test. Non basta per certificare AuthZ. |
| **Mitigazione** | HOLD: nessun onboarding terzi su commerciale finché V1.1/V2.1 chiusi sull’ambiente scelto. |
| **Verifica minima** | Smoke autenticato sul runtime reale del pilota (dipendenza Production/staging). |
| **Classe** | **Fatto** (presenza OpenAPI) + **ipotesi** (completezza comportamento) |

---

### Area 3 — Wallet, CommercialCustomer, subscription, billing

#### V3.1 — Integrità wallet / billing / CRM su commerciale post-incidente

| Campo | Contenuto |
|-------|-----------|
| **Stato** | **BLOCCANTE** |
| **Problema** | Mutazione **provata** su `publishing_catalog` (`update=15`). Wallet/ledger/CRM/subscription: **né mutazione dimostrata né esclusa**. «Non dichiarato integro». HOLD commerciale raccomandato. |
| **Evidenza** | S-G2B §0 · S-G2A §4 · S-AUTHB («integrità commerciale post-incidente non dichiarata») |
| **Conseguenza** | Non si può affidare a un’agenzia reale (né a Nicastro dogfood) un saldo crediti / subscription / dati CRM commerciali senza prova aggregata. |
| **Soluzione** | Verifica RO aggregata mirata (counts/status ultimi movimenti, no dump documenti) **oppure** pilota solo su staging con seed sintetico. |
| **Verifica minima** | Aggregati RO su `cc_credit_wallets` / ledger / properties / clients / subscriptions vs baseline attesa; esito «integro / anomalo / non conclusivo». |
| **Dipendenza Production** | **Sì** — non risolvibile solo con evidenze locali. Tool tunnel: S-44R2 `MONGOSH_CONNECTED` (mezzo, non eseguito qui). Auth dedicata tipo EXT-001-G2B-MONGO-RO-AGG. |
| **Classe** | **Fatto** (gap prova) |

#### V3.2 — Modello 1 P.IVA → 1 CC → 1 wallet; filiali = Organization

| Campo | Contenuto |
|-------|-----------|
| **Stato** | **GIÀ VERIFICATO** (struttura + staging wallet) |
| **Problema / comportamento** | C4 chiuso in main: 1 CC, N org, 1 wallet centrale. Staging: grant/alloc/revoke/redistribute/debit + filiale A1 **PASS**. |
| **Evidenza** | S-C4 · S-STG §7/§10 · DECISIONS B01/D-189 |
| **Conseguenza** | Pilota agenzia singola P.IVA è sul modello collaudato. |
| **Soluzione** | Nessuna. |
| **Verifica minima** | Già chiusa C4 T1–T13 / staging wallet. |
| **Classe** | **Fatto** |

#### V3.3 — Self-serve checkout OFF / Stripe Live vietato / side-effect wallet post-webhook

| Campo | Contenuto |
|-------|-----------|
| **Stato** | **RESIDUALE ACCETTABILE** |
| **Problema** | `/billing/checkout` → `503 self_serve_blocked` (D-115) su staging W4; Stripe Live non autorizzato; side-effect wallet post-webhook «non deep-verificato». |
| **Evidenza** | D-193 residui · registry EXT-006 (S-P1) · S-W3 residui |
| **Conseguenza** | Pilota controllato può vivere con **Stripe Test** + attivazione/crediti **assistiti Ops** (Main Admin / Super Admin). Self-serve non obbligatorio per un pilota chiuso. |
| **Mitigazione** | Runbook Ops: piano/crediti via cabina; niente Live keys; accettare assenza self-serve. |
| **Verifica minima** | Main Admin vede piano/wallet; allocate/debit su staging o seed pilota funziona (già PASS S-STG). |
| **Classe** | **Fatto** |

#### V3.4 — Network multi-P.IVA (affiliati autonomi)

| Campo | Contenuto |
|-------|-----------|
| **Stato** | **RESIDUALE ACCETTABILE** (fuori scope pilota singolo) |
| **Problema** | Affiliati P.IVA distinte = CC distinti: **non ancora E2E**. |
| **Evidenza** | S-C4 · DECISIONS / RIPRENDI |
| **Conseguenza** | Irrilevante se il pilota è **una** agenzia / una P.IVA. |
| **Mitigazione** | Escludere franchising multi-P.IVA dal perimetro pilota. |
| **Verifica minima** | N/A per pilota singolo. |
| **Classe** | **Fatto** |

---

### Area 4 — Flusso Persona → Incarico → Listing → Richiesta → Trattativa → Visita

#### V4.1 — Collab → Visita → Deal (CMJ) su staging-deep

| Campo | Contenuto |
|-------|-----------|
| **Stato** | **GIÀ VERIFICATO** (tip S-STG) |
| **Problema / comportamento** | Collab partner, visit slots, agree, completed, deal create + idempotenza **PASS**; browser Collaborazioni/Deals **PASS**. |
| **Evidenza** | S-STG §8–§11 |
| **Conseguenza** | Trattativa/Visita/Deal collaudati su staging integrato. |
| **Soluzione** | Nessuna sul tip storico; rieseguire se tip cambia. |
| **Verifica minima** | Già chiusa per quel tip. |
| **Classe** | **Fatto** |

#### V4.2 — Journey prodotto J1–J9 (PAM): codice sì, dogfood produzione no

| Campo | Contenuto |
|-------|-----------|
| **Stato** | **BLOCCANTE** (per dichiarare «l’agenzia lavora») |
| **Problema** | Matrice PAM: flussi Cliente→Richiesta→Match, Immobile→foto→visibility, Attività, MLS, Import = ✅ codice su `main`; fase 4 dogfood Nicastro/prod = **⬜ non segnata**. Nessun report post-incidente che ripercorra Persona/Incarico/Listing/Richiesta end-to-end su commerciale. |
| **Evidenza** | S-PAM (aggiornato 12-Nov-2026) · S-G2A §4 domini Persona/Listing/… senza prova mutazione/integrità |
| **Conseguenza** | Non esiste evidenza sufficiente che un’agenzia reale completi la spina dorsale **sull’ambiente che userà**. Codice ≠ collaudo pilota. |
| **Soluzione** | Eseguire checklist PAM J1–J9 (o sottoinsieme pilota) sull’ambiente scelto, con account pilota, dopo V3.1 se commerciale. |
| **Verifica minima** | Almeno: Cliente → Richiesta; Immobile listing; Attività; Visita o Deal se in scope; Match o «Oggi» — tutti con gate S/C/R/A/F minimi. |
| **Classe** | **Lacuna documentale/operativa** (non prova di bug) |

#### V4.3 — «Incarico» come step nominato esplicito

| Campo | Contenuto |
|-------|-----------|
| **Stato** | **RESIDUALE ACCETTABILE** |
| **Problema** | La spina dorsale di prodotto cita «Incarico»; le evidenze collaudo parlano di Cliente/Attività/Listing/Richiesta/Collab/Visit/Deal. Mapping «Incarico»↔entità runtime non ri-attestato in un report recente dedicato. |
| **Evidenza** | S-P1 §C · S-PAM J3/J4 · assenza report «Incarico E2E» recente |
| **Conseguenza** | Rischio di ambiguità di vocabolario, non necessariamente di feature assente. |
| **Mitigazione** | Nel collaudo pilota nominare esplicitamente lo step Incarico (o equivalente Attività/mandato) e segnarlo. |
| **Verifica minima** | Una creazione «incarico/mandato» collegata a Persona + Listing con continuità UI. |
| **Classe** | **Lacuna documentale** |

---

### Area 5 — Funzionamento effettivo dell’applicazione

#### V5.1 — Staging-deep usabilità browser (tip precedente)

| Campo | Contenuto |
|-------|-----------|
| **Stato** | **GIÀ VERIFICATO** (tip S-STG) |
| **Problema / comportamento** | Login, billing UI, collaborazioni, deals, MLS, MLS-off, console hard errors: 10/10 PASS; nessun 5xx inatteso. |
| **Evidenza** | S-STG §11 |
| **Conseguenza** | L’app **può** essere usata in uno staging pin-checked. |
| **Soluzione** | Nessuna sul tip storico. |
| **Verifica minima** | Già chiusa. |
| **Classe** | **Fatto** |

#### V5.2 — HOLD commerciale + freeze deploy

| Campo | Contenuto |
|-------|-----------|
| **Stato** | **BLOCCANTE** (per pilota su produzione commerciale) |
| **Problema** | HOLD: no deploy/restart/rollback/var mutate su `omnia-api` commerciale. Incidente 30-nov non chiuso forensicamente (G2 aperta su impatto dati). |
| **Evidenza** | S-G2B · S-G2A §7 · S-SEC G0–G2 · S-PI |
| **Conseguenza** | Non si può «aprire» un’agenzia terza sul commerciale, né promuovere fix isolamento lì, finché HOLD + integrità non sono risolti o il pilota è spostato altrove. |
| **Soluzione** | (A) Pilota **solo staging** finché HOLD; oppure (B) chiudere V3.1 + decisione Founder di uscita HOLD controllata. |
| **Verifica minima** | Decisione Founder scritta su venue pilota + (se commerciale) esito integrità + revoca HOLD con condizioni. |
| **Classe** | **Fatto** |

#### V5.3 — Smoke GTM-01 storico (Ott-2026)

| Campo | Contenuto |
|-------|-----------|
| **Stato** | **GIÀ VERIFICATO** (storico; non sufficiente oggi) |
| **Problema / comportamento** | `gtm01_smoke.py` LIVE PASS 20 worker, checkout test, media OK — 10 Ott 2026. Non sostituisce readiness post-incidente 2026-11/12. |
| **Evidenza** | S-S10 · D-121 |
| **Conseguenza** | Prova che un percorso demo/smoke **è esistito**; non chiude GTM-01 2026-12. |
| **Soluzione** | Non ripetere come obiettivo; riusare solo come riferimento script. |
| **Verifica minima** | N/A come chiusura attuale. |
| **Classe** | **Fatto storico** |

#### V5.4 — DR: dump Auth B sì, restore Auth C no

| Campo | Contenuto |
|-------|-----------|
| **Stato** | **RESIDUALE ACCETTABILE** (pilota corto controllato) |
| **Problema** | Auth B Mode B: archive acquisito + L1–L3 PASS; seconda copia e Auth C restore **assenti**; G3 master **NON PASS**. |
| **Evidenza** | S-AUTHB · S-SEC G1/G3 · registry EXT-001-A2-AUTH-B |
| **Conseguenza** | Rischio perdita/RTO non dimostrato se il DB pilota (soprattutto commerciale) si corrompe. Accettabile solo con: venue staging, o commerciale con HOLD + dump già in cassaforte + niente mutate distruttive. |
| **Mitigazione** | Preferire staging; se commerciale: vietare wipe/restore/ops pericolose; pianificare Auth C **prima** di espandere oltre 1 agenzia. |
| **Verifica minima** | Per alzare a «DR ok pilota»: Auth C restore isolato PASS (dipendenza futura, non eseguita). |
| **Classe** | **Fatto** |

#### V5.5 — Connettività Mongo diretta (G2B-44R2)

| Campo | Contenuto |
|-------|-----------|
| **Stato** | **GIÀ VERIFICATO** (strumento ops) |
| **Problema / comportamento** | OpenSSH diretto SI + chiave workspace → `MONGOSH_CONNECTED` / `HOLD_OK_THEN_MONGOSH_OK`. |
| **Evidenza** | S-44R2 |
| **Conseguenza** | Sblocca **future** verifiche RO; **non** sblocca il pilota da solo. |
| **Soluzione** | Nessuna celebrazione/conteggio ulteriore. |
| **Verifica minima** | Già chiusa. |
| **Classe** | **Fatto** |

---

## 3. Sintesi per stato

### 3.1 Bloccanti (ordine di gravità)

| # | Voce | Perché prima |
|---|------|----------------|
| **B1** | V5.2 + V3.1 — HOLD + integrità CRM/wallet/billing non verificabile su commerciale | Senza venue sicura o dati fidati non esiste pilota «reale» |
| **B2** | V1.1 + V2.1 — Isolamento deep + RBAC non attestati sul runtime del pilota | Sicurezza multi-tenant / cabina ruoli |
| **B3** | V4.2 — Journey PAM / spina dorsale non dogfoodate sull’ambiente pilota | «Funziona l’agenzia?» ancora non dimostrato dove conta |

### 3.2 Residuali accettabili (con mitigazione)

| Voce | Mitigazione pilota |
|------|-------------------|
| V1.3 fascicolo deep | Niente documenti sensibili reali |
| V2.3 RBAC OpenAPI prod non testato | Nessun terzo su commerciale sotto HOLD |
| V3.3 self-serve OFF / no Stripe Live / webhook wallet | Ops-assisted + Stripe Test |
| V3.4 multi-P.IVA | Una sola P.IVA |
| V4.3 naming Incarico | Checklist esplicita nello smoke |
| V5.4 DR Auth C assente | Staging preferito; dump Auth B già acquisito |

### 3.3 Già verificato (rilevanti al pilota)

| Voce | Limite onesto |
|------|----------------|
| V1.2 isolamento CC staging | Tip pre-Ciclo2 |
| V2.2 W3/B14 session+tenant | Locale / W4 |
| V3.2 modello CC/org/wallet + C4 | Struttura; non = integrità prod |
| V4.1 CMJ Visit/Deal staging | Tip S-STG |
| V5.1 browser staging | Tip S-STG |
| V5.3 smoke S10 Ott-2026 | Storico |
| V5.5 tunnel mongosh | Solo strumento |

---

## 4. Sequenza minima verso la prova pilota

1. **Decisione venue (Founder, 1 scelta)**  
   - **Staging-only** (consigliata sotto HOLD), oppure  
   - **Commerciale** solo dopo chiusura B1 (integrità).

2. **Se commerciale resta candidata:** esecuzione RO aggregata mirata (auth dedicata; usa S-44R2 come mezzo) → esito integro/anomalo.  
   *Dipendenza Production — non eseguita in GTM-01.*

3. **Allineare runtime pilota al tip isolamento/RBAC** (staging redeploy Ciclo 2+#249+#250; commerciale solo post-uscita HOLD e decisione merge).

4. **Smoke sicurezza A↔B + RBAC** sull’ambiente pilota (chiude B2).

5. **Collaudo spina dorsale** (sottoinsieme PAM + Visit/Deal se in scope) con account agenzia pilota (chiude B3).

6. **Accettare per iscritto i residuali** §3.2 (self-serve, DR, fascicolo, multi-P.IVA).

7. **Solo allora** onboarding agenzia pilota controllata.

**Non in sequenza:** nuovi inventari collection, rifare G2B-44, audit estetici, Stripe Live, merge su `main` senza decisione Founder.

---

## 5. Risposte obbligatorie (senza ambiguità)

### 1. OMNIA può essere provato oggi da un’agenzia pilota?

**No su produzione commerciale.**  
**Sì, solo come pilota tecnico controllato su staging**, e solo dopo aver chiuso B2+B3 su quel tip (oggi B2/B3 su tip Ciclo 2 risultano ancora aperti: isolamento A/B HTTP e journey non ri-collaudati sul tip attuale).

### 2. Se no, quali sono gli impedimenti effettivi?

1. HOLD + integrità dati commerciali non dimostrata (B1).  
2. Hardening isolamento/RBAC non attestato sul runtime che il pilota userebbe (B2).  
3. Assenza di collaudo journey agenzia sull’ambiente pilota post-incidente (B3).

### 3. Qual è il primo intervento concreto da realizzare?

**Fissare la venue del pilota e, in coerenza:**

- se **staging** → primo intervento tecnico = **redeploy/pin tip Ciclo 2 su staging + smoke isolamento A↔B e RBAC** (attacca B2; non tocca commerciale);  
- se **commerciale** → primo intervento = **verifica integrità RO aggregata** (attacca B1; dipendenza Production + auth; non eseguita qui).

Raccomandazione analitica da evidenze: **staging-first** finché HOLD resta.

### 4. Quali rischi possiamo accettare durante il pilota?

- Self-serve OFF e Stripe solo Test, billing assistito.  
- DR senza Auth C per durata corta su staging (dump Auth B già esiste per commerciale, ma restore non dimostrato).  
- Fascicolo/documenti deep non chiuso (niente sensibili reali).  
- Nessun network multi-P.IVA.  
- Naming Incarico da chiarire in checklist, non come rewrite prodotto.

### 5. Quali condizioni oggettive permetteranno di dichiarare la prova pilota pronta?

Tutte vere insieme:

1. Venue scelta e, se commerciale, B1 chiuso con esito «integro» o anomalia gestita.  
2. Runtime pilota = tip con #249+#250 (o equivalente attestato) + smoke A↔B/RBAC **PASS**.  
3. Checklist spina dorsale (PAM ridotta) **PASS** su quel runtime con utente agenzia.  
4. Residuali §3.2 accettati per iscritto dal Founder.  
5. Nessun claim «GTM READY globale» — solo «pilota controllato pronto».

---

## 6. Dichiarazione di esecuzione GTM-01

- Nessuna connessione Railway o Production in questo passaggio.  
- Nessuna operazione MongoDB.  
- Nessuna acquisizione RO.  
- Nessun deploy / rollback / modifica codice.  
- Nessuna richiesta di autorizzazione Founder emessa.  
- G2B-21/44 non riaperti; S-44R2 usato solo come evidenza strumento.  
- Deliverable: questo file in `.tmp-v4-build/`.

**STOP.**

---

**SHA-256 (contenuto fino a STOP. incluso):** `c905d0537afe0717e6aee223565dd8993c5af9357e7f46af76441e466ee597b3`
