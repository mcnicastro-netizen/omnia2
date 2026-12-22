# OMNIA_DOGFOOD_FINDINGS_REGISTER

## Registro completo delle osservazioni, anomalie e decisioni pre-GTM

**Data di consolidamento:** 22 dicembre 2026
**Persistito in repository:** 22 dicembre 2026 · `docs/pre-gtm/` · **non** è SoT `memory/`
**Ambiente osservato:** Frontend Staging OMNIA, tenant GTM04AB Agency A, dati di test.
**Origine delle osservazioni:** dogfooding svolto dal Founder insieme a ChatGPT.
**Stato:** registro di lavoro permanente. Nessuna implementazione è autorizzata da questo documento.
**Nota di completezza:** consolidamento ricostruito dalla memoria disponibile; non è garantita la riproduzione parola per parola di ogni nota precedente. Numerazione stabile `DF-001`…`DF-060` e `UXW-001`…`UXW-009`. Il precedente D-01–D-60 non è disponibile come documento completo nel repository e **non** viene ricostruito.

Collegamenti:
- Piano: `docs/pre-gtm/OMNIA_MASTER_CORRECTION_PLAN.md`
- Decisioni: `docs/pre-gtm/OMNIA_FOUNDER_DECISIONS_REGISTER.md`
- Tracciabilità: `docs/pre-gtm/OMNIA_DOGFOOD_TRACEABILITY_MATRIX.md`
- Nota storica PAM: `docs/pre-gtm/PAM_DOGFOOD_VENUE_CORRECTION.md` — D-F10 già applicata
- PAM SoT già corretta: venue Staging, Production HOLD. Questo registro non la modifica.

---

## 1. Scopo e regole del registro

Questo documento trasferisce le evidenze raccolte durante il dogfooding, comprese osservazioni funzionali, incongruenze, problemi di navigazione, testi da rivedere e decisioni di prodotto.

Cursor non ha partecipato direttamente a questo dogfooding e non può considerare automaticamente verificate le osservazioni attraverso il solo codice.

Ogni rilievo è classificato come:

- **UI-OBS:** osservato direttamente dal Founder nell'interfaccia.
- **CODE-CONFIRMED:** verificato nel codice, nelle API o nei test.
- **HYPOTHESIS:** possibile problema, causa ancora da dimostrare.
- **FOUNDER-DECISION:** decisione esplicita del Founder.
- **RESOLVED:** corretto nel codice e verificato con evidenza.
- **OPEN:** ancora da risolvere.

Non trasformare automaticamente un'osservazione UI in un difetto backend. Non eliminare un'anomalia perché il codice sembra corretto: deve essere verificato anche il comportamento effettivo.

### Regole operative

1. Non ripetere il dogfooding T0–T8 già svolto.
2. Non chiedere al Founder di riaprire schermate già esaminate.
3. Non cancellare o modificare i fixture 05B/08B senza autorizzazione.
4. Non riaprire attività già chiuse in SoT senza nuove evidenze.
5. Raggruppare le anomalie in interventi organici, evitando un prompt per ogni rilievo.
6. Conservare il collegamento tra osservazione originale, correzione, test e risultato.
7. Tutti i testi visibili devono essere valutati anche sotto il profilo della comprensibilità per un agente immobiliare.
8. Le modifiche devono rispettare il modello commerciale e la visione di OMNIA come sistema operativo immobiliare.

---

## 2. Registro delle osservazioni

### A. Clienti, proprietari e anagrafiche

#### DF-001 — Duplicati apparenti nelle anagrafiche
**Fonte:** UI-OBS · **Stato:** OPEN
Nella lista Clienti compaiono due record GTM05B Buyer Alpha. Sono stati osservati anche due Seller Alpha. Le email e i collegamenti alle richieste indicano che potrebbero appartenere a due fixture distinti (05B e 08B).
**Problema:** l'utente vede persone apparentemente identiche e non comprende se siano duplicati reali.
**Da fare:** verificare identità, email, agenzia, relazioni e origine dei record. Non effettuare merge o cancellazioni automatiche.

#### DF-002 — Classificazione e stato dei clienti
**Fonte:** UI-OBS · **Stato:** OPEN
La schermata mostra categorie e stati come Acquirente, Venditore/Proprietario, Rovente e altri indicatori di priorità.
**Problema:** non è sempre chiara la differenza tra tipologia della persona, stato della relazione commerciale e livello di interesse.
**Da fare:** definire un vocabolario coerente e spiegare gli indicatori con informazioni utili all'azione dell'agente.
**Decisione Founder D-F14: APPROVATA.** Ruoli multipli; stato relazione; priorità agente Alta/Normale/Bassa; separare priorità, stato relazione e punteggio Match. **D-F14-R1 APPROVATA / RISOLTA:** eliminare Caldo/Tiepido/Freddo/Rovente. Il rilievo resta OPEN fino a evidenza di implementazione.

