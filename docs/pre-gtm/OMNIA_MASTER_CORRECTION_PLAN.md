# OMNIA_MASTER_CORRECTION_PLAN

**Specifica integrata pre-GTM** · revisione documentale 22-Dic-2026 · Europe/Rome · chiusura residui D-F13–D-F16 e HAL Legal
**Tipo:** documentazione · nessuna implementazione · nessun commit/push/deploy · in questo passaggio SoT `memory/` non modificata
**Ruolo Cursor:** auditor (D-175). Questo documento **non** autorizza codice.
**Ambiente dogfood:** FE staging · tenant GTM04AB Agency A. Staging ≠ Production.

**Base documentale unica**

| Documento | Path |
|---|---|
| Registro findings | `docs/pre-gtm/OMNIA_DOGFOOD_FINDINGS_REGISTER.md` |
| Decisioni Founder | `docs/pre-gtm/OMNIA_FOUNDER_DECISIONS_REGISTER.md` |
| Tracciabilità | `docs/pre-gtm/OMNIA_DOGFOOD_TRACEABILITY_MATRIX.md` |
| Nota storica PAM | `docs/pre-gtm/PAM_DOGFOOD_VENUE_CORRECTION.md` — correzione D-F10 già applicata |
| PAM SoT | `memory/PRODUCT_ACCEPTANCE_MATRIX.md` — venue Staging, Production HOLD; non modificata in questo passaggio |

Copie di lavoro precedenti in `.tmp-v4-build/` restano diario; **canonico** = `docs/pre-gtm/`.

---

## 0. Fonti, regole, decisioni recepite

Fonti: registro DF/UXW · decisioni D-F · SoT OPEN/SOLVED (letta, non modificata) · PAM SoT (letta; venue Staging, Production HOLD) · ricognizioni tecniche già chiuse.

**Non ripetere** T0–T8. **Non** chiedere di riaprire schermate. **Non** pulire fixture 05B/08B. **Non** riaprire GTM-04E, 05B/08B API, 06C, 10B→13, O-P06, GTM-13 senza nuove evidenze.

**Recepite (APPROVATE; implementazione NON AVVIATA):** D-F01 incarico = record distinto · D-F02 binario A · D-F03 no cleanup · **D-F04** Trattative/Trattativa e stati italiani · **D-F05** OpenAPI eSignature FEA con OTP, subordinata a verifiche e attivazione contrattuale · **D-F06** wallet-credit gate visure OpenAPI · **D-F07** upload manuale APE mantenuto, API come obiettivo · **D-F08** portali non disponibili senza accordi, credenziali, integrazione e test verificati · **D-F09** onboarding non bloccante · **D-F10** PAM Staging / Production HOLD, già applicata · D-F11 visite UX coerente / backend distinti · D-F12 Customer Care minimo pre-GTM · **D-F13** catalogo provenienza · **D-F14** ruoli / stato relazione / priorità · **D-F15** quattro dimensioni stato immobile · **D-F16** checklist documentale a tre categorie · residui **D-F13-R1/R2, D-F14-R1, D-F15-R1/R2, D-F16-R1** APPROVATI / RISOLTI · **HAL Legal** requisito strategico APPROVATO.

**Non aperte come decisioni:** D-F04…D-F10. Stati Trattativa già approvati: Aperta, Proposta preparata, Conclusa, Persa. D-F05 FEA OTP già approvata; verifiche e contratto = gate di attivazione. D-F06: sandbox fino a nuova autorizzazione Founder per il live. Residui D-F13-R1/R2, D-F14-R1, D-F15-R1/R2, D-F16-R1 **APPROVATI / RISOLTI**. Push/commit SoT non è D-F10.

**Regola produzione-first:** ogni modifica applicativa OMNIA deve essere progettata per il prodotto destinato alla produzione. Staging è ambiente di verifica, non destinazione architetturale. La pulizia dei dati di prova deve essere operativa e non generare strumenti software dedicati.

**UX Writing:** UXW-001…009 obbligatori in **ogni** cantiere. Ogni intervento UI consegna la tabella testo attuale/proposto. Nessuna sostituzione automatica.

**Classi evidenza:** UI-OBS ≠ CODE-CONFIRMED. HYPOTHESIS resta ipotesi. Nessun DF è RESOLVED.

PAM: il dogfooding svolto è su **Staging**. Dogfood schermate ≠ certificazione journey. **Production HOLD.** Questo passaggio non modifica la PAM.

---

## 1. Sintesi dello stato reale

