# OMNIA — Piano operativo unico pre-GTM

**Data:** 22-Dic-2026 · Europe/Rome
**Tipo:** documentazione operativa · nessuna implementazione · nessun codice/DB/config/PAM · nessun commit/push/deploy
**Ruolo Cursor:** auditor (D-175). Questo documento **non** autorizza codice.
**Fonti canoniche lette integralmente:**
- `docs/pre-gtm/OMNIA_MASTER_CORRECTION_PLAN.md`
- `docs/pre-gtm/OMNIA_DOGFOOD_FINDINGS_REGISTER.md`
- `docs/pre-gtm/OMNIA_FOUNDER_DECISIONS_REGISTER.md`
- `docs/pre-gtm/OMNIA_DOGFOOD_TRACEABILITY_MATRIX.md`

**SoT consultate, non modificate:** `memory/PRODUCT_ACCEPTANCE_MATRIX.md` · `memory/OMNIA_LOCAL_OPEN_ISSUES.md` · `memory/DECISIONS.md` · `memory/RUOLI_GOVERNANCE_AGENT.md`

**Canonico di lavoro pre-GTM:** questo file. I quattro registri consolidati **non** sono stati modificati in questo passaggio.

**Regola produzione-first:** ogni modifica applicativa OMNIA va progettata per il prodotto e l’ambiente cliente Production. Staging serve esclusivamente a verificare. Nessun workaround specifico per staging. Nessun servizio Live, nessuna operazione su Production, nessun contatto fornitori in questo passaggio.

**Stato:** piano proposto. L’ordine dei cantieri va valutato da Founder/ChatGPT. Implementazione solo dopo `OMNIA — AUTORIZZAZIONE ESPLICITA ALL'IMPLEMENTAZIONE` per cantiere.

---

## 0. Sintesi dello stato di partenza

OMNIA ha i moduli di un gestionale. Non è ancora usabile come sistema operativo di agenzia per l’intera giornata.

| Area | Stato di partenza | Cosa non si può dichiarare |
|---|---|---|
| Codice journey PAM J1–J9 | Codice presente; dogfood schermate eseguito su Staging | Certificazione journey; Production; GTM |
| Dogfood Founder+ChatGPT | 60 DF + 9 UXW persistiti; tutti OPEN | Nessun DF/UXW RESOLVED |
| Decisioni D-F01…D-F16 | APPROVATE; residui D-F13–D-F16 APPROVATI / RISOLTI | Implementazione NON AVVIATA, salvo D-F10 documentale già applicata |
| HAL Legal | Requisito strategico APPROVATO | Fonti DA SVOLGERE; implementazione NON AVVIATA |
| Customer Care | D-F12 requisito pre-GTM | Ticket / escalation / coda SA assenti |
| Incarico | D-F01 record distinto | Oggi immobile + `seller_client_id`; Mandati = acquisizione D-129 |
| Tenant / invite / wallet API | Chiusure GTM-04E, O-P06, GTM-06C da conservare | Non dimostrano UX desk né riconciliazione UI crediti |
| VS generate/delivery | GTM-10B→13 chiusi | Copy tecnico DF-048 e conteggio DF-020 restano OPEN |
| Ambiente | Venue dogfood = Staging; Production HOLD | Label Railway `production` ≠ commerciale (DF-026) |
| SoT D-F* | Non migrate in `memory/DECISIONS.md` | Push/commit SoT non eseguito; non è D-F10 |

**Vincoli di metodo già chiusi, da non riaprire:**
- D-F02: accettazione su binario A mono-agenzia; non ripetere T0–T8; non chiedere di riaprire schermate già viste.
- D-F03: nessuna pulizia automatica fixture 05B/08B.
- Non riaprire GTM-04E, 05B/08B API, 06C, 10B→13, O-P06, GTM-13/S-10/O-P07 senza nuove evidenze.
- O-P08 resta cosmetico non bloccante.
- O-P03 backfill ledger: HOLD.
- Production, Stripe Live, DR: HOLD.
- Nessuna reindicizzazione HAL in questo passaggio documentale. O-P04 resta OPEN in SoT.

**Obiettivo operativo:** un’agenzia lavora l’intera giornata in OMNIA sul binario A, con promesse oneste, care minimo e testi da agente. Staging verifica. Il prodotto è pensato per Production.

---

## 1. Distinzione GTM / prodotto commerciale completo / post-GTM

Tre classi, da non mescolare.

### 1.1 Blocchi necessari per il GTM

Senza questi blocchi OMNIA non è dichiarabile pronto al GTM. L’implementazione resta comunque subordinata ad autorizzazione Founder per cantiere.

1. Incarico come record distinto, storico, documenti collegati (D-F01).
2. Ciclo commerciale quotidiano: Match coerente, Deal apribile, visita con esito, cronologia (D-F04, D-F11).
3. Anagrafica: provenienza catalogata, ruoli / stato relazione / priorità, nessuna temperatura (D-F13, D-F14).
4. Immobile: completezza distinta da pubblicabilità e stato canale (D-F15).
5. Documenti: checklist a tre categorie, presente ≠ verificato (D-F16).
6. Gate economico visure: nessuna chiamata provider senza debito crediti (D-F06). Sandbox, non live.
7. Promesse oneste: APE upload dichiarato; firma non presentata come operativa; portali non disponibili senza accordi (D-F05, D-F07, D-F08).
8. Customer Care minimo funzionante (D-F12): canale, HAL fondato, ticket, escalation umana, Super Admin.
9. HAL Legal in pre-GTM come **onestà e non-invenzione**: nessuna risposta presentata come certa senza fonte, data, ambito e limite; escalation. Il corpus completo è distinto (vedi 1.2 e §12).
10. UXW e linguaggio quotidiano sulle schermate toccate.
11. Fiducia commerciale visibile: saldi/crediti/piani comprensibili se la discrepanza UI resta osservabile (DF-056). Non riaprire GTM-06C. Non eseguire O-P03.
12. Fixture non cancellati, ma non presentati come contenuto commerciale (D-F03, DF-019).

### 1.2 Funzionalità necessarie al prodotto commerciale completo

Necessarie per vendere OMNIA come gestionale completo, non tutte obbligatorie per dichiarare il GTM se il Founder accetta il perimetro onesto di 1.1.

