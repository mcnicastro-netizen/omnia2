# OMNIA — Registro decisioni Founder pre-GTM

**Data:** 22-Dic-2026 · Europe/Rome · chiusura residui D-F13–D-F16 e direzione HAL Legal
**Ambito:** documentazione pre-implementazione. **Non** è SoT `memory/DECISIONS.md`.
**Vincolo:** nessuna implementazione autorizzata da questo registro.
**Fonti:** dogfooding Founder+ChatGPT · Master Plan · matrice di tracciabilità · approvazioni Founder comunicate.

Le decisioni D-F* **non** sono ancora migrate in `memory/DECISIONS.md`. La migrazione SoT richiede autorizzazione Founder distinta.

Una decisione **APPROVATA** resta approvata anche se l’implementazione è **NON AVVIATA**. I DF/UXW collegati restano OPEN finché non c’è evidenza di correzione.

---

## Classificazione a tre stati

| ID | Decisione Founder | Recepimento documentale | Implementazione |
|---|---|---|---|
| D-F01 | APPROVATA | COMPLETO | NON AVVIATA |
| D-F02 | APPROVATA | COMPLETO | NON AVVIATA (vincolo di metodo; T0–T8 non si ripetono) |
| D-F03 | APPROVATA | COMPLETO | NON AVVIATA (nessun cleanup eseguito) |
| D-F04 | APPROVATA | COMPLETO | NON AVVIATA |
| D-F05 | APPROVATA | COMPLETO | NON AVVIATA |
| D-F06 | APPROVATA | COMPLETO | NON AVVIATA |
| D-F07 | APPROVATA | COMPLETO | NON AVVIATA |
| D-F08 | APPROVATA | COMPLETO | NON AVVIATA |
| D-F09 | APPROVATA | COMPLETO | NON AVVIATA |
| D-F10 | APPROVATA | COMPLETO sulla PAM SoT; push/commit SoT **non** eseguito | Non è implementazione prodotto. Correzione PAM **già applicata**. Consolidamento/push SoT ancora da eseguire, solo con autorizzazione. |
| D-F11 | APPROVATA | COMPLETO | NON AVVIATA |
| D-F12 | APPROVATA | COMPLETO | NON AVVIATA |
| D-F13 | APPROVATA | COMPLETO | NON AVVIATA |
| D-F14 | APPROVATA | COMPLETO | NON AVVIATA |
| D-F15 | APPROVATA | COMPLETO | NON AVVIATA |
| D-F16 | APPROVATA | COMPLETO | NON AVVIATA |
| D-F13-R1 | APPROVATA / RISOLTA | COMPLETO | NON AVVIATA (pulizia operativa staging non eseguita in questo passaggio) |
| D-F13-R2 | APPROVATA / RISOLTA | COMPLETO | NON AVVIATA |
| D-F14-R1 | APPROVATA / RISOLTA | COMPLETO | NON AVVIATA |
| D-F15-R1 | APPROVATA / RISOLTA | COMPLETO | NON AVVIATA |
| D-F15-R2 | APPROVATA / RISOLTA | COMPLETO | NON AVVIATA |
| D-F16-R1 | APPROVATA / RISOLTA | COMPLETO | NON AVVIATA |
| HAL Legal direzione strategica | APPROVATA | COMPLETO come requisito | NON AVVIATA. Progettazione e verifica fonti ancora da svolgere. Nessuna reindicizzazione. |

Nessuna D-F di questo registro è NON APPROVATA. Residui D-F13–D-F16 chiusi come decisioni. DF/UXW restano OPEN.

---

## Decisioni recepite

