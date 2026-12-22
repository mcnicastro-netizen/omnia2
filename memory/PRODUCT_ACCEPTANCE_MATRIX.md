# OMNIA Product Acceptance Matrix

**SoT collaudo flussi gestionale** · aggiornato 22-Dic-2026 (~16:00 CET · Europe/Rome) · venue dogfood = Staging · Production HOLD
**Principio (audit 2)**: ogni operazione ha un *prima*, un’*azione* e un *passo successivo evidente*.  
**Ordine programma**: (1) flussi · (2) design system navy/oro · (3) esperienza quotidiana · (4) QA journey.  
**Non-done**: «il pulsante funziona» ≠ flusso concluso.

## Gate obbligatori (5)

| # | Gate | Domanda |
|---|------|---------|
| S | Salvataggio | Il dato viene registrato? |
| C | Continuità | Dove mi porta dopo il salvataggio? |
| R | Relazione | Cliente, immobile e richiesta sono collegati (se serve)? |
| A | Azione | Posso proseguire senza tornare alla sidebar? |
| F | Feedback | Capisco cosa è completato e cosa manca? |

**Done** = S∧C∧R∧A∧F tutti ✅.

---

## Stato programma (post merge)

| Fase | Cosa | PR su main | Stato |
|------|------|------------|-------|
| 1 Flussi P0–P2 | Desk flows, Cliente→Richiesta, Visibility, Oggi, Portali, Import | #192 · #195 · #196 · #197 · #198 | ✅ codice |
| 2 Design system | Token `crm-*`, Immobili, Attività, MLS, Clienti | #199 · #200 · #201 · #202 | ✅ codice |
| 3 Quotidiano | Oggi, Match, Richieste, Lucide shell | #203 · #204 · #205 | ✅ codice |
| 4 QA journey | Collaudo gate su **Staging** (FE staging). **Production HOLD.** | questo doc | Dogfood Founder su schermate e funzioni **eseguito su Staging**. Non equivale al completamento né alla certificazione dell’intero journey operativo di un’agenzia. |

---

## Matrice 9 journey (stato su `main`)

### J1 — Avvio

| Gate | Esito | Note |
|------|-------|------|
| S | ✅ | `setup_journey` persistito |
| C | ✅ | Un passo in focus + Continuare / rail |
| R | n/a | — |
| A | ✅ | Link a sito / import / MLS / publishing |
| F | ✅ | Segna fatto + embed D-170 |

**Done?** ✅ codice · dogfood schermate su Staging eseguito · ⬜ certificazione journey. Production HOLD.

---

### J2 — Immobile → foto → visibilità

| Gate | Esito | Note |
|------|-------|------|
| S | ✅ | POST/PATCH property |
| C | ✅ | Post-create → `/{id}?created=1` (focus foto) |
| R | ✅ | Seller client / owner fields |
| A | ✅ | Select visibility public / mls_only / private |
| F | ✅ | Banner created + coach |

**Done?** ✅ codice · dogfood schermate su Staging eseguito · ⬜ certificazione journey. Production HOLD.

---

### J3 — Attività → Cliente → Immobile

| Gate | Esito | Note |
|------|-------|------|
| S | ✅ | POST activities |
| C | ✅ | Lista / settimana |
| R | ✅ | EntitySearch typeahead (no UUID) |
| A | ✅ | Link Cliente / Immobile in riga |
| F | ✅ | Filtri Aperte/Oggi/Settimana |

**Done?** ✅ codice · dogfood schermate su Staging eseguito · ⬜ certificazione journey. Production HOLD.

---

### J4 — Cliente → Richiesta → Match

| Gate | Esito | Note |
|------|-------|------|
| S | ✅ | Create client |
| C | ✅ | Searcher → `/requests/new?client_id=&created=1` |
| R | ✅ | Brief legato al client |
| A | ✅ | CTA Match da scheda cliente |
| F | ✅ | Banner next su request form |

**Done?** ✅ codice · dogfood schermate su Staging eseguito · ⬜ certificazione journey. Production HOLD.

---

### J5 — MLS adesione → condivisione