- Attivazione firma OpenAPI eSignature FEA+OTP, dopo verifiche tecniche, legali e contratto (D-F05).
- Visure live, dopo autorizzazione Founder distinta (D-F06).
- Integrazione API APE (D-F07). Upload manuale resta il percorso attuale.
- HAL Legal corpus ampio, aggiornato e documentato, dopo progettazione e verifica fonti.
- HAL Guida allineata al manuale; reindex solo se autorizzato e necessario (O-P04 / DF-053).
- Import robusto (DF-041).
- MLS: metriche, visibilità, revoca (DF-044/045) oltre l’honesty di canale.
- Sito agenzia / SEO / sync (DF-046).
- Mutui: fonti, data, natura indicativa (DF-051).
- Modulistica: verifica dei 7 template e archivio (DF-049/050), senza ampliare il catalogo prima.
- Cestino/GDPR, ruoli visibili, impostazioni avanzate (DF-054/055/057).
- Monitoraggio consumi, costi e limiti API/crediti per servizio, oltre il gate minimo.

### 1.3 Miglioramenti differibili dopo il GTM

- Portali major e integrazioni pubblicitarie finché D-F08 non è soddisfatta con accordi, credenziali, integrazione e test verificati.
- HAL operativo con azioni complesse (DF-060 P3).
- Customer Success avanzato.
- Grafica estesa; O-P08.
- Caroselli social automatici.
- Reindex HAL avanzato se non necessario al pilot.
- Ranking Match avanzato.
- Academy.
- Production, Stripe Live, DR: solo con autorizzazione specifica. Restano HOLD.

---

## 2. Cantieri e perimetro

I cinque cantieri del Master Plan restano l’unica struttura. Nessun sesto cantiere. Nessun prompt isolato per singolo DF.

UXW-001…009 sono **trasversali obbligatori**. Cantiere 3 è il custode del lessico. C1/C2/C4/C5 non chiudono una schermata con testi da sviluppatore.

### Cantiere 1 — Core gestionale

**Perimetro:** incarico distinto, proprietario, opportunità vs incarico vs PDF, honesty firma in uscita documenti.
**DF principali:** DF-005, DF-018, DF-027, DF-028, DF-029, DF-030.
**UXW:** UXW-001, UXW-004, UXW-007.
**Decisioni:** D-F01, D-F05 (honesty), D-F14 (preferenze per ruolo), D-F15 (completezza allineata).
**Non fare:** campi incarico solo su `properties`.
**Pacchetti:** EP-01.

### Cantiere 2 — Ciclo commerciale

**Perimetro:** anagrafica, Match, richieste, completezza desk, attività, visite, Deal, cronologia, fixture distinguibili.
**DF principali:** DF-001…011, DF-013…015, DF-019, DF-031…040.
**UXW:** UXW-002, UXW-003, UXW-005.
**Decisioni:** D-F02, D-F03, D-F04, D-F11, D-F13/R1/R2, D-F14/R1, D-F15/R1.
**Pacchetti:** EP-02, EP-03, EP-04, EP-05, EP-14.

### Cantiere 3 — Esperienza utente

**Perimetro:** navigazione, identità schermate, form a sezioni, onboarding non bloccante, lessico. Non assorbe i difetti funzionali di C2.
**DF principali:** DF-012, DF-016, DF-017, DF-019, DF-028, DF-032.
**UXW:** tutti.
**Decisioni:** D-F04, D-F09, D-F13–D-F16 sui testi.
**Pacchetti:** EP-11. O-P08 = P3, fuori perimetro GTM.

### Cantiere 4 — Pubblicazione e strumenti

**Perimetro:** stati immobile/canale, publishing onesto, visure, APE, firma, Fascicolo, VS copy, HAL Legal, monitoraggio consumi.
**DF principali:** DF-020…026, DF-030, DF-041…052.
**UXW:** UXW-004, UXW-006, UXW-007, UXW-008.
**Decisioni:** D-F05, D-F06, D-F07, D-F08, D-F15/R2, D-F16/R1, HAL Legal.
**Pacchetti:** EP-06, EP-07, EP-08, EP-09, EP-13.

### Cantiere 5 — Amministrazione e Customer Care

**Perimetro:** care minimo, OPS esteso, HAL Guida/fondatezza, piani/crediti UI, ruoli, cestino, impostazioni.
**DF principali:** DF-053…060.
**UXW:** UXW-008, UXW-009.
**Decisioni:** D-F12.
**Pacchetti:** EP-10, EP-12.

---

## 3. Pacchetti eseguibili

Ogni pacchetto è un intervento organico. I DF elencati restano OPEN finché non c’è evidenza di correzione verificata su Staging, con prodotto progettato per Production.

Chiusura di un DF = correzione + verifica mirata sul rilievo già visto + tabella UXW se tocca UI + nessuna regressione sul perimetro. Un DF **non** si chiude per decisione approvata.

### EP-00 — Gate documentale e autorizzativo

**Classe:** precondizione. Nessun codice.
**Include:** valutazione di questo piano; ordine cantieri; autorizzazioni per cantiere; decisioni ancora aperte in §12.
**Risultato atteso:** Founder conferma sequenza e perimetro GTM.
**Accettazione:** esiste autorizzazione esplicita per il primo cantiere.
**Verifica:** nessuna implementazione avviata senza mandato.
**Chiusura:** piano accettato o corretto; cantieri non autorizzati restano fermi.

### EP-01 — Incarico distinto (C1-INT-01)

**Classe:** GTM.
**DF:** DF-005, DF-018, DF-027, DF-028, DF-029. DF-030 in honesty, attivazione firma in EP-07.
**UXW:** UXW-001, UXW-007.
**Dipendenze:** D-F01. Per PDF/Fascicolo: modello incarico prima della Modulistica. Nav Incarichi dipende da EP-11 in parallelo.
**Risultato atteso:** record incarico tenant-scoped, N incarichi nel tempo sullo stesso immobile, collegato a proprietario e immobile; ciclo tipologia, conferimento, durata, esclusiva, provvigione, scadenza, stato, rinnovo/proroga, revoca, documenti, firme, storico. `create-mandate` crea bozza, non finge mandato firmato. PDF legge l’incarico. Fonte unica anagrafica proprietario. Preferenze ricerca non sul venditore.
**Accettazione:** secondo incarico sullo stesso immobile con condizioni distinte; PDF e Fascicolo puntano all’incarico giusto; B non vede incarichi di A; tre oggetti distinti: opportunità / incarico / PDF.
**Verifica:** tenant A/B spot; storico visibile; PAM gate S∧C∧R∧A∧F sul flusso incarico, su Staging.
**Chiusura:** DF-027/028/029/018/005 verificati sul comportamento, non solo sul codice. DF-030 si chiude solo se la UI non promette firma legale.