#### DF-003 — Origine del cliente
**Fonte:** UI-OBS · **Stato:** OPEN
L'origine appare come `manual`.
**Problema:** inglesismo tecnico e campo non sufficientemente strutturato.
**Da fare:** valutare un catalogo di provenienza (portale, sito agenzia, referral, acquisizione diretta, social, importazione, altro) con eventuale dettaglio.
**Decisione Founder D-F13: APPROVATA.** Catalogo: Portale immobiliare, Sito agenzia, ImmobilCloud, Social network, Referral, Acquisizione diretta, Campagna pubblicitaria, Importazione, Altro. Dettaglio provenienza/campagna e agente acquisitore separati. Conservare provenienza originaria, distinta dall’ultimo canale di interazione. **D-F13-R1 APPROVATA / RISOLTA:** staging `manual` senza provenienza nota → Non specificata, pulizia operativa senza codice dedicato, non eseguita ora. **D-F13-R2 APPROVATA / RISOLTA:** provenienza originaria modificabile manualmente dall’agente, mai in automatico al cambio canale. Il rilievo resta OPEN.

#### DF-004 — Scheda cliente troppo orientata alla modifica
**Fonte:** UI-OBS · **Stato:** OPEN
La scheda cliente si presenta come “Modifica cliente” e combina anagrafica, preferenze, richieste e altre informazioni.
**Problema:** manca una distinzione immediata tra consultazione e modifica e tra persona e attività commerciale.
**Da fare:** organizzare la scheda intorno alla persona, alle sue richieste, agli immobili collegati, alle attività e alla cronologia.

#### DF-005 — Preferenze di ricerca presenti anche nei profili venditore
**Fonte:** UI-OBS · **Stato:** OPEN
La scheda Seller Alpha mostra un blocco completo di preferenze di ricerca simile a quello di un acquirente.
**Problema:** non è chiaro se sia una funzionalità prevista, un dato ereditato o un problema di fixture/modello.
**Da fare:** verificare la semantica dei campi e la loro visibilità in base al ruolo commerciale della persona.
**Collegamento D-F14:** i ruoli approvati governano cosa mostrare in scheda. DF-005 resta OPEN.

### B. Richieste e Match

#### DF-006 — Richiesta specifica senza risultati, Match generale con risultati
**Fonte:** UI-OBS · **Stato:** OPEN
Il dettaglio della richiesta Buyer Alpha 05B mostra “Nessun match sopra soglia”. La pagina Match generale mostra invece risultati per Buyer Alpha e per gli immobili 05B.

#### DF-007 — Conteggi Match incoerenti
**Fonte:** UI-OBS + CODE-CONFIRMED PARZIALE · **Stato:** OPEN
Conteggi differenti: Match generale `/app/matches`; Match nel dettaglio della richiesta; pill/indicatore Match nella lista Clienti. La ricognizione tecnica ha individuato tre percorsi di conteggio, ma la causa della divergenza deve essere verificata end-to-end.
**Da fare:** definire un'unica semantica del Match, verificare filtri, soglie, cache, ambito agenzia/MLS e aggiornamento dei dati.

#### DF-008 — Match non sufficientemente operativo
**Fonte:** UI-OBS · **Stato:** OPEN
La schermata mostra abbinamenti e punteggi, ma non offre una spiegazione sufficiente del motivo per cui l'immobile è proposto.
**Da fare:** mostrare criteri soddisfatti e non soddisfatti, motivazione del punteggio, compatibilità, provenienza dell'immobile, agente responsabile e prossima azione consigliata.

#### DF-009 — Etichette di priorità poco comprensibili
**Fonte:** UI-OBS · **Stato:** OPEN
Etichette come “ROVENTE”, punteggi 100/100 e 94/100 e messaggi come “Chiama oggi”.
**Problema:** non è chiaro come siano calcolati né quale azione concreta debba intraprendere l'agente.
**Da fare:** rendere comprensibili criteri, soglie e suggerimenti; evitare etichette che sembrano valutazioni arbitrarie.
**Decisione Founder D-F14: APPROVATA.** La priorità agente è Alta/Normale/Bassa e non coincide con il punteggio Match. **D-F14-R1 APPROVATA / RISOLTA:** eliminare temperature Caldo/Tiepido/Freddo/Rovente. Il rilievo resta OPEN.

#### DF-010 — Richiesta priva di cronologia commerciale
**Fonte:** UI-OBS · **Stato:** OPEN
Nel dettaglio delle richieste non è risultata visibile una storia completa di contatti, immobili proposti, risposte del cliente e avanzamento.
**Da fare:** collegare richiesta, Match, attività, visite, trattative ed esiti in una cronologia consultabile.

#### DF-011 — Terminologia delle richieste
**Fonte:** UI-OBS · **Stato:** OPEN
Osservati “Brief”, “Richiesta”, “Interesse immobile”, “Auto-match”, “Tolleranze Match” e “Qualità minima”.
**Problema:** sovrapposizione di termini tecnici e commerciali.
**Da fare:** definire una terminologia italiana coerente e spiegare i parametri senza gergo da sviluppatori.

### C. Immobili e Fascicolo

#### DF-012 — Lista immobili e gerarchia visiva
**Fonte:** UI-OBS · **Stato:** OPEN
La pagina “Bancone Immobili” presenta informazioni frammentate e gerarchia visiva debole.
**Da fare:** riprogettare la consultazione delle schede, le informazioni principali, i filtri e le azioni quotidiane.