OMNIA ha i moduli di un gestionale. Non è ancora usabile come sistema operativo di agenzia per tutta l’attività.

1. **Incarico** — D-F01: serve un record distinto. Oggi immobile + `seller_client_id`. Mandati = acquisizione D-129. PDF Modulistica scollegato. Firma mock.
2. **Ciclo commerciale** — API PASS. Dogfood: Match incoerente, Deal, cronologia, completezza, visite. D-F11: UX visita coerente, backend possono restare due. D-F13/D-F14: anagrafica con provenienza, ruoli, stato relazione e priorità distinti. D-F15: completezza ≠ pubblicato.
3. **Linguaggio** — il Founder ha giudicato l’esperienza poco chiara e troppo tecnica. Correggere il backend lasciando i testi invariati **non** chiude il piano.
4. **Pubblicazione / strumenti** — major non ready; APE upload = pilot provvisorio; visure senza debito crediti = P1; VS generate chiuso, copy tecnico OPEN (DF-048); DF-020 conteggio VS da verificare senza riaprire GTM-13. HAL Legal: requisito strategico approvato; fonti DA SVOLGERE; implementazione NON AVVIATA.
5. **Customer Care** — D-F12 P1. HAL Guida esiste. Ticket/escalation/coda SA **non** esistono.
6. Tenant, invite, wallet: chiusi nei loro perimetri. DF-054/056 restano gap di chiarezza UI, non riapertura di O-P06/GTM-06C.

Obiettivo: un’agenzia lavora l’intera giornata in OMNIA.

---

## 2. Requisito trasversale UXW (tutti i cantieri)

Prima di chiudere un intervento che tocca UI:

- applicare i gruppi UXW del registro pertinenti alla schermata;
- tabella: testo attuale · proposto · contesto · motivo · approvazione · componente;
- distinguere servizio disponibile / simulato / non attivo;
- non lasciare token inglesi o snake_case in UI (`manual`, `open_deal_or_feedback`, `proposal_prepared`, `feed_pull`);
- usare i vocabolari approvati D-F04, D-F13, D-F14, D-F15, D-F16 su ogni schermata toccata.

Cantiere 3 è il custode del lessico, ma C1/C2/C4/C5 non possono chiudere una schermata con testi da sviluppatore.

---

## 3. I cinque cantieri

### Cantiere 1 — Core gestionale

**Rilievi:** DF-005, DF-018, DF-027, DF-028, DF-029, DF-030 · UXW-001, UXW-004, UXW-007.

**D-F01 recepita:** incarico = record distinto, tenant-scoped, collegato a proprietario e immobile. N incarichi nel tempo sullo stesso immobile. Ciclo: tipologia, conferimento, durata, esclusiva, provvigione, scadenza, stato, rinnovo/proroga, revoca, documenti, firme, storico.

Immobile resta scheda/annuncio/completezza. `property.status` ≠ stato incarico. Opportunità D-129 può generare bozza incarico, non lo sostituisce.

**C1-INT-01**
1. Entità incarico (collection dedicata, in `tenant_guard`).
2. UI elenco/scheda incarichi + storico sull’immobile e sul proprietario.
3. `create-mandate` crea bozza incarico, non finge mandato firmato.
4. Modulistica legge l’incarico; PDF ≠ firma valida.
5. Fascicolo tipo `mandato` collegato all’incarico.
6. Fonte unica anagrafica proprietario (DF-018); preferenze ricerca non sul venditore (DF-005).
7. Completezza immobile allineata (con C2/C4, D-F15): completezza contestuale a tipologia e destinazione; distinta da pubblicabilità, stato commerciale e stato canale.

**Non fare:** campi incarico solo su `properties`.

**Accettazione:** secondo incarico nel tempo sullo stesso immobile; condizioni distinte; PDF e Fascicolo puntano all’incarico giusto; B non vede incarichi di A; testi UXW approvati.

**P1 · L**

---

### Cantiere 2 — Ciclo commerciale

**Rilievi:** DF-001…011, DF-013…015, DF-031…040 · UXW-002, UXW-003, UXW-005.

**D-F02:** accettazione binario A. **D-F11:** visita interna e MLS, UX coerente. **D-F03:** no cleanup. **D-F13** provenienza. **D-F14** ruoli/stato/priorità. **D-F15** completezza immobile nel desk.