### EP-02 — Anagrafica CRM (D-F13 / D-F14)

**Classe:** GTM.
**DF:** DF-002, DF-003, DF-004, DF-005, DF-009.
**UXW:** UXW-002.
**Dipendenze:** vocabolari già approvati. EP-01 per preferenze seller collegate all’incarico.
**Risultato atteso:** ruoli multipli; stato relazione; priorità Alta/Normale/Bassa; Match score distinto; temperature eliminate; catalogo provenienza; dettaglio e agente acquisitore separati; provenienza originaria distinta dall’ultimo canale e modificabile solo a mano; scheda persona consultabile, non solo “Modifica cliente”.
**D-F13-R1:** record staging `manual` senza provenienza nota → Non specificata. Pulizia **operativa**, nessun codice dedicato, solo con autorizzazione Founder distinta. Non è un intervento software.
**Accettazione:** UI senza `manual` grezzo; nessuna temperatura; agente distingue ruolo, stato, priorità; originaria non cambia da sola al cambio canale.
**Verifica:** lista e scheda clienti; UXW-002.
**Chiusura:** DF-002/003/004/009 verificati. DF-005 chiuso insieme a EP-01.

### EP-03 — Match e richieste

**Classe:** GTM.
**DF:** DF-006, DF-007, DF-008, DF-009, DF-011.
**UXW:** UXW-003.
**Dipendenze:** nessuna sul modello incarico. Causa end-to-end DF-007 ancora HYPOTHESIS: si verifica in implementazione, senza nuovo dogfood esplorativo.
**Risultato atteso:** una semantica Match visibile; tre percorsi oggi distinti allineati o dichiarati; criteri, provenienza, agente, prossima azione; lessico italiano.
**Accettazione:** stessa richiesta: conteggio dettaglio = lista aperta; agente capisce perché l’immobile è proposto; punteggio Match distinto dalla priorità agente.
**Verifica:** `/app/matches`, dettaglio richiesta, pill clienti. Non ripetere T0–T8.
**Chiusura:** DF-006/007/008/011 verificati. DF-009 chiuso con EP-02.

### EP-04 — Visite, attività, Deal, cronologia

**Classe:** GTM.
**DF:** DF-010, DF-031, DF-032, DF-033, DF-034, DF-035, DF-036, DF-037, DF-038, DF-039.
**UXW:** UXW-005.
**Dipendenze:** D-F04 stati già approvati. D-F11: backend visita interna e MLS possono restare due. DF-036 causa HYPOTHESIS. DF-035 VERIFY sezioni vuote.
**Risultato atteso:** visita con appuntamento, conferma/rifiuto, partecipanti, promemoria, esito, note, link trattativa, storico. Deal interno senza MLS. UI Trattative/Trattativa; stati Aperta, Proposta preparata, Conclusa, Persa. Nessun token tecnico. Cronologia su cliente, richiesta, immobile, visita, Deal. Mini-dossier non promesso se non dimostrato.
**Accettazione:** Deal si apre quando immobile e cliente ci sono, con errore esplicito se manca un requisito; binario A apre Deal proprio; visita ha esito e trattativa.
**Verifica:** flusso visita → Deal; attività; collaborazioni. Non unificare i backend per obbligo.
**Chiusura:** DF elencati verificati. DF-032 lessico con EP-11.

### EP-05 — Completezza e stati immobile (D-F15)

**Classe:** GTM.
**DF:** DF-013, DF-014, DF-015, DF-017. DF-043/047 in EP-08.
**UXW:** UXW-004.
**Dipendenze:** D-F15-R1 completezza per tipologia e destinazione. DF-014 causa HYPOTHESIS. Allineamento con EP-01/EP-08.
**Risultato atteso:** quattro dimensioni separate: completezza scheda; pubblicabilità; stato commerciale (Bozza, Disponibile, Prenotato, Venduto, Affittato, Ritirato); stato pubblicazione per canale (Non pubblicato, In attesa, Pubblicato, Errore, Disattivato). Badge foto coerente. Superficie mancante visibile. Form distingue minimi / pubblicazione / consigliati / riservati.
**Accettazione:** immobile non mostrato come “pubblicato completo” se manca completezza o canale; motivazioni visibili.
**Verifica:** lista, scheda, form. Property A: badge coerente con foto reali.
**Chiusura:** DF-013/014/015/017 verificati.

### EP-06 — Fascicolo e checklist documentale (D-F16)

**Classe:** GTM per chiarezza stati e checklist; grafica Fascicolo = prodotto completo se non blocca la lettura.
**DF:** DF-021, DF-022, DF-023, DF-025. DF-020 VERIFY senza riaprire GTM-13.
**UXW:** UXW-004.
**Dipendenze:** D-F16-R1. HAL Legal e D-F16 non devono confondere obblighi e checklist. DF-025 VERIFY al click, senza generate non autorizzate.
**Risultato atteso:** documenti in tre categorie: obblighi di legge verificati; pratica/servizio; checklist interna. Presente ≠ verificato. Applicabilità, fornitore, stato verifica. Valutazione con metodo, data, limiti. HAL Fascicolo con scopo, costo, fonti, conferma. Originali distinti dai render VS.
**Accettazione:** la checklist non dice “obbligatorio” a tutto; stima non presentata come certezza; nessun uso HAL opaco.
**Verifica:** Fascicolo; conteggio VS scheda vs Fascicolo solo come controllo DF-020, non riapertura GTM-13.
**Chiusura:** DF-021 stati, DF-022, DF-023, DF-025 verificati. DF-020 chiuso solo dopo verifica conteggio. Grafica dossier può restare residuo accettato se Founder lo firma.