| ID | Stato | Testo recepito | Effetto sul piano | DF / UXW |
|---|---|---|---|---|
| **D-F01** | **APPROVATA** | L'incarico è un **record distinto** collegato a proprietario e immobile. Supporta più incarichi nel tempo sullo stesso immobile, condizioni, esclusiva, provvigione, durata, stato, documenti, firme, rinnovi, proroghe e storico. | Cantiere 1: **non** implementare l'opzione “campi su properties”. Collection/record incarico tenant-scoped. | DF-027–029 · UXW-001, UXW-007 |
| **D-F02** | **CHIUSA** | Primo percorso operativo = binario A mono-agenzia. Non ripetere T0–T8. | Accettazione su binario A. Binario B MLS resta capacità prodotto. | Metodo; nessun DF chiuso |
| **D-F03** | **NESSUNA PULIZIA AUTOMATICA** | Prima identificare natura e relazioni dei fixture 05B/08B. Nessuna cancellazione o merge senza autorizzazione. | C2: analisi e UI distinguibile; cleanup vietato. | DF-001, DF-019, DF-040 |
| **D-F04** | **APPROVATA** | Denominazione italiana Trattative/Trattativa. Stati già approvati: Aperta, Proposta preparata, Conclusa, Persa. | C2/C3/UXW-005. API `deals` può restare invariata. I DF restano OPEN. Non è residuo da decidere. | DF-036–039 · UXW-005 |
| **D-F05** | **APPROVATA** | Direzione OpenAPI eSignature FEA con OTP, subordinata alle verifiche e all'attivazione contrattuale. | C4. FEA con OTP è già approvata. Verifiche tecniche, legali e contratto sono prerequisiti di attivazione, non una nuova decisione. Finché non sono chiusi, la firma non si presenta come operativa. DF-030 resta OPEN. | DF-030 · UXW-007 |
| **D-F06** | **APPROVATA** | Wallet-credit gate per visure OpenAPI. Sandbox fino a nuova autorizzazione Founder per il live. | C4-INT-02 P1. Nessuna chiamata provider senza gate crediti. Live = gate operativo, non decisione mancante. DF-024 resta OPEN. | DF-024 |
| **D-F07** | **APPROVATA** | Upload manuale APE mantenuto; integrazione API come obiettivo. | C4. Upload = percorso attuale mantenuto. API APE = obiettivo, non dichiarata live. | DF-023 (APE in checklist) |
| **D-F08** | **APPROVATA** | Portali non disponibili finché non esistono accordi, credenziali, integrazione e test verificati. | C4/UXW-006. Non presentare un portale come disponibile senza quelle condizioni. DF-042 resta OPEN. | DF-042 · UXW-006 |
| **D-F09** | **APPROVATA** | Onboarding non bloccante. | C3. L’Avvio non blocca il desk. | UXW-001 |
| **D-F10** | **APPROVATA** | Correzione PAM: dogfooding su Staging; Production HOLD. | Attività documentale già applicata su `memory/PRODUCT_ACCEPTANCE_MATRIX.md`. Non è “Push SoT”. Push/commit restano attività separate, non eseguite. | Nessun DF |
| **D-F11** | **APPROVATA** | Visita interna e visita MLS possono mantenere backend distinti, ma offrono esperienza coerente: appuntamento, conferma/rifiuto, partecipanti, promemoria, esito, note, collegamento alla trattativa e storico. | Cantiere 2: non dichiarare “visita = solo Attività”. Non unificare i backend per obbligo. | DF-031, DF-033 · UXW-005 |
| **D-F12** | **REQUISITO PRE-GTM** | Customer Care minimo: canale accessibile; HAL fondato sulla documentazione; registrazione richieste; escalation umana; Super Admin per gestione, stato e tracciabilità. | Cantiere 5 P1. **Non** considerato implementato. | DF-053, DF-058–060 · UXW-008 |
| **D-F13** | **APPROVATA** | Catalogo provenienza cliente: Portale immobiliare, Sito agenzia, ImmobilCloud, Social network, Referral, Acquisizione diretta, Campagna pubblicitaria, Importazione, Altro. Dettaglio provenienza/campagna e agente acquisitore sono campi separati. Conservare la provenienza originaria, distinta dall'ultimo canale di interazione. | C2 anagrafica + C3/UXW-002. Cambia comportamento e testi: UI non mostra `manual`. I DF restano OPEN finché non c’è evidenza di implementazione. | DF-003 · UXW-002 |
| **D-F13-R1** | **APPROVATA / RISOLTA** | Record staging con `manual` senza provenienza nota → **Non specificata**. Pulizia operativa, nessun codice dedicato. | Non eseguita in questo passaggio. Nessuno strumento software dedicato. DF-003 resta OPEN. | DF-003 |
| **D-F13-R2** | **APPROVATA / RISOLTA** | Provenienza originaria modificabile manualmente dall'agente, mai modificata automaticamente dal cambio di canale. | C2. DF-003 resta OPEN. | DF-003 |
| **D-F14** | **APPROVATA** | Ruoli multipli: Acquirente, Venditore/Proprietario, Locatore, Conduttore, Investitore, Altro. Stato relazione: Nuovo, Da contattare, Contattato, Qualificato, Attivo, In trattativa, Cliente acquisito, Non interessato, Archiviato. Priorità agente: Alta, Normale, Bassa. Separare priorità, stato relazione e punteggio automatico Match. | C2 + C3/UXW-002/003. Cambia vocabolario e modello visibile. La priorità agente usa Alta/Normale/Bassa. Match score resta un indicatore distinto. | DF-002, DF-005, DF-009 · UXW-002, UXW-003 |
| **D-F14-R1** | **APPROVATA / RISOLTA** | Eliminazione delle temperature Caldo/Tiepido/Freddo/Rovente. | C2/C3/UXW-002. DF-002/009 restano OPEN. | DF-002, DF-009 · UXW-002 |
| **D-F15** | **APPROVATA** | Separare quattro dimensioni immobile: (1) completezza della scheda; (2) pubblicabilità e relativi requisiti; (3) stato commerciale: Bozza, Disponibile, Prenotato, Venduto, Affittato, Ritirato; (4) stato pubblicazione per singolo canale: Non pubblicato, In attesa, Pubblicato, Errore, Disattivato. Mostrare le motivazioni di non pubblicabilità e degli errori di pubblicazione. | C2 completezza + C4 publishing + C3 form. “Pubblicato” non può più mescolare le quattro dimensioni. | DF-013–015, DF-017, DF-043, DF-047 · UXW-004, UXW-006 |
| **D-F15-R1** | **APPROVATA / RISOLTA** | Completezza contestuale alla tipologia e destinazione dell'immobile. | C2/C3. DF-015 resta OPEN. | DF-015 · UXW-004 |
| **D-F15-R2** | **APPROVATA / RISOLTA** | Requisiti comuni OMNIA più requisiti specifici per canale. | C4. DF-043 resta OPEN. | DF-043 · UXW-006 |
| **D-F16** | **APPROVATA** | Checklist documentale in tre categorie: (1) obbligatorio per legge, con riferimento normativo e condizioni applicabili; (2) richiesto per la specifica pratica o servizio; (3) checklist interna dell'agenzia. Distinguere documento presente da documento verificato; indicare applicabilità, soggetto che deve fornirlo e stato di verifica. | C4 Fascicolo. Non presentare ogni elemento come universalmente obbligatorio. | DF-021, DF-023 · UXW-004 |
| **D-F16-R1** | **APPROVATA / RISOLTA** | Classificazione documentale in obblighi di legge verificati, documenti richiesti per pratica/servizio e checklist interna. | C4. Non inventare obblighi. DF-023 resta OPEN. | DF-021, DF-023 · UXW-004 |