#### DF-013 — Stato Pubblicato incoerente con la completezza
**Fonte:** UI-OBS · **Stato:** OPEN
Alcuni immobili appaiono come “Pubblicato” pur presentando dati mancanti, nessuna fotografia o segnalazioni di incompletezza.
**Da fare:** distinguere stato commerciale, stato di pubblicazione per ciascun canale e completezza dei dati.
**Decisione Founder D-F15: APPROVATA.** Quattro dimensioni: completezza scheda; pubblicabilità e requisiti; stato commerciale (Bozza, Disponibile, Prenotato, Venduto, Affittato, Ritirato); stato pubblicazione per canale (Non pubblicato, In attesa, Pubblicato, Errore, Disattivato). Mostrare motivazioni di non pubblicabilità ed errori. Il rilievo resta OPEN.

#### DF-014 — Badge fotografici contraddittori
**Fonte:** UI-OBS · **Stato:** OPEN
GTM04AB Property A mostra tre foto ma anche il messaggio “Senza foto”.
**Da fare:** verificare conteggio, tipo e validità degli asset e correggere la logica dei badge.

#### DF-015 — Completezza immobile
**Fonte:** UI-OBS · **Stato:** OPEN
La lista segnala alcune mancanze, ma non sempre evidenzia dati fondamentali, come la superficie mancante di GTM04AB Property A.
**Da fare:** definire una regola unica per completezza, obbligatorietà e pubblicabilità, coerente tra lista, scheda e canali.
**Decisione Founder D-F15: APPROVATA.** Completezza e pubblicabilità sono dimensioni distinte. **D-F15-R1 APPROVATA / RISOLTA:** completezza contestuale alla tipologia e destinazione dell’immobile. Il rilievo resta OPEN.

#### DF-016 — Scheda immobile troppo lunga e monolitica
**Fonte:** UI-OBS · **Stato:** OPEN
La scheda di modifica contiene dati generali, caratteristiche, impianti, media, pubblicazione, condivisione e dati del proprietario.
**Da fare:** organizzare in sezioni funzionali, rendere chiara la progressione e ridurre il sovraccarico cognitivo.

#### DF-017 — Form Nuovo immobile
**Fonte:** UI-OBS · **Stato:** OPEN
Il form è molto esteso e presenta campi obbligatori, caratteristiche, media, visibilità, canali e dati del proprietario.
**Da fare:** distinguere dati minimi, dati necessari alla pubblicazione, dati consigliati e dati riservati. Rendere più chiara la procedura di inserimento.
**Collegamento D-F15:** il form deve rendere visibili completezza e pubblicabilità come dimensioni diverse. DF-017 resta OPEN.

#### DF-018 — Proprietario e immobile
**Fonte:** UI-OBS · **Stato:** OPEN
I dati del proprietario compaiono in una sezione separata e possono duplicare informazioni già presenti nella scheda cliente.
**Da fare:** chiarire il collegamento con l'anagrafica e garantire un'unica fonte dei dati personali.

#### DF-019 — Testi tecnici e contenuti di fixture
**Fonte:** UI-OBS · **Stato:** OPEN
Nelle schede compaiono testi sintetici di test, come `synthetic gtm04ab property for isolation smoke` e `gtm08b listing collegato a incarico venditore`.
**Da fare:** impedire che dati di fixture o descrizioni tecniche siano scambiati per contenuti commerciali reali.

#### DF-020 — Media, foto e Virtual Staging
**Fonte:** UI-OBS · **Stato:** OPEN
Nella scheda GTM04AB Property A risultano tre render Virtual Staging, mentre nel Fascicolo ne compare uno.
**Da fare:** verificare conteggio, associazione, visibilità, copertina, originali e varianti. Distinguere chiaramente fotografie originali e render AI.
**Nota:** non riapre GTM-13/S-10 in automatico; è una nuova osservazione di conteggio/visibilità.

#### DF-021 — Fascicolo professionale
**Fonte:** UI-OBS · **Stato:** OPEN
Il Fascicolo Immobile AI appare come un dossier ancora da consolidare nella gerarchia visiva e nella presentazione documentale.
**Da fare:** renderlo un documento professionale, consultabile e condivisibile, con stato dei documenti, collegamenti e cronologia.
**Collegamento D-F16 / D-F16-R1:** lo stato documenti distingue presente e verificato; classificazione in obblighi di legge verificati, pratica/servizio e checklist interna. DF-021 resta OPEN.

#### DF-022 — Valutazione immobiliare
**Fonte:** UI-OBS · **Stato:** OPEN
Valutazione AI di €516.600 a fronte di un prezzo immobile di €220.000, con un intervallo molto ampio.
**Da fare:** rendere visibili metodo, fonti, comparabili, data, affidabilità e limiti. Evitare che una stima venga presentata come valutazione certa.

#### DF-023 — Checklist documentale
**Fonte:** UI-OBS · **Stato:** OPEN
Il Fascicolo presenta documenti obbligatori e consigliati, tra cui APE, planimetria, visura, atto di provenienza e documento del venditore.
**Da fare:** verificare la distinzione tra obblighi legali, requisiti della singola pratica e checklist interna dell'agenzia. Non presentare ogni elemento come universalmente obbligatorio.
**Decisione Founder D-F16: APPROVATA.** Tre categorie: obbligatorio per legge (riferimento normativo e condizioni); richiesto per pratica/servizio; checklist interna. Distinguere presente da verificato; indicare applicabilità, soggetto fornitore e stato di verifica. **D-F16-R1 APPROVATA / RISOLTA:** classificazione in obblighi di legge verificati, documenti richiesti per pratica/servizio e checklist interna. Il rilievo resta OPEN.
**Decisione Founder D-F07: APPROVATA.** Upload manuale APE mantenuto; integrazione API come obiettivo.