**C2-INT-01 Continuità desk (P1)**
1. Semantica Match unica visibile; tre percorsi oggi distinti (DF-006/007). Causa end-to-end ancora da dimostrare in implementazione, senza nuovo dogfood esplorativo: si verifica la chiusura del rilievo già visto.
2. Match operativo: criteri, provenienza, prossima azione (DF-008/009).
3. Deal apribile dal contesto; se manca un requisito, errore esplicito (DF-036, causa HYPOTHESIS). Deal interno senza MLS (DF-039). UI D-F04: Trattative/Trattativa; stati Aperta, Proposta preparata, Conclusa, Persa (DF-037/038).
4. Cronologia e prossime azioni su cliente, richiesta, immobile, visita, Deal (DF-004/010/037).
5. Visita: appuntamento, conferma/rifiuto, partecipanti, promemoria, esito, note, link trattativa, storico. Attività todo non basta (DF-031/033).
6. Collaborazioni: next action comprensibile; mini-dossier non promesso se non dimostrato (DF-034/035).
7. Completezza vs stato pubblicato vs badge foto (DF-013/014/015), secondo le quattro dimensioni D-F15. Completezza contestuale a tipologia e destinazione (D-F15-R1). DF-014 causa HYPOTHESIS.
8. Duplicati: analisi fixture, UI distinguibile (DF-001/019/040).
9. Provenienza cliente D-F13 (DF-003): catalogo approvato; dettaglio e agente acquisitore separati; provenienza originaria distinta dall’ultimo canale; modificabile solo manualmente dall’agente (D-F13-R2). Record staging `manual` senza provenienza nota → Non specificata, pulizia operativa senza codice dedicato (D-F13-R1), non eseguita ora.
10. Anagrafica D-F14 (DF-002/005/009): ruoli multipli; stato relazione; priorità Alta/Normale/Bassa; Match score non usato come priorità agente; temperature Caldo/Tiepido/Freddo/Rovente eliminate (D-F14-R1).

**Accettazione:** match richiesta = lista di quella richiesta; Deal si apre; visita con esito e trattativa; cronologia visibile; nessun token tecnico; fixture non cancellati; UI senza `manual`; nessuna temperatura; priorità agente distinta dal punteggio Match; immobile non mostrato come “pubblicato completo” se manca completezza o canale.

**P1 · L** · ranking avanzato P2

---

### Cantiere 3 — Esperienza utente

**Rilievi:** tutti gli UXW; DF-012, DF-016, DF-017, DF-019, DF-021, DF-028, DF-032; Avvio; nav.

C3 non assorbe i difetti funzionali di C2. Custodisce IA, gerarchia, procedure, linguaggio.

**C3-INT-01**
1. Nav Mandati → Opportunità mandato; voce Incarichi sul modello D-F01.
2. Titoli schermata umani (UXW-001): niente “Bancone” / “Modifica cliente” come unica identità.
3. Liste e form immobili a sezioni (DF-012/016/017) — procedura, non restyling P2.
4. Onboarding non bloccante (D-F09 APPROVATA).
5. Lessico UI Trattative/Trattativa e stati Aperta / Proposta preparata / Conclusa / Persa (D-F04 APPROVATA).
6. Non nascondere moduli.
7. O-P08 = P3.
8. Applicare in UI i vocabolari D-F13–D-F16 sulle schermate toccate, con tabella UXW.

**Accettazione:** un agente trova incarico, opportunità, visita, trattativa; ogni schermata toccata ha tabella UXW approvata.

**P1 linguaggio quotidiano · M** · grafica estesa P2

---

### Cantiere 4 — Pubblicazione e strumenti

**Rilievi:** DF-020…026, DF-041…052 · UXW-004, UXW-006, UXW-007.