### EP-07 — Servizi a consumo: visure, APE, firma, monitoraggio

**Classe:** GTM per gate visure e honesty APE/firma; attivazioni live/API/contratto = prodotto completo o gate Founder.
**DF:** DF-023 (APE in checklist), DF-024, DF-030, DF-049, DF-050, DF-056 (consumo crediti).
**UXW:** UXW-007, UXW-009.
**Dipendenze:** D-F05, D-F06, D-F07. Wallet API GTM-06C non si riapre.
**Risultato atteso GTM:**
- Visure: wallet-credit gate prima della chiamata OpenAPI; errori, rimborsi, traccia. Sandbox. UI non presenta il live come attivo senza autorizzazione.
- APE: upload manuale mantenuto e dichiarato. API = obiettivo, non live.
- Firma: mock/demo dichiarato. Direzione OpenAPI eSignature FEA+OTP già approvata. Finché verifiche tecniche, legali e contratto non sono chiusi, la UI non presenta la firma come operativa.
- Monitoraggio minimo: ogni servizio a consumo mostra se è disponibile, simulato o non attivo; costo in crediti se applicabile; nessun addebito opaco.

**Risultato atteso prodotto completo:** attivazione firma dopo gate; visure live dopo auth Founder; API APE dopo conferma fornitore; monitoraggio consumi/costi/limiti per OpenAPI, AI e altri provider usati.
**Non inventare** requisiti, SLA, mapping o contratti fornitore. Distinguere VERIFICATO da DA CONFERMARE (§7).
**Accettazione GTM:** no crediti → no chiamata visure; UI APE/firma/portali senza promesse false; documento generato ritrovabile o gap dichiarato (DF-050 HYPOTHESIS). Catalogo 7 template verificato, non ampliato.
**Verifica:** sandbox only; nessuna chiamata live; nessun contatto fornitore in questo piano.
**Chiusura:** DF-024 chiuso sul gate. DF-030 chiuso sull’honesty, non sull’attivazione. DF-049/050 possono chiudersi dopo verifica. Attivazioni live restano gate operativi.

### EP-08 — Publishing onesto e canali (D-F08 / D-F15-R2)

**Classe:** GTM per honesty; integrazioni portale = post-GTM finché D-F08 non è soddisfatta.
**DF:** DF-026, DF-042, DF-043, DF-047. DF-044/045/046 = prodotto completo / P2.
**UXW:** UXW-006.
**Dipendenze:** EP-05 stati. Requisiti canale effettivi ancora VERIFY: non inventarli.
**Risultato atteso GTM:** feed ≠ pubblicazione diretta; portale non disponibile senza accordi, credenziali, integrazione e test verificati; requisiti comuni OMNIA più requisiti per canale; stato per canale; motivazioni di non pubblicabilità ed errori; canali ImmobilCloud / sito / MLS / portali distinguibili. URL pubblici non confondono staging e commerciale (DF-026 HYPOTHESIS finché URL non letti in verifica autorizzata).
**Accettazione:** Idealista/Immobiliare e altri major non presentati come attivi; agente capisce dove va l’annuncio e chi lo vede.
**Verifica:** schermata publishing; copy canali. Nessun contratto portale avviato da Cursor.
**Chiusura:** DF-042/043/047/026 verificati sull’honesty. Integrazione reale resta fuori GTM.

### EP-09 — HAL Legal

**Classe:** requisito strategico approvato. Pre-GTM obbligatorio = honesty, limiti, escalation, nessun obbligo inventato. Corpus completo = dopo fonti, classificazione GTM vs prodotto completo **da confermare Founder** (§12).
**DF:** DF-052. **UXW:** UXW-008.
**Dipendenze:** progettazione e verifica fonti DA SVOLGERE; D-F16-R1; D-F12 per escalation care. Nessuna reindicizzazione ora.
**Aree:** compravendita e locazione; urbanistica ed edilizia; catasto; condominio; fiscalità immobiliare; privacy e antiriciclaggio; documentazione e adempimenti immobiliari.
**Requisiti qualitativi:** fonti ufficiali e autorevoli; riferimenti normativi puntuali; data e ambito territoriale; validità temporale e aggiornamento; distinzione legge / interpretazione / buona pratica; spiegazione operativa per l’agente; incertezza dichiarata; escalation a professionista.
**Risultato atteso onestà pre-GTM:** se il corpus non è ancora verificato, HAL Legal dichiara il limite e non inventa. Fonti visibili o assenza di fonte dichiarata.
**Risultato atteso corpus:** risposta con fonte, data, ambito, limite; nessun obbligo inventato.
**Accettazione:** DF-052 non si chiude senza evidenza su Staging.
**Verifica:** campione domande; PDF; privacy/conservazione. Nessun servizio esterno attivato in questo passaggio.
**Chiusura onestà:** UI e risposte non presentano incertezza come certezza. **Chiusura corpus:** solo dopo fonti verificate e implementazione autorizzata.

### EP-10 — Customer Care minimo (D-F12)

**Classe:** GTM. Non è intervento cosmetico.
**DF:** DF-053, DF-058, DF-059, DF-060 (pre-GTM = fondatezza + limiti + umano; azioni autonome = P3).
**UXW:** UXW-008.
**Dipendenze:** HAL fondato sulla documentazione. O-P04 reindex è OPEN in SoT e **non** va eseguito senza autorizzazione. Estendere OPS, non rifarlo.
**Risultato atteso:** canale accessibile; HAL con fonte o limite; richiesta registrata con stato e storico; escalation umana; Super Admin gestisce e traccia. Tenant isolato.
**Accettazione:** apri richiesta → HAL con fonte o limite → ticket registrato → umano/SA con traccia.
**Verifica:** flusso care su Staging; SA non confonde OPS attivazioni con coda assistenza.
**Chiusura:** DF-058/059 verificati. DF-053 chiuso solo se le risposte care sono allineate al manuale, oppure residuo accettato se reindex non autorizzato e il limite è dichiarato. DF-060 resta OPEN sulla parte P3.

### EP-11 — UX quotidiana e UXW