D-F04–D-F16 approvate **non** chiudono i DF collegati e **non** autorizzano codice.

---

## Attività separate, non decisioni di prodotto

| Attività | Stato | Nota |
|---|---|---|
| Push / commit / migrazione D-F* in `memory/DECISIONS.md` | NON ESEGUITA | Fuori prodotto. Non è il contenuto di D-F10. |
| Residui D-F13–D-F16 | APPROVATI / RISOLTI | Non restano da decidere. Implementazione o pulizia operativa ancora non eseguite. |
| Attivazione eSignature D-F05 | GATE OPERATIVO | Verifiche tecniche, legali e contratto. Non è decisione mancante. |
| Attivazione live visure D-F06 | GATE OPERATIVO | Sandbox fino a nuova autorizzazione Founder per il live. Non è decisione mancante. |
| HAL Legal progettazione fonti | DA SVOLGERE | Dopo approvazione del requisito strategico. Nessuna reindicizzazione ora. |
| Pulizia staging `manual` → Non specificata | NON ESEGUITA | Operativa, senza codice dedicato. Vietata in questo passaggio. |

---

## Residui D-F13–D-F16

Nessun residuo D-F13–D-F16 resta da decidere. Tutti APPROVATI / RISOLTI come decisioni. I DF collegati restano OPEN.

## Direzione strategica HAL Legal

**Stato:** requisito strategico **APPROVATO**. Progettazione e verifica delle fonti **DA SVOLGERE**. Implementazione **NON AVVIATA**. Nessuna reindicizzazione in questo passaggio.

Conoscenza giuridico-immobiliare ampia, aggiornata e documentata sulle aree: compravendita e locazione; urbanistica ed edilizia; catasto; condominio; fiscalità immobiliare; privacy e antiriciclaggio; documentazione e adempimenti immobiliari.

Requisiti qualitativi: fonti ufficiali e autorevoli; riferimenti normativi puntuali; data e ambito territoriale; validità temporale e aggiornamento; distinzione tra legge, interpretazione e buona pratica; spiegazione operativa per l'agente; dichiarazione esplicita dell'incertezza; escalation a professionista quando necessaria.

HAL Legal non deve inventare obblighi o presentare informazioni non verificate come certe.

## Non sono residui da decidere

| Voce | Classificazione corretta |
|---|---|
| Stati Trattativa | Già approvati in D-F04: Aperta, Proposta preparata, Conclusa, Persa |
| FEA con OTP | Già approvata in D-F05. Verifiche tecniche, legali e contratto = prerequisiti di attivazione |
| Ambiente visure | Già regola: sandbox fino a nuova autorizzazione Founder per il live. Attivazione live = gate operativo |
| Residui D-F13–D-F16 | APPROVATI / RISOLTI |

---

## Esclusioni Founder (invariate)

- Non ripetere T0–T8.
- Non ripulire automaticamente fixture 05B/08B.
- Ogni modifica applicativa OMNIA è progettata per il prodotto destinato alla produzione. Staging è ambiente di verifica, non destinazione architetturale. La pulizia dei dati di prova è operativa e non genera strumenti software dedicati.
- Nessuna reindicizzazione HAL in questo passaggio.
- Non riaprire GTM-04E, 05B/08B API, 06C, 10B→13, O-P06, GTM-13 senza nuove evidenze.
- Non trasformare ogni anomalia in un prompt separato.
- Production / Stripe Live / DR restano HOLD.
- PAM SoT `memory/PRODUCT_ACCEPTANCE_MATRIX.md`: venue dogfood = Staging; Production HOLD; dogfood schermate ≠ certificazione journey. Correzione D-F10 già applicata. Questo passaggio **non** modifica la PAM.
- `docs/pre-gtm/PAM_DOGFOOD_VENUE_CORRECTION.md` è nota storica della correzione già applicata.

---

## STOP

Nessun codice. Nessuna nuova modifica SoT in questo passaggio.