**C4-INT-01** Publishing onesto: feed ≠ pubblicazione diretta; D-F08 portali non disponibili finché mancano accordi, credenziali, integrazione e test verificati; requisiti comuni OMNIA più requisiti specifici per canale (D-F15-R2, DF-042/043/047). Mostrare motivazioni di non pubblicabilità ed errori. Stati canale: Non pubblicato, In attesa, Pubblicato, Errore, Disattivato.
**C4-INT-02** D-F06 APPROVATA: wallet-credit gate visure OpenAPI **P1**; errori, rimborsi, traccia (DF-024). Sandbox fino a nuova autorizzazione Founder per il live. Live = gate operativo.
**C4-INT-03** D-F07 APPROVATA: upload manuale APE mantenuto; integrazione API come obiettivo. UI non dice API live.
**C4-INT-04** D-F05 APPROVATA: direzione OpenAPI eSignature FEA con OTP, subordinata a verifiche e attivazione contrattuale. Finché quelle condizioni non sono chiuse, la UI non presenta la firma come operativa (DF-030). Archivio modulistica da verificare (DF-050 HYPOTHESIS). Catalogo: verificare i 7 template, non ampliare (DF-049).
**C4-INT-05** Fascicolo: dossier professionale e stati documenti (DF-021); valutazione con limiti (DF-022); checklist D-F16 / D-F16-R1 (DF-023): obblighi di legge verificati / pratica-servizio / checklist interna; presente ≠ verificato; applicabilità, fornitore, stato verifica. HAL Fascicolo con conferma/costo (DF-025); VS copy per l’agente (DF-048); DF-020 verifica conteggio, non riapre GTM-13.
**C4-INT-08 HAL Legal — requisito strategico APPROVATO (DF-052, UXW-008)**
1. Conoscenza giuridico-immobiliare ampia, aggiornata e documentata: compravendita e locazione; urbanistica ed edilizia; catasto; condominio; fiscalità immobiliare; privacy e antiriciclaggio; documentazione e adempimenti immobiliari.
2. Fonti ufficiali e autorevoli; riferimenti normativi puntuali; data e ambito territoriale; validità temporale e aggiornamento.
3. Distinguere legge, interpretazione e buona pratica; spiegazione operativa per l’agente; incertezza dichiarata; escalation a professionista.
4. Non inventare obblighi né presentare informazioni non verificate come certe.
**Dipendenze:** progettazione e verifica delle fonti ancora da svolgere; D-F16-R1 per non confondere obblighi e checklist; D-F12 per escalation care. Nessuna reindicizzazione ora.
**Accettazione futura:** risposta con fonte, data, ambito, limite; incertezza visibile; nessun obbligo inventato. DF-052 resta OPEN finché non c’è evidenza.
**Stati:** requisito APPROVATO · progettazione e verifica fonti DA SVOLGERE · implementazione NON AVVIATA.
**C4-INT-07** Stato immobile D-F15 in lista/scheda/publishing: completezza, pubblicabilità, stato commerciale (Bozza, Disponibile, Prenotato, Venduto, Affittato, Ritirato), stato per canale. Non è un cantiere nuovo: è lo stesso intervento di C2 punto 7 e C4-INT-01.
**C4-INT-06** DF-026 URL/ambiente: verificare, non è Production commerciale.
**P2:** import (DF-041), sito (DF-046), MLS metriche (DF-044/045), Mutui (DF-051). HAL Legal non è più solo P2 di honesty: è requisito strategico approvato; implementazione dopo verifica fonti.

**P1:** honesty + gate visure D-F06 + APE upload D-F07 + portali D-F08 · **M**

---

### Cantiere 5 — Amministrazione e Customer Care

**Rilievi:** DF-053…060 · UXW-008, UXW-009.

**C5-INT-01 Customer Care minimo (D-F12, P1)**
Canale accessibile; HAL fondato; richiesta registrata; escalation umana; Super Admin gestisce e traccia. Estendere OPS, non rifarlo (DF-059). HAL operativo con azioni = P3 (DF-060). O-P04 serve alla fondatezza, non chiude il care da solo.

**C5-INT-02** Riconciliazione UI piani/crediti (DF-056) senza riaprire GTM-06C né O-P03.
**P2:** ruoli visibili (DF-054, non riaprire O-P06), cestino/GDPR (DF-055), impostazioni (DF-057), Guida HAL (DF-053).

**Accettazione C5 P1:** apri richiesta → HAL con fonte o limite → ticket registrato → umano/SA con traccia. Tenant isolato.

**M**

---

## 4. Matrice DF/UXW → intervento (sintesi)

Dettaglio riga per riga: `OMNIA_DOGFOOD_TRACEABILITY_MATRIX.md`.

| Intervento | DF / UXW | P |
|---|---|---|
| C1-INT-01 | DF-005, 018, 027–029 | P1 |
| C2-INT-01 | DF-002–011, 013–015, 031–039 · D-F13, D-F14, D-F15 | P1 |
| C2-INT-02 | DF-001, 019, 040 | P1 analisi / no cleanup |
| C3-INT-01 + UXW | UXW-001–009, DF-012, 016, 017, 028, 032 | P1 lessico desk |
| C4-INT-02 | DF-024 | P1 |
| C4 honesty | DF-026, 030, 042, 047, 048 · D-F15 | P1 |
| C4 verify | DF-020–023, 025, 043, 050 · D-F16 | P1/P2 |
| C4 Fascicolo | DF-021 | P2 grafica / P1 chiarezza stati |
| C4 P2 | DF-041, 044–046, 049, 051 | P2 |
| C4-INT-08 HAL Legal | DF-052 · UXW-008 | Requisito strategico approvato; fonti DA SVOLGERE; impl. NON AVVIATA |
| C5-INT-01 | DF-058–060, 053 | P1 care / P3 HAL azioni |
| C5 UI | DF-054–057 | P2 (056 verifica P1 se blocca fiducia crediti) |
| Non riaprire | GTM/O-P chiusi; O-P08 | — |