**Classe:** GTM per linguaggio e procedure delle schermate toccate. Grafica estesa = differibile.
**DF:** DF-012, DF-016, DF-017, DF-019, DF-028, DF-032.
**UXW:** UXW-001…009.
**Dipendenze:** entra in ogni pacchetto UI, non è un blocco finale. D-F09 onboarding non bloccante.
**Risultato atteso:** agente trova incarico, opportunità, visita, trattativa; titoli umani; form a sezioni; fixture non scambiati per contenuto commerciale; tabella UXW per ogni schermata toccata.
**Accettazione:** nessun token inglese/snake_case in UI sulle schermate toccate; vocabolari D-F04/D-F13–D-F16 applicati; nessuna sostituzione automatica.
**Verifica:** tabella testo attuale / proposto / contesto / motivo / approvazione / componente.
**Chiusura:** UXW restano OPEN finché le schermate relative non sono verificate. Un UXW si chiude per gruppo di schermate, non per singola parola.

### EP-12 — Amministrazione e fiducia crediti

**Classe:** DF-056 = GTM se la UI crediti resta fuorviante; resto P2 / prodotto completo.
**DF:** DF-054, DF-055, DF-056, DF-057.
**UXW:** UXW-009.
**Dipendenze:** non riaprire O-P06 né GTM-06C. Non eseguire O-P03.
**Risultato atteso GTM:** saldi, piano, crediti inclusi/acquistati, soglie comprensibili e coerenti con il wallet già chiuso in API. Causa 18 vs 0 ancora HYPOTHESIS: verifica mirata, non nuovo dogfood.
**Risultato atteso prodotto completo:** ruoli/permessi visibili; cestino/GDPR; impostazioni senza promesse vuote.
**Accettazione:** agente e admin capiscono saldo e piano. Restore dichiarato = restore reale, in fase P2.
**Verifica:** UI billing su Staging; nessuna mutazione Production.
**Chiusura:** DF-056 dopo riconciliazione UI. DF-054/055/057 possono restare P2 con firma Founder.

### EP-13 — Differibili prodotto / post-GTM

**Classe:** prodotto completo o post-GTM, salvo honesty già coperta in EP-07/EP-08.
**DF:** DF-041, DF-044, DF-045, DF-046, DF-048, DF-051.
**UXW:** UXW-006, UXW-007.
**Risultato atteso:** import con limiti onesti; metriche MLS spiegate; visibilità/revoca chiare; sito senza promesse DNS/SSL non verificate; VS copy da agente, costi, originale/render; mutui indicativi con fonte e data.
**Accettazione:** nessuna promessa non verificata.
**Chiusura:** dopo GTM, salvo Founder che anticipi un DF perché blocca una demo commerciale.

### EP-14 — Fixture e analisi D-F03

**Classe:** GTM per distinguibilità UI; cleanup vietato.
**DF:** DF-001, DF-019, DF-040.
**Dipendenze:** D-F03.
**Risultato atteso:** natura e relazioni dei fixture 05B/08B identificate; UI distingue origine/id/data; nessuna cancellazione o merge.
**Accettazione:** due record omonimi distinguibili; Deal duplicati documentati, non cancellati.
**Verifica:** sola lettura dati + eventuale copy UI.
**Chiusura:** DF-001/019/040 verificati senza cleanup.

### EP-15 — Accettazione pre-GTM

**Classe:** verifica, non nuovo dogfood esplorativo.
**Risultato atteso:** chiusura mirata dei DF già visti, binario A, Staging, prodotto Production-first.
**Accettazione:** gate PAM S∧C∧R∧A∧F sui flussi toccati; nessun DF dichiarato RESOLVED senza evidenza.
**Verifica:** non ripetere T0–T8. Non certificare Production.
**Chiusura:** Founder firma readiness o elenca residui accettati.

---

## 4. Priorità e sequenza proposta

Sequenza **proposta**, da valutare. Non è autorizzazione.

```
EP-00 valutazione piano e autorizzazioni
        ↓
parallelo possibile:
  EP-01 incarico
  EP-02 anagrafica
  EP-03 Match
  EP-07 gate visure + honesty APE/firma
  EP-09 progettazione fonti HAL Legal (documentale, no reindex)
        ↓
EP-04 visite / Deal / cronologia
EP-05 completezza e stati immobile
EP-06 Fascicolo e checklist
EP-14 fixture distinguibili
        ↓
EP-08 publishing honesty
EP-10 Customer Care
EP-12 riconciliazione UI crediti
EP-11 UXW su ogni schermata già toccata (in parallelo, non dopo)
        ↓
EP-09 implementazione HAL Legal solo dopo fonti verificate e auth
EP-15 accettazione mirata
        ↓
EP-13 e attivazioni fornitore = dopo GTM o con auth distinta
```

**Perché questo ordine**
- Incarico sblocca PDF, Fascicolo mandato e nav.
- Match e anagrafica non dipendono dall’incarico e possono partire in parallelo.
- Gate visure è P1 e indipendente dal modello incarico.
- Deal/visite dipendono da lessico D-F04 e da Match operativo.
- Completezza D-F15 precede publishing onesto.
- Customer Care dipende da un HAL che dichiara limiti; HAL Legal honesty dipende da care per l’escalation.
- UXW non aspetta la fine.

**Master Plan B1** accorpava incarico + gate visure. Questo piano li tiene nello stesso orizzonte GTM, ma come pacchetti distinti e parallelizzabili.

---

## 5. Dipendenze e blocchi

### 5.1 Dipendenze tecniche

| Da | A | Motivo |
|---|---|---|
| Record incarico EP-01 | PDF Modulistica, Fascicolo `mandato`, nav Incarichi | D-F01; oggi PDF scollegato |
| Vocabolario D-F14 | Preferenze scheda DF-005 | Ruoli governano i campi visibili |
| Semantica Match EP-03 | Cronologia richiesta DF-010 | Proposte e avanzamento |
| Stati D-F15 EP-05 | Publishing EP-08 | “Pubblicato” è per canale |
| Checklist D-F16 EP-06 | HAL Legal EP-09 | Non confondere obblighi e checklist |
| Gate crediti EP-07 | Qualsiasi chiamata visure | D-F06; oggi debito assente CODE-CONFIRMED |
| Wallet già chiuso GTM-06C | UI crediti EP-12 | Non riaprire il ledger; riconciliare la UI |
| OPS esistente | Care SA EP-10 | Estendere, non rifare |
| Knowledge HAL | Care e Guida | O-P04 OPEN; reindex solo con auth |
| Fonti HAL Legal | Implementazione corpus | Fonti DA SVOLGERE |