| Gate | Esito | Note |
|------|-------|------|
| S | ✅ | Join/leave MLS |
| C | ✅ | Banner «Vai agli immobili» post-join |
| R | ✅ | Inventory card → scheda CRM o cloud |
| A | ✅ | Visibility su immobile |
| F | ✅ | Embed kit se sito external (D-170) |

**Done?** ✅ codice · dogfood schermate su Staging eseguito · ⬜ certificazione journey (box su sito proprio). Production HOLD.

---

### J6 — Oggi → scheda

| Gate | Esito | Note |
|------|-------|------|
| S | n/a | — |
| C | ✅ | `recent[].href` cliccabili |
| R | ✅ | Link a client/property/activity/match |
| A | ✅ | Empty → Apri Clienti |
| F | ✅ | Cockpit gruppi + KPI |

**Done?** ✅ codice · dogfood schermate su Staging eseguito · ⬜ certificazione journey. Production HOLD.

---

### J7 — Match

| Gate | Esito | Note |
|------|-------|------|
| S | ✅ | Motore match |
| C | ✅ | Empty guidato (nuovo immobile / acquirente) |
| R | ✅ | CTA da scheda cliente |
| A | ✅ | Lead score + breakdown |
| F | ✅ | Min score filter |

**Done?** ✅ codice · dogfood schermate su Staging eseguito · ⬜ certificazione journey. Production HOLD.

---

### J8 — Portali

| Gate | Esito | Note |
|------|-------|------|
| S | n/a | — |
| C | ✅ | Percorso reale: sito → feed → social |
| R | n/a | — |
| A | ✅ | Tab «Attivabili ora» default se vuoto |
| F | ✅ | Idealista/Immobiliare «In arrivo» onesto |

**Done?** ✅ codice · dogfood schermate su Staging eseguito · ⬜ certificazione journey. Production HOLD.

---

### J9 — Import Avvio

| Gate | Esito | Note |
|------|-------|------|
| S | ✅ | Import clienti/immobili |
| C | ✅ | CTA brief + Continua Avvio |
| R | ✅ | Hint: crea richieste per acquirenti |
| A | ✅ | Avvio step Clienti con link richiesta |
| F | ✅ | Done UI post-commit |

**Done?** ✅ codice · dogfood schermate su Staging eseguito · ⬜ certificazione journey. Production HOLD.

---

## Checklist dogfood Founder (fase 4)

**Ambiente effettivo del dogfooding:** Staging, non Production.
**Production** resta esplicitamente in **HOLD**. Collaudo Production solo con autorizzazione Founder distinta.
Il dogfooding delle schermate e delle funzioni **non equivale** al completamento e alla certificazione dell’intero journey operativo di un’agenzia. Done PAM resta S∧C∧R∧A∧F. Non ripetere il giro già svolto.

Checklist di riferimento (osservata su Staging; non è certificazione journey):

1. **J1** — Completa / ripercorre un passo Avvio; verifica Continuare e (se external) snippet MLS.
2. **J2** — Nuovo immobile → resti in scheda → carica foto → imposta visibility.
3. **J3** — Nuova attività con typeahead cliente + immobile → apri i link.
4. **J4** — Nuovo acquirente → landi su nuova richiesta → salva brief → Apri Match.
5. **J5** — MLS join → Vai agli immobili → apri card inventory → (sito) box embed.
6. **J6** — Oggi: click su una riga recente; empty state se vuoto.
7. **J7** — Match empty o lista; da cliente CTA Match.
8. **J8** — Portali: vedi sito/feed/social prima di Idealista.
9. **J9** — Import clienti (anche 1 riga) → vedi CTA brief / Continua Avvio.
10. **Superficie** — Immobili/Attività/MLS/Clienti/Oggi/Match/Richieste + sidebar Lucide oro su attivo.

Esito del giro già svolto su Staging:

| Journey | Dogfood Staging (schermate/funzioni) | Certificazione journey | Production |
|---------|--------------------------------------|------------------------|------------|
| J1–J9 | Eseguito su Staging | ⬜ non certificato | HOLD / non eseguito |
| Superficie D-171 | Osservata su Staging | ⬜ non certificata | HOLD |

---

## Riferimenti

- D-171 identità · D-172 flussi · D-170 embed MLS
- PR flusso: #192–#198 · PR design: #199–#205