#### DF-024 — Visure non attive
**Fonte:** UI-OBS + CODE-CONFIRMED · **Stato:** OPEN
La schermata segnala che il servizio visure catastali non è attivo sull'account. La ricognizione tecnica ha rilevato che il flusso OpenAPI B2B non effettua il debito crediti prima della chiamata.
**Da fare:** implementare il gate economico prima della chiamata al provider, con gestione di errori, rimborsi e tracciabilità. Nessuna chiamata live senza autorizzazione.
**Decisione Founder D-F06: APPROVATA.** Wallet-credit gate per visure OpenAPI. Sandbox fino a nuova autorizzazione Founder per il live. Implementazione NON AVVIATA. Il rilievo resta OPEN.

#### DF-025 — HAL nel Fascicolo
**Fonte:** UI-OBS · **Stato:** OPEN
Il pulsante di analisi HAL è presente ma non è stato eseguito.
**Da fare:** chiarire finalità, input, risultato, costo eventuale in crediti, fonti e conferma prima dell'uso.

#### DF-026 — Link e ambiente staging
**Fonte:** UI-OBS · **Stato:** OPEN
Alcuni link pubblici generati dal frontend staging utilizzano un hostname Railway contenente la parola `production`.
**Da fare:** verificare URL, dominio e ambiente effettivo. Evitare confusione tra staging e commerciale.

### D. Incarichi e proprietari

#### DF-027 — Mancanza di un oggetto incarico autonomo
**Fonte:** CODE-CONFIRMED · **Stato:** OPEN
Il modello corrente rappresenta l'incarico principalmente attraverso immobile e `seller_client_id`. La pagina Mandati è una coda di acquisizione opportunità; il documento legale è prodotto tramite Modulistica.
**Da fare:** introdurre un'entità incarico autonoma, collegata a proprietario e immobile, con ciclo di vita, condizioni, documenti e storico.
**Decisione Founder D-F01: APPROVATA.** Il modello deve supportare incarichi multipli nel tempo sullo stesso immobile.

#### DF-028 — Opportunità mandato e mandato firmato
**Fonte:** UI-OBS + CODE-CONFIRMED · **Stato:** OPEN
La voce Mandati porta a “Opportunità mandati”, un funnel di acquisizione da annunci privati ImmobilCloud. Non è un archivio di incarichi firmati.
**Da fare:** distinguere opportunità di acquisizione, incarico conferito e documento contrattuale. Non confondere gli stati.

#### DF-029 — PDF di mandato e dati effettivi
**Fonte:** CODE-CONFIRMED · **Stato:** OPEN
La Modulistica può generare PDF di mandato, ma i valori predefiniti non risultano necessariamente sincronizzati con le condizioni effettive dell'immobile o dell'incarico.
**Da fare:** il documento deve leggere i dati dell'incarico corretto; una firma non deve essere considerata valida solo perché il PDF è stato generato.

#### DF-030 — Firma elettronica simulata
**Fonte:** UI-OBS + CODE-CONFIRMED · **Stato:** OPEN
La schermata Modulistica dichiara firma mock e demo locale; integrazioni YouSign/DocuSign risultano predisposte ma non dimostrate come attive.
**Da fare:** dichiarare chiaramente la simulazione e non promettere una firma elettronica operativa finché il provider non è attivo e verificato.
**Decisione Founder D-F05: APPROVATA.** Direzione OpenAPI eSignature FEA con OTP. Verifiche tecniche, legali e contratto = prerequisiti di attivazione, non decisione mancante. Implementazione NON AVVIATA. Il rilievo resta OPEN.

### E. Attività, visite, collaborazioni e Deal

#### DF-031 — Attività troppo essenziale
**Fonte:** UI-OBS · **Stato:** OPEN
La pagina Attività presenta titolo, tipo, scadenza, cliente e immobile, con tab Aperte, Oggi, Settimana, In ritardo e Fatte.
**Da fare:** verificare assegnatario, priorità, durata, promemoria, note, esito, ricorrenza e collegamento alla trattativa.

#### DF-032 — Catalogo attività in inglese
**Fonte:** UI-OBS · **Stato:** OPEN
I tipi osservati sono `follow up`, `chiamata`, `visita`, `altro`.
**Da fare:** uniformare il lessico italiano e verificare che il catalogo copra gli impegni quotidiani di un'agenzia.

#### DF-033 — Due modelli di visita
**Fonte:** UI-OBS + CODE-CONFIRMED · **Stato:** OPEN
Attività CRM è una todo con stato open/done; visita MLS ha un proprio flusso di richiesta, accordo e completamento.
**Da fare:** mantenere eventualmente backend distinti ma offrire un'esperienza coerente di appuntamento, conferma, esito, note, storico e collegamento alla trattativa.
**Decisione Founder D-F11: APPROVATA.** Visita interna e visita MLS rimangono distinte, con esperienza utente coerente.

#### DF-034 — Collaborazioni e prossima azione
**Fonte:** UI-OBS · **Stato:** OPEN
Le collaborazioni mostravano visite completate, slot proposti e valori tecnici come `open_deal_or_feedback`.
**Da fare:** mostrare stati e prossime azioni con un linguaggio comprensibile. Chiarire il significato degli slot, delle conferme e dei passaggi successivi.