### 5.2 Dipendenze funzionali

- Binario A: Deal proprio senza collaborazione MLS.
- Visita interna e MLS: UX coerente, backend distinti ammessi.
- Onboarding non blocca il desk.
- Completezza immobile ≠ stato incarico ≠ stato pubblicazione.
- Provenienza originaria ≠ ultimo canale di interazione.

### 5.3 Dipendenze commerciali

- Nessuna visura, firma, APE API, portale o HAL a pagamento presentato come operativo senza stato reale.
- Crediti e piani devono essere comprensibili prima di una vendita.
- D-F08: portali e contratti pubblicitari sono attività Founder/commerciali, non implementazione Cursor.
- Stripe Live resta HOLD.

### 5.4 Dipendenze autorizzative

Vedi §9. Nessun cantiere parte senza mandato. Attivazioni live, Production, reindex, pulizia staging `manual`, migrazione SoT: autorizzazioni distinte.

### 5.5 Blocchi attuali

| Blocco | Effetto |
|---|---|
| Manca autorizzazione implementazione | Tutti gli EP-01…14 fermi |
| Fonti HAL Legal non progettate | Corpus non implementabile |
| D-F05 verifiche/contratto non chiusi | Firma non attivabile; honesty sì |
| D-F06 live non autorizzato | Solo sandbox |
| D-F08 accordi/credenziali/test assenti | Portali non disponibili |
| O-P04 reindex non autorizzato | Care/Guida possono dichiarare il limite; non si finge riallineamento |
| Production HOLD | Verifica solo Staging |
| D-F03 | Fixture intatti |

---

## 6. Fornitori, integrazioni e ciò che non è verificato

Regola: non inventare requisiti fornitore.

| Servizio | Già deciso / verificato nel perimetro canonico | Da confermare, non inventato qui | Pre-GTM | Dopo |
|---|---|---|---|---|
| OpenAPI visure | D-F06 gate crediti; sandbox fino ad auth live; flusso B2B oggi senza debito = CODE-CONFIRMED | Contratto, listino live, mapping campi, ambienti | Gate + honesty | Live solo con auth |
| OpenAPI eSignature | D-F05 FEA+OTP; mock attuale CODE-CONFIRMED | Verifiche tecniche, legali, contratto, OTP operativo | Honesty | Attivazione dopo gate |
| APE | D-F07 upload manuale mantenuto; API = obiettivo | Fornitore API, copertura, costi, errori | Upload dichiarato | API dopo conferma |
| Portali / advertising | D-F08 non disponibili senza accordi, credenziali, integrazione, test | Contratti, feed vs API, mapping, rifiuti | Honesty | Integrazione post accordi |
| HAL / Gemini / VS fal | VS generate chiuso nei perimetri GTM-10B→13 | Limiti, costi aggiornati, retention PDF Legal | Copy onesto; VS non si rigenera senza auth | Monitoraggio costi |
| Crediti / wallet | GTM-06C API chiuso | UI 18 vs 0 non riverificata | Riconciliazione UI se fuorviante | Monitoraggio avanzato |
| Stripe | Test già in perimetri precedenti; Live HOLD | — | Non toccare Live | Solo auth Founder |

Monitoraggio consumi, costi e limiti API: in GTM almeno honesty e gate sui servizi a consumo già noti. Dashboard completa e limiti fornitore = prodotto completo, dopo conferma dei dati reali. Nessun contatto fornitore in questo passaggio.

---

## 7. Customer Care e HAL Legal

Non sono coda cosmetica.

**Customer Care (D-F12, EP-10)** è requisito pre-GTM. Oggi: Guida HAL sì; ticket, stato, escalation, coda SA no. OPS ≠ care. Chiusura solo con flusso verificato.

**HAL Legal (EP-09)** è requisito strategico. Oggi: chat/PDF con disclaimer; fonti non visibili prima della risposta. Pre-GTM minimo: non inventare, dichiarare incertezza, mostrare fonte o limite, escalation. Corpus ampio: dopo fonti. Distinzione già approvata:
1. requisito strategico APPROVATO;
2. progettazione e verifica fonti DA SVOLGERE;
3. implementazione NON AVVIATA.

HAL Fascicolo (DF-025) e Guida (DF-053) restano distinti da Legal e da Care, ma condividono fondatezza e limiti.

---

## 8. UX/UI e revisione testi

Obbligatoria in ogni pacchetto UI. Non è restyling P2.

- C3 custodisce IA e lessico.
- Ogni schermata toccata consegna la tabella UXW.
- Vocabolari approvati obbligatori.
- Distinguere servizio disponibile / simulato / non attivo.
- Form immobili a sezioni = procedura quotidiana, non grafica differibile.
- Grafica estesa e O-P08 restano differibili.

---

## 9. Autorizzazioni Founder necessarie

Nessuna è concessa da questo documento.

| # | Autorizzazione | Serve per |
|---|---|---|
| A1 | Valutazione e ordine di questo piano | Partenza lavori |
| A2 | `OMNIA — AUTORIZZAZIONE ESPLICITA ALL'IMPLEMENTAZIONE` per singolo cantiere/pacchetto | Codice/DB/config |
| A3 | Pulizia operativa staging `manual` → Non specificata | D-F13-R1; nessun tool dedicato |
| A4 | Eventuale reindex HAL Knowledge (O-P04) | Care/Guida fondati, se il limite dichiarato non basta |
| A5 | Progettazione e verifica fonti HAL Legal | Prima dell’implementazione corpus |
| A6 | Implementazione corpus HAL Legal | Dopo A5 |
| A7 | Attivazione eSignature dopo verifiche e contratto | D-F05 gate operativo |
| A8 | Visure live | D-F06 gate operativo |
| A9 | Contatto fornitori / accordi portali | D-F08; fuori da Cursor in questo piano |
| A10 | API APE | D-F07 obiettivo |
| A11 | Migrazione D-F* in `memory/DECISIONS.md` e push SoT | Distinta da D-F10 |
| A12 | Deploy Staging di verifica | Dopo implementazione autorizzata |
| A13 | Production / Stripe Live / DR | HOLD |
| A14 | Firma readiness GTM o residui accettati | Chiusura EP-15 |
| A15 | Classificazione GTM di HAL Legal corpus e di DF-056 se ancora dubbia | §12 |