Nessun DF/UXW senza destinazione.

---

## 5. Priorità e dipendenze

```
D-F01 … D-F16 approvate (implementazione ancora NON AVVIATA, salvo D-F10 documentale già applicata)
        ↓
C1 incarico
C2 continuità + visite + provenienza + ruoli/priorità + completezza
C4 gate visure + stati immobile/canale + checklist documenti
C4 HAL Legal: prima verifica fonti, poi implementazione
C5 Customer Care
        ↓
C3 + UXW su ogni schermata toccata (in parallelo ai cantieri, non dopo-pensiero)
C4 honesty publishing / APE / firma
        ↓
Accettazione mirata sui DF già visti, binario A, staging
```

**P1:** incarico; Match; Deal; visite; completezza e stati D-F15; provenienza D-F13; ruoli/priorità D-F14; checklist D-F16; gate visure; care; promesse oneste; UXW desk.
**P2:** import, sito, MLS metriche, mutui, cestino, settings, attivazione eSignature D-F05 dopo verifiche/contratto, API APE D-F07. HAL Legal: requisito strategico approvato; corpus dopo verifica fonti.
**P3:** O-P08, portali major finché D-F08 non è soddisfatta, HAL azioni, Academy.
**HOLD:** Production, Stripe Live, DR, O-P03, cleanup fixture.

---

## 6. Sequenza

| Blocco | Cosa | Codice? |
|---|---|---|
| **B0** | Documenti allineati. D-F01…D-F16 e residui R* approvati/risolti. HAL Legal requisito approvato; fonti DA SVOLGERE. Push SoT non eseguito. | No |
| **B1** | C1 incarico D-F01 + gate visure | Solo con auth implementazione |
| **B2** | C2 continuità, visite D-F11, Trattativa D-F04, Match, D-F13, D-F14, completezza D-F15 | Idem |
| **B3** | C5 Customer Care D-F12 | Idem |
| **B4** | C3 + UXW + D-F04 lessico + D-F09 onboarding non bloccante | Idem |
| **B5** | C4 D-F05/06/07/08 + D-F15 canali + D-F16 checklist + HAL Legal dopo verifica fonti | Idem |
| **B6** | Accettazione mirata DF, staging, binario A | Verifica |

UXW non è un blocco finale: entra in B1–B5 su ogni UI toccata.

Implementazione **non** autorizzata da questo piano.

---

## 7. Test e accettazione

Gate PAM S∧C∧R∧A∧F su **staging**. Non ripetere T0–T8. Verificare chiusura dei DF già osservati.

Minimo pre-GTM: incarico distinto e storico; Match coerente; Deal apribile; visita con esito; cronologia; completezza distinta da pubblicazione e contestuale a tipologia/destinazione; provenienza catalogata; ruoli/stato/priorità separati dal Match; nessuna temperatura; checklist documenti a tre categorie verificate; visura gated; care minimo; HAL Legal senza obblighi inventati; testi UXW; APE/firma/portali senza promesse false; tenant spot. Verifica su staging, prodotto pensato per produzione.

Non dichiarare gestionale completo, Production, firma legale, APE automatico, Idealista.

---

## 8. Decisioni

Vedi `OMNIA_FOUNDER_DECISIONS_REGISTER.md`.
D-F01…D-F16 approvate. Residui D-F13–D-F16 APPROVATI / RISOLTI. HAL Legal: requisito strategico APPROVATO; fonti DA SVOLGERE; implementazione NON AVVIATA. D-F10: correzione PAM già applicata; push SoT non eseguito.

---

## 9. Impegno relativo

| Cantiere | Impegno |
|---|---|
| 1 Core / incarichi | L |
| 2 Ciclo commerciale | L |
| 3 UX + UXW | M |
| 4 Pubblicazione / strumenti | M |
| 5 Admin / care | M |

Nessuna stima temporale.

---

## 10. STOP

Nessun codice. Nessun DB. Nessuna modifica a `memory/`. Nessun commit/push/deploy.

Canonico: `docs/pre-gtm/OMNIA_MASTER_CORRECTION_PLAN.md`