#### DF-035 — Mini-dossier e richieste documentali
**Fonte:** UI-OBS · **Stato:** OPEN
Nelle collaborazioni le sezioni Mini-dossier e Richieste documentali apparivano vuote.
**Da fare:** verificare se siano funzionalità operative, sezioni non popolate o funzionalità incomplete. Non promettere disponibilità non dimostrate.

#### DF-036 — Deal non si apre dopo la selezione del cliente
**Fonte:** UI-OBS · **Stato:** OPEN
Nel flusso di apertura Deal da visita, dopo aver selezionato immobile e cliente il pulsante “Apri Deal” appariva ancora disabilitato.
**Da fare:** verificare validazione frontend, payload e requisiti backend.

#### DF-037 — Deal troppo povero
**Fonte:** UI-OBS · **Stato:** OPEN
Il dettaglio Deal mostra essenzialmente immobile, cliente, stato e ruolo, senza una cronologia commerciale sufficiente.
**Da fare:** collegare proposta, negoziazione, documenti, attività, visite, note, prossime azioni e storico.

#### DF-038 — Stati Deal tecnici
**Fonte:** UI-OBS · **Stato:** OPEN
Osservati `open`, `archived`, `lost`, `proposal_prepared`.
**Da fare:** definire e tradurre gli stati commerciali, spiegare transizioni, condizioni e conseguenze.
**Decisione Founder D-F04: APPROVATA.** Denominazione italiana Trattative/Trattativa. Stati già approvati: Aperta, Proposta preparata, Conclusa, Persa. Implementazione NON AVVIATA. Il rilievo resta OPEN.

#### DF-039 — Creazione Deal e collegamenti
**Fonte:** UI-OBS + CODE-CONFIRMED PARZIALE · **Stato:** OPEN
Il form richiede immobile e cliente. I collegamenti a visita e collaborazione sono opzionali nel backend.
**Da fare:** distinguere Deal interno da Deal derivante da collaborazione MLS. Il Deal proprio non deve richiedere una collaborazione esterna.

#### DF-040 — Duplicati apparenti di Deal
**Fonte:** UI-OBS + HYPOTHESIS · **Stato:** OPEN
Sono presenti due Deal collegati a immobili 05B e 08B e Buyer Alpha.
**Da fare:** verificare le relazioni e la provenienza dei fixture senza cancellazioni automatiche.

### F. Importazione, pubblicazione, MLS e sito

#### DF-041 — Importazione
**Fonte:** UI-OBS · **Stato:** OPEN
La pagina propone import XML da altri gestionali, CSV/XML immobili e CSV/import AI clienti.
**Da fare:** verificare formati, mapping, immagini, documenti, relazioni, duplicati, aggiornamenti, anteprima, errori parziali, rollback, limiti file, privacy e report di importazione.

#### DF-042 — Portali pubblicitari
**Fonte:** UI-OBS · **Stato:** OPEN
La schermata mostra sette portali attivabili, otto in arrivo e integrazioni social. Idealista e Immobiliare.it risultano in arrivo.
**Da fare:** verificare per ogni portale metodo di pubblicazione, mapping, frequenza, errori, rifiuti, disattivazione e aggiornamenti. Non presentare feed come pubblicazione diretta se non lo è.
**Decisione Founder D-F08: APPROVATA.** Portali non disponibili finché non esistono accordi, credenziali, integrazione e test verificati. Implementazione NON AVVIATA. Il rilievo resta OPEN.

#### DF-043 — Requisiti di pubblicazione
**Fonte:** UI-OBS · **Stato:** OPEN
La schermata indica prezzo, superficie, indirizzo, APE e almeno tre foto come requisiti.
**Da fare:** verificare se i requisiti siano universali o dipendano dal canale.
**Decisione Founder D-F15: APPROVATA.** Pubblicabilità e stato pubblicazione sono per canale; mostrare le motivazioni. **D-F15-R2 APPROVATA / RISOLTA:** requisiti comuni OMNIA più requisiti specifici per canale. DF-043 resta OPEN / VERIFY sui requisiti effettivi.

#### DF-044 — MLS: conteggi e significato
**Fonte:** UI-OBS · **Stato:** OPEN
Conteggi non immediatamente coerenti tra immobili condivisi, MLS locale, MLS Italia, agenzie in rete, partner attivi e collaborazioni.
**Da fare:** definire metriche, filtri, ambito geografico, significato di agenzia registrata, aderente e partner attivo.

#### DF-045 — Visibilità MLS
**Fonte:** UI-OBS · **Stato:** OPEN
La schermata mostra “Rete attiva” e comunicazioni sulla condivisione degli immobili.
**Da fare:** rendere chiaro cosa è effettivamente condiviso, con chi, a quali condizioni e come revocare la condivisione.

#### DF-046 — Sito agenzia
**Fonte:** UI-OBS · **Stato:** OPEN
Opzioni “Ho già un sito” e “Restyling / sito OMNIA”.
**Da fare:** verificare dominio, DNS, SSL, template, personalizzazione, SEO, pagine legali, raccolta lead, sincronizzazione annunci e differenza tra registrare un sito esistente e integrarlo realmente.

#### DF-047 — Confusione tra ImmobilCloud, sito, MLS e portali
**Fonte:** UI-OBS · **Stato:** OPEN
Le schermate immobili e pubblicazione presentano canali differenti, ma la distinzione operativa non è sempre chiara.
**Da fare:** spiegare con precisione dove viene pubblicato l'immobile, chi lo vede e quale azione viene eseguita.
**Collegamento D-F15:** lo stato pubblicazione è per singolo canale. DF-047 resta OPEN.