---

## 10. Criteri di accettazione complessivi e chiusura DF

Un pacchetto è chiuso solo se:
1. risultato atteso osservabile su Staging;
2. criteri del pacchetto soddisfatti;
3. DF/UXW collegati riverificati sul rilievo originale;
4. tabella UXW approvata se c’è UI;
5. nessuna promessa falsa;
6. tenant spot dove c’è dato d’agenzia;
7. evidenza registrata. Decisione approvata ≠ DF chiuso.

**Minimo pre-GTM (da Master Plan, invariato nel significato):** incarico distinto e storico; Match coerente; Deal apribile; visita con esito; cronologia; completezza distinta da pubblicazione e contestuale a tipologia/destinazione; provenienza catalogata; ruoli/stato/priorità separati dal Match; nessuna temperatura; checklist a tre categorie verificate; visura gated; care minimo; HAL Legal senza obblighi inventati; testi UXW; APE/firma/portali senza promesse false; tenant spot.

Non dichiarare: gestionale completo, Production, firma legale, APE automatico, Idealista, HAL Legal corpus, Customer Care, se manca evidenza.

Stati ammessi in chiusura Founder: implementato verificato · residuo accettato · fase successiva · non verificabile.

---

## 11. Copertura 60 DF e 9 UXW

Nessun rilievo è RESOLVED. Nessun rilievo è senza destinazione.

| ID | Pacchetto | Classe | Stato |
|---|---|---|---|
| DF-001 | EP-14 | GTM distinguibilità / no cleanup | OPEN |
| DF-002 | EP-02 | GTM | OPEN |
| DF-003 | EP-02 | GTM | OPEN |
| DF-004 | EP-02 | GTM | OPEN |
| DF-005 | EP-01 + EP-02 | GTM | OPEN |
| DF-006 | EP-03 | GTM | OPEN |
| DF-007 | EP-03 | GTM | OPEN |
| DF-008 | EP-03 | GTM | OPEN |
| DF-009 | EP-02 + EP-03 | GTM | OPEN |
| DF-010 | EP-04 | GTM | OPEN |
| DF-011 | EP-03 + EP-11 | GTM | OPEN |
| DF-012 | EP-11 | GTM procedura | OPEN |
| DF-013 | EP-05 | GTM | OPEN |
| DF-014 | EP-05 | GTM | OPEN |
| DF-015 | EP-05 | GTM | OPEN |
| DF-016 | EP-11 | GTM procedura | OPEN |
| DF-017 | EP-05 + EP-11 | GTM | OPEN |
| DF-018 | EP-01 | GTM | OPEN |
| DF-019 | EP-14 + EP-11 | GTM | OPEN |
| DF-020 | EP-06 VERIFY | GTM chiarezza asset; non riapre GTM-13 | OPEN |
| DF-021 | EP-06 | GTM stati; grafica differibile | OPEN |
| DF-022 | EP-06 | GTM honesty stima | OPEN |
| DF-023 | EP-06 + EP-07 | GTM | OPEN |
| DF-024 | EP-07 | GTM gate | OPEN |
| DF-025 | EP-06 | GTM honesty HAL Fascicolo | OPEN |
| DF-026 | EP-08 | GTM honesty ambiente | OPEN |
| DF-027 | EP-01 | GTM | OPEN |
| DF-028 | EP-01 + EP-11 | GTM | OPEN |
| DF-029 | EP-01 | GTM | OPEN |
| DF-030 | EP-07 | GTM honesty; attivazione dopo | OPEN |
| DF-031 | EP-04 | GTM | OPEN |
| DF-032 | EP-04 + EP-11 | GTM | OPEN |
| DF-033 | EP-04 | GTM | OPEN |
| DF-034 | EP-04 | GTM | OPEN |
| DF-035 | EP-04 VERIFY | GTM honesty | OPEN |
| DF-036 | EP-04 | GTM | OPEN |
| DF-037 | EP-04 | GTM | OPEN |
| DF-038 | EP-04 | GTM | OPEN |
| DF-039 | EP-04 | GTM | OPEN |
| DF-040 | EP-14 | GTM / no cleanup | OPEN |
| DF-041 | EP-13 | Prodotto completo | OPEN |
| DF-042 | EP-08 | GTM honesty; integrazione dopo | OPEN |
| DF-043 | EP-08 | GTM | OPEN |
| DF-044 | EP-13 | Prodotto completo | OPEN |
| DF-045 | EP-13 | Prodotto completo | OPEN |
| DF-046 | EP-13 | Prodotto completo | OPEN |
| DF-047 | EP-08 | GTM | OPEN |
| DF-048 | EP-13 | Honesty copy GTM se VS in demo; resto differibile | OPEN |
| DF-049 | EP-07 | Verifica catalogo; non ampliare | OPEN |
| DF-050 | EP-07 | Archivio; HYPOTHESIS | OPEN |
| DF-051 | EP-13 | Prodotto completo | OPEN |
| DF-052 | EP-09 | GTM honesty; corpus dopo fonti | OPEN |
| DF-053 | EP-10 | GTM fondatezza care/Guida | OPEN |
| DF-054 | EP-12 | Prodotto completo; non riaprire O-P06 | OPEN |
| DF-055 | EP-12 | Prodotto completo | OPEN |
| DF-056 | EP-12 | GTM se UI fuorviante | OPEN |
| DF-057 | EP-12 | Prodotto completo | OPEN |
| DF-058 | EP-10 | GTM | OPEN |
| DF-059 | EP-10 | GTM | OPEN |
| DF-060 | EP-10 | GTM fondatezza; azioni P3 | OPEN |
| UXW-001 | EP-11 + EP-01 | GTM | OPEN |
| UXW-002 | EP-02 + EP-11 | GTM | OPEN |
| UXW-003 | EP-03 + EP-11 | GTM | OPEN |
| UXW-004 | EP-05 + EP-06 + EP-11 | GTM | OPEN |
| UXW-005 | EP-04 + EP-11 | GTM | OPEN |
| UXW-006 | EP-08 + EP-11 | GTM honesty | OPEN |
| UXW-007 | EP-07 + EP-11 | GTM honesty | OPEN |
| UXW-008 | EP-09 + EP-10 + EP-11 | GTM | OPEN |
| UXW-009 | EP-12 + EP-11 | GTM crediti; resto P2 | OPEN |