### G. Virtual Staging, Mutui, Modulistica e HAL

#### DF-048 — Virtual Staging troppo tecnico nella comunicazione
**Fonte:** UI-OBS · **Stato:** OPEN
La pagina espone SAM 2, Flux, upscale 4x, reverse staging e varianti parallele.
**Da fare:** privilegiare il risultato per l'agente. Chiarire originale, render, selezione, collegamento all'immobile, download, costi e storico.

#### DF-049 — Modulistica e catalogo
**Fonte:** UI-OBS · **Stato:** OPEN
Sette template: proposta irrevocabile d'acquisto, incarico vendita, incarico locazione, preliminare, lettera condominiale, privacy GDPR e adeguata verifica AML.
**Da fare:** verificare completezza, versioni, aggiornamento legale, campi, varianti, collegamenti CRM e branding. Non ampliare il catalogo prima di verificare quelli esistenti.

#### DF-050 — Archivio Modulistica
**Fonte:** UI-OBS · **Stato:** OPEN
La schermata Recenti appariva vuota e i documenti dovrebbero essere archiviati nel dossier dell'agenzia.
**Da fare:** verificare persistenza, collegamento a immobile/cliente/incarico, recupero, download e tracciabilità.

#### DF-051 — Comparatore Mutui
**Fonte:** UI-OBS · **Stato:** OPEN
Il comparatore dichiara dati indicativi di otto banche aggiornati a giugno 2026.
**Da fare:** verificare fonti, aggiornamento, banche effettivamente rappresentate, TAN/TAEG, costi, assicurazioni, LTV, criteri di ammissibilità, privacy e natura effettiva o indicativa delle offerte.

#### DF-052 — HAL Legal
**Fonte:** UI-OBS · **Stato:** OPEN
Chat e analisi PDF con disclaimer informativo, ma le fonti consultate non sono visibili prima di una risposta.
**Da fare:** verificare fonti autorevoli e aggiornate, citazioni, date, incertezza, escalation, privacy e conservazione dei PDF.
**Direzione strategica HAL Legal: APPROVATA come requisito.** Conoscenza ampia, fonti ufficiali, riferimenti puntuali, data/ambito, validità, distinzione legge/interpretazione/buona pratica, incertezza dichiarata, escalation. Non inventare obblighi. Progettazione fonti DA SVOLGERE. Implementazione NON AVVIATA. Nessuna reindicizzazione ora. Il rilievo resta OPEN.

#### DF-053 — Guida HAL
**Fonte:** UI-OBS · **Stato:** OPEN
La Guida OMNIA è presente con suggerimenti e input testuale; il contesto HAL è disponibile anche nelle singole pagine.
**Da fare:** verificare qualità della Knowledge Base, coerenza con le procedure reali, consapevolezza dei permessi, aggiornamento e reindicizzazione, feedback ed escalation.

### H. Collaboratori, cestino, piani e impostazioni

#### DF-054 — Collaboratori e ruoli
**Fonte:** UI-OBS · **Stato:** OPEN
Piano Pro, posti occupati, inviti pendenti e collaboratori. Non tutti i ruoli sono chiaramente visibili.
**Da fare:** mostrare ruoli e permessi, distinguere sospensione e rimozione, verificare revoca sessioni, scadenza inviti, conteggio posti e audit. Non riaprire O-P06.

#### DF-055 — Cestino e recupero
**Fonte:** UI-OBS · **Stato:** OPEN
Il Cestino dichiara ripristino entro 30 giorni per immobili e clienti.
**Da fare:** verificare copertura di altre entità, relazioni, documenti e media, scadenza, cancellazione definitiva, GDPR e permessi.

#### DF-056 — Piani e crediti
**Fonte:** UI-OBS · **Stato:** OPEN
Modalità test, piano non assegnato, 18 crediti pacchetto, wallet totale zero, soglia avviso 200 e piani Starter, Pro e Agency.
**Problemi da verificare:** discrepanza 18 vs wallet zero; soglia avviso superiore al saldo; assenza piano Standard rispetto al pricing; limiti e prezzi; crediti inclusi, rollover e scadenza; consumo per servizio; Main Admin vs Agency Admin; allocazione, revoca e audit; storage, backup, retention.
**Da fare:** riconciliare interfaccia, modello commerciale, wallet e SoT. Non riaprire GTM-06C. Non eseguire O-P03.

#### DF-057 — Impostazioni agenzia
**Fonte:** UI-OBS · **Stato:** OPEN
Identità, sito, integrazioni, Analytics A/B, notifiche, sicurezza, privacy, MFA ed eliminazione account.
**Da fare:** verificare fonte dei dati, API key e rotazione, analytics reali, notifiche, MFA e recupero, export, cancellazione e conseguenze sui dati condivisi.

### I. Customer Care e Super Admin

#### DF-058 — Customer Care assente come flusso completo
**Fonte:** UI-OBS + CODE-CONFIRMED PARZIALE · **Stato:** OPEN
La Guida HAL esiste, ma non è stato individuato un sistema completo di ticketing e presa in carico delle richieste di assistenza.
**Da fare:** integrare canale accessibile, registrazione richieste, stato, storico, escalation umana e gestione da Super Admin.
**Decisione Founder D-F12:** Customer Care minimo = requisito pre-GTM. Non considerarlo implementato solo perché concordato.