**Copertura:** 60/60 DF · 9/9 UXW.
**Decisioni coperte:** D-F01…D-F16, residui R*, HAL Legal.
**Fuori DF ma vincolanti:** O-P03 HOLD · O-P04 OPEN · O-P08 P3 · Production HOLD.

---

## 12. Sovrapposizioni, contraddizioni, decisioni mancanti

I quattro registri canonici **non** sono stati modificati. Segnalazioni soltanto.

### 12.1 Sovrapposizioni accettate (un intervento, più ID)

- DF-006/007 Match.
- DF-002/005/009 ruoli-priorità.
- DF-013/014/015/017/043/047 stati immobile/canale.
- DF-027…030 incarico/PDF/firma.
- DF-031…039 visite/Deal.
- DF-021/023 documenti.
- DF-052/053/058–060 e UXW-008 HAL/care.
- DF-030 sta in C1 e C4: honesty unica in EP-07.
- DF-005 sta in C1 e C2: chiusura congiunta EP-01/EP-02.

### 12.2 Tensioni documentali, non decisioni nuove

1. **HAL Legal in priorità.** Findings/Master Plan P2 dicono implementazione dopo fonti. Accettazione Master Plan include “HAL Legal senza obblighi inventati” nel minimo pre-GTM. Questo piano separa honesty GTM e corpus successivo. Serve conferma Founder se il corpus completo è blocco GTM.
2. **DF-056.** Master Plan: P2, ma P1 se blocca fiducia crediti. Dogfood ha visto 18 vs wallet 0. Serve conferma se è blocco GTM.
3. **DF-048.** Copy VS tecnico è OPEN. VS generate è chiuso. Honesty copy in demo GTM vs differibile: da confermare se il pilot mostra VS.
4. **DF-021.** P1 chiarezza stati / P2 grafica. Già nel Master Plan. Non è contraddizione se si chiude a strati, con firma sul residuo grafico.
5. **O-P04 vs D-F12.** Care richiede HAL fondato. Reindex è OPEN e oggi non autorizzato. Serve decidere se il GTM accetta limite dichiarato o richiede reindex.
6. **Numerazione C4-INT.** Nel Master Plan C4-INT-08 compare prima di INT-07 e INT-06. Irrilevante per l’esecuzione; non corretto nei registri.
7. **Matrice §2.** Tabella decisioni non elenca D-F01, D-F02, D-F03, D-F11, D-F12; sono però in §1 e nei registri. Lacuna di tabella, non decisione mancante.
8. **D-F07.** Registro decisioni collega D-F07 a DF-023. APE compare anche in DF-043 come requisito di pubblicazione. Copertura operativa: EP-06 + EP-07 + EP-08.
9. **PAM.** Codice J1–J9 ✅ non equivale a journey certificato né a GTM. Resta vero.
10. **Sequenza Master Plan.** Diagramma §5 mette C1→C2→C4→C5; B1 accorpa incarico+visure; UXW in parallelo. Questo piano rende esplicito il parallelo.

### 12.3 Decisioni Founder ancora necessarie

Non sono residui D-F13–D-F16. Quelli sono chiusi.

1. Ordine di esecuzione dei cantieri.
2. HAL Legal: honesty pre-GTM sufficiente, oppure corpus completo obbligatorio prima del GTM.
3. DF-056: blocco GTM o residuo accettato.
4. Reindex HAL (O-P04) prima del GTM, oppure limite dichiarato.
5. DF-048: copy VS obbligatorio pre-GTM se il pilot mostra VS.
6. Quando autorizzare pulizia operativa D-F13-R1.
7. Quando migrare D-F* in SoT.

Nessun requisito fornitore nuovo è stato introdotto.

---

## 13. Roadmap complessiva e condizioni GTM

### Fase 0 — Ora
Piano consegnato. Nessuna implementazione. Founder/ChatGPT valutano.

### Fase 1 — GTM core
EP-01…EP-08, EP-10, EP-11, EP-12 (se DF-056 confermato GTM), EP-14, honesty EP-09. Solo con A2 per pacchetto.

### Fase 2 — Verifica
EP-15 su Staging, binario A, DF già visti. Production resta HOLD.

### Fase 3 — Prodotto commerciale completo
Firma attivata, visure live, API APE, corpus HAL Legal, import, MLS, sito, mutui, admin avanzata, monitoraggio costi/limiti. Ciascuna con auth propria.

### Fase 4 — Post-GTM
Portali dopo D-F08, HAL azioni, grafica, O-P08, DR, Stripe Live, Production.

**OMNIA è dichiarabile pronto al GTM solo se:**
1. tutti i blocchi §1.1 sono implementati verificati, oppure un residuo è accettato per iscritto dal Founder;
2. nessun DF/UXW GTM è spacciato per chiuso senza evidenza;
3. Customer Care minimo è verificato;
4. HAL Legal non inventa obblighi;
5. visure non chiamano il provider senza gate;
6. firma, APE API e portali non sono promessi come operativi;
7. UXW delle schermate quotidiane è verificato;
8. Staging ha verificato; Production non è stata usata come scorciatoia;
9. PAM journey non viene dichiarata certificata solo perché il codice esiste;
10. Founder firma la readiness.

Fino ad allora: **non pronto**.

---

## 14. STOP

Documento creato: `docs/pre-gtm/OMNIA_PRE_GTM_EXECUTION_PLAN.md`.

Non modificati: i quattro registri canonici, PAM, SoT, codice, DB, configurazioni.
Nessun commit, push, deploy, reindex, pulizia staging, contatto fornitori.

Attendere valutazione Founder/ChatGPT sull’ordine dei lavori. Implementazione solo con autorizzazione esplicita per cantiere.