#### DF-059 — Super Admin OPS non equivale a Customer Care
**Fonte:** CODE-CONFIRMED PARZIALE · **Stato:** OPEN
OPS gestisce attivazioni delle agenzie, non la gestione completa delle richieste di assistenza.
**Da fare:** riutilizzare e ampliare le capacità esistenti. Non riprogettare OPS da zero.

#### DF-060 — HAL come assistente operativo
**Fonte:** FOUNDER-DECISION / requisito di prodotto · **Stato:** OPEN
HAL deve evolvere oltre il semplice Q&A: contesto, ruolo, permessi, azioni autorizzate con conferma e tracciabilità.
**Da fare:** nel pre-GTM garantire risposte fondate, limiti chiari e passaggio all'operatore. L'agente operativo avanzato appartiene all'evoluzione successiva.

---

## 3. Registro trasversale UX Writing e terminologia

Obbligatorio per tutti i cantieri. Non è un'attività estetica separata.

**Obiettivo:** OMNIA parla il linguaggio degli agenti immobiliari e dei clienti, non quello degli sviluppatori.

Richieste Founder: linguaggio umano e professionale; meno inglesismi; testi orientati al lavoro quotidiano; coerenza tra menu, titoli, pulsanti, notifiche, stati e procedure; nessuna promessa di funzionalità non operative.

### UXW-001 — Navigazione e identità delle schermate
Rivedere: “Bancone Immobili”; “Operativo · bancone”; “Avvio agenzia”; “Scheda immobile”; “Modifica cliente”; “Fascicolo Immobile AI”; “Opportunità mandati”.

### UXW-002 — CRM e priorità
Rivedere: “Rovente”; “Caldi”, “Tiepidi”, “Freddi”; “Top clienti compatibili”; “Chiama oggi”; “manual”; etichette di stato e priorità.
**D-F13 / D-F14 approvate:** catalogo provenienza; ruoli, stato relazione, priorità Alta/Normale/Bassa; niente `manual` grezzo. **D-F14-R1:** eliminare temperature Caldo/Tiepido/Freddo/Rovente.

### UXW-003 — Richieste e Match
Rivedere: “Brief”; “Auto-match”; “Tolleranze Match”; “Qualità minima”; “Nessun match sopra soglia”; punteggi 100/100 e 94/100; spiegazioni dei criteri e delle prossime azioni.

### UXW-004 — Immobili
Rivedere: “Testo debole”; “Incompleto”; “Senza foto”; “Centro pubblicazione”; “Render VS”; “Migliora con HAL”; “Cap. 23”; “L3”; “micro-tour AI”; “Tuoi immobili”.
**D-F15 / D-F16 approvate:** testi distinti per completezza, pubblicabilità, stato commerciale, stato canale; completezza contestuale a tipologia e destinazione (D-F15-R1); checklist non tutta “obbligatoria”; D-F16-R1 obblighi di legge verificati / pratica / interna.

### UXW-005 — Attività, visite e Deal
Rivedere: `follow up`; `open_deal_or_feedback`; `archived`; `lost`; `proposal_prepared`; “Apri Deal”; “Apri Match”; stati e prossime azioni delle visite.

### UXW-006 — MLS e pubblicazione
Rivedere: “Rete attiva”; “Feed”; `feed_pull`; “Attivi oggi”; “In arrivo”; “Pubblicato”; terminologia di condivisione, collaborazione e partner.
**D-F15 / D-F15-R2 approvate:** “Pubblicato” vale per il singolo canale; requisiti comuni OMNIA più requisiti per canale; motivazioni di errore e non pubblicabilità visibili.

### UXW-007 — Modulistica, Mutui e servizi
Rivedere: “Modulistica white-label”; “Bozze operative”; “Firma mock”; “Confronta le offerte”; testi su costi, crediti e provider; distinzione tra servizio disponibile, simulato e non attivo.

### UXW-008 — HAL, Legal e Customer Care
Rivedere: suggerimenti iniziali; messaggi di errore e di mancata risposta; indicazioni sulle fonti; disclaimer e limiti; invito a contattare il supporto; messaggi di escalation e stato ticket.
**HAL Legal requisito strategico approvato:** fonti, data, ambito, incertezza, escalation. Nessuna reindicizzazione in questo passaggio.

### UXW-009 — Piani, crediti e impostazioni
Rendere comprensibili: crediti inclusi e acquistati; consumo e costo per servizio; saldo e soglie; ruoli e allocazioni; backup e storage; sicurezza, MFA, privacy ed eliminazione account.

### Regola di accettazione UX Writing
Ogni intervento produce una tabella: testo attuale · testo proposto · contesto · motivazione · stato di approvazione · schermata/componente.
Nessuna sostituzione automatica di parole senza verificare il significato funzionale.

---

## 4. Decisioni Founder già approvate

Vedi registro dedicato `OMNIA_FOUNDER_DECISIONS_REGISTER.md`. Sintesi:

- **D-F01 APPROVATA** — incarico = record distinto; N incarichi nel tempo sullo stesso immobile.
- **D-F02 CHIUSA** — binario A; non ripetere T0–T8.
- **D-F03** — nessuna pulizia automatica fixture 05B/08B.
- **D-F11 APPROVATA** — visite interne e MLS distinte, esperienza coerente.
- **D-F12** — Customer Care minimo obbligatorio pre-GTM; non implementato per il solo fatto di essere concordato.
- **D-F13 APPROVATA** — catalogo provenienza cliente; originaria ≠ ultimo canale; DF-003 resta OPEN.
- **D-F13-R1 / R2 APPROVATI / RISOLTI** — staging `manual` → Non specificata (pulizia operativa, non eseguita ora); originaria modificabile solo a mano.
- **D-F14 APPROVATA** — ruoli, stato relazione, priorità Alta/Normale/Bassa; Match score separato; DF-002/009 restano OPEN.
- **D-F14-R1 APPROVATA / RISOLTA** — eliminare temperature Caldo/Tiepido/Freddo/Rovente.
- **D-F15 APPROVATA** — quattro dimensioni stato immobile; DF-013/015/043 restano OPEN.
- **D-F15-R1 / R2 APPROVATI / RISOLTI** — completezza per tipologia/destinazione; requisiti comuni OMNIA più requisiti per canale.
- **D-F16 APPROVATA** — checklist in tre categorie; presente ≠ verificato; DF-023 resta OPEN.
- **D-F16-R1 APPROVATA / RISOLTA** — obblighi di legge verificati / pratica-servizio / checklist interna.
- **HAL Legal** — requisito strategico APPROVATO; progettazione e verifica fonti DA SVOLGERE; implementazione NON AVVIATA; DF-052 resta OPEN.
- **D-F04 APPROVATA** — Trattative/Trattativa; stati Aperta, Proposta preparata, Conclusa, Persa; DF-036–039 restano OPEN.
- **D-F05 APPROVATA** — OpenAPI eSignature FEA con OTP; verifiche e contratto = gate di attivazione; DF-030 resta OPEN.
- **D-F06 APPROVATA** — wallet-credit gate visure OpenAPI; sandbox fino a nuova autorizzazione Founder per il live; DF-024 resta OPEN.
- **D-F07 APPROVATA** — upload manuale APE mantenuto; API come obiettivo.
- **D-F08 APPROVATA** — portali non disponibili senza accordi, credenziali, integrazione e test verificati; DF-042 resta OPEN.
- **D-F09 APPROVATA** — onboarding non bloccante.
- **D-F10 APPROVATA** — correzione PAM già applicata: Staging, Production HOLD. Push SoT non è questa decisione.

Approvata ≠ implementata. Nessun DF è chiuso da queste decisioni.

---

## 5. Collegamento ai cinque cantieri

| Cantiere | Rilievi principali |
|---|---|
| 1. Core gestionale | DF-005, DF-018, DF-027–030, UXW-001, UXW-004, UXW-007 |
| 2. Ciclo commerciale | DF-001–011, DF-013–015, DF-031–040, UXW-002, UXW-003, UXW-005 · D-F13, D-F14, D-F15 |
| 3. Esperienza utente | Tutti gli UXW; DF-012, DF-016, DF-017, DF-019, DF-028, DF-032 |
| 4. Pubblicazione e strumenti | DF-020–026, DF-030, DF-041–052, UXW-004, UXW-006, UXW-007 · D-F15, D-F16, HAL Legal |
| 5. Amministrazione e Customer Care | DF-053–060, UXW-008, UXW-009 |

Un rilievo può appartenere a più cantieri, ma ha un solo intervento principale e criteri di accettazione condivisi.

---

## 6. Priorità proposte

### P1 — Prima del GTM
Modello incarico e documenti coerenti; coerenza Match e conteggi; apertura e continuità del Deal; visite interne e MLS comprensibili; completezza e stato immobili; gate economico OpenAPI; Customer Care minimo; correttezza delle promesse commerciali; coerenza dati/schermate/stati; linguaggio e procedure delle funzioni quotidiane.

### P2 — Importante
Grafica estesa; import robusto; Modulistica e firma reale; sito/SEO/sync; MLS e metriche; HAL Knowledge; HAL Legal requisito strategico approvato, implementazione dopo verifica fonti; Mutui; cestino/GDPR/audit; collaboratori e impostazioni avanzate.

### P3 — Post-GTM
Portali major non disponibili; Customer Success avanzato; HAL operativo con azioni complesse; caroselli social automatici; reindex HAL avanzato se non necessario al pilot; DR, Stripe Live, Production solo con autorizzazione specifica.

---

## 7. Chiusure da non riaprire

Senza nuove evidenze: GTM-04E; GTM-05B/08B API; GTM-06C e GTM-07 wallet; GTM-10B e GTM-11E VS; O-P06; GTM-13 / O-P07.
O-P08 resta cosmetico non bloccante, salvo nuove evidenze.
Queste chiusure non dimostrano che l'intero gestionale sia pronto.

Nessun DF-001…060 è RESOLVED.

**Regola produzione-first:** ogni modifica applicativa OMNIA deve essere progettata per il prodotto destinato alla produzione. Staging è ambiente di verifica, non destinazione architetturale. La pulizia dei dati di prova deve essere operativa e non generare strumenti software dedicati.

---

## 8. STOP

Registro persistito e aggiornato con residui D-F13–D-F16 e direzione HAL Legal. Nessun codice, DB, SoT, commit, push o deploy. Nessuna reindicizzazione HAL. Nessun DF/UXW chiuso.
