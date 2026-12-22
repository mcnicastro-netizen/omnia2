# OMNIA — Matrice di tracciabilità dogfooding

**Data:** 22-Dic-2026 · Europe/Rome · chiusura residui D-F13–D-F16 e HAL Legal
**Tipo:** documentazione · nessuna implementazione · nessun codice/DB/SoT/commit/push/deploy
**Fonti canoniche:**
- `docs/pre-gtm/OMNIA_DOGFOOD_FINDINGS_REGISTER.md`
- `docs/pre-gtm/OMNIA_MASTER_CORRECTION_PLAN.md`
- `docs/pre-gtm/OMNIA_FOUNDER_DECISIONS_REGISTER.md`
- `docs/pre-gtm/PAM_DOGFOOD_VENUE_CORRECTION.md`

**SoT letta, non modificata:** OPEN/SOLVED · `memory/PRODUCT_ACCEPTANCE_MATRIX.md` · `memory/DECISIONS.md`

**Regola:** UI-OBS non diventa CODE-CONFIRMED solo perché il codice “sembra giusto”. Cursor non ha rifatto il dogfooding. Nessun DF è RESOLVED.

Canonico = `docs/pre-gtm/`. La matrice precedente in `.tmp-v4-build/` è diario della verifica 60/60.

---

## 0. Verdetto di copertura

| Voce | Esito |
|---|---|
| DF-001 … DF-060 | **60/60 mappati** |
| UXW-001 … UXW-009 | **9/9 mappati** |
| Osservazioni senza destinazione | **nessuna** |
| Registro persistito | Sì — `docs/pre-gtm/OMNIA_DOGFOOD_FINDINGS_REGISTER.md` |
| Master Plan allineato al registro | Sì — D-F01…D-F16 approvate; UXW trasversale; tutti i DF destinati |
| Decisioni approvate | D-F01…D-F16. Nessuna classificata aperta solo perché l’implementazione non è iniziata |
| Residui Founder | D-F13–D-F16 e relativi residui APPROVATI / RISOLTI. Nessun residuo D-F resta da decidere |
| HAL Legal | Requisito strategico APPROVATO; fonti DA SVOLGERE; implementazione NON AVVIATA; DF-052 OPEN |
| PAM venue | D-F10 applicata: Staging; Production HOLD; dogfood ≠ certificazione journey. Questo passaggio non modifica la PAM. Push SoT non eseguito. |
| Anomalie OPEN | Tutte e 60 restano OPEN |
| Chiusure pregresse | Conservate: GTM-04E, 05B/08B API, 06C, 10B→13, O-P06, GTM-13/S-10/O-P07 |
| Pronto per implementazione | **No** — manca autorizzazione esplicita. Residui D-F chiusi come decisioni; DF/UXW restano OPEN |
| Regola produzione-first | Ogni modifica applicativa è progettata per produzione. Staging = verifica, non destinazione architetturale. Pulizia dati di prova = operativa, senza strumenti software dedicati |

---

## 1. Allineamento registro ↔ Master Plan ↔ decisioni ↔ PAM

| Tema | Registro | Master Plan canonico | Decisioni | PAM / SoT |
|---|---|---|---|---|
| D-F01 incarico | APPROVATA: record distinto | C1 = collection/record; vietato solo-campi-su-properties | Recepita | Non in `DECISIONS.md` |
| D-F11 visite | APPROVATA: backend distinti, UX coerente | C2 non riduce visita ad Attività | Recepita | — |
| D-F12 Customer Care | Requisito pre-GTM, non implementato | C5 P1 | Recepita | — |
| D-F02 | Chiusa, binario A | Allineato | Chiusa | — |
| D-F03 | No cleanup | Allineato | Vincolo | Fixture intatti |
| UXW | Obbligatorio | Sezione 2 trasversale + C3 custode | — | PAM non copre questo lessico |
| D-F13 provenienza | APPROVATA | C2 + UXW-002 | Recepita | — |
| D-F14 ruoli/stato/priorità | APPROVATA | C2 + UXW-002/003 | Recepita | — |
| D-F15 stato immobile | APPROVATA | C2 completezza + C4 canali | Recepita | — |
| D-F16 checklist | APPROVATA | C4 Fascicolo | Recepita | — |
| D-F13-R1/R2 · D-F14-R1 · D-F15-R1/R2 · D-F16-R1 | APPROVATI / RISOLTI | Piano aggiornato | Recepiti · impl. NON AVVIATA | — |
| HAL Legal | Requisito strategico APPROVATO | C4-INT-08 | Fonti DA SVOLGERE · impl. NON AVVIATA | — |
| D-F04 Trattativa | APPROVATA | C2/C3 UXW-005 | Recepita · impl. NON AVVIATA | — |
| D-F05 eSignature | APPROVATA | C4 honesty firma | Recepita · impl. NON AVVIATA | — |
| D-F06 gate visure | APPROVATA | C4-INT-02 | Recepita · impl. NON AVVIATA | — |
| D-F07 APE | APPROVATA | C4 upload mantenuto | Recepita · impl. NON AVVIATA | — |
| D-F08 portali | APPROVATA | C4 publishing | Recepita · impl. NON AVVIATA | — |
| D-F09 onboarding | APPROVATA | C3 | Recepita · impl. NON AVVIATA | — |
| D-F10 PAM | APPROVATA | Nota storica aggiornata | PAM già corretta | Staging; Production HOLD |
| Venue dogfood | Staging | Staging | Registro D-F | PAM SoT: Staging; Production HOLD |

---

## 2. Decisioni Founder

Vedi `OMNIA_FOUNDER_DECISIONS_REGISTER.md`.

**Approvate, implementazione prodotto NON AVVIATA:** D-F01…D-F09, D-F11…D-F16.
**D-F10:** approvata; correzione PAM già applicata; push/commit SoT non eseguito.
**Residui D-F13–D-F16:** APPROVATI / RISOLTI. Nessun residuo D-F resta da decidere.
**Non residui:** stati Trattativa già approvati; FEA OTP già approvata con gate di attivazione; visure in sandbox fino ad autorizzazione live.
**HAL Legal:** requisito strategico approvato; progettazione fonti da svolgere; nessuna reindicizzazione ora.

| Decisione | DF | UXW | Cantiere | Cambia UI/funzione | DF chiusi |
|---|---|---|---|---|---|
| D-F13 | DF-003 | UXW-002 | 2+3 | Sì: catalogo, dettaglio, agente, originaria ≠ ultimo canale | Nessuno |
| D-F13-R1 | DF-003 | UXW-002 | operativo | Staging `manual` → Non specificata; nessun codice dedicato; pulizia non eseguita ora | Nessuno |
| D-F13-R2 | DF-003 | UXW-002 | 2 | Originaria modificabile solo a mano | Nessuno |
| D-F14 | DF-002, DF-005, DF-009 | UXW-002, UXW-003 | 2+3 | Sì: ruoli multipli, stato relazione, priorità Alta/Normale/Bassa, Match separato | Nessuno |
| D-F14-R1 | DF-002, DF-009 | UXW-002 | 2+3 | Eliminare temperature | Nessuno |
| D-F15 | DF-013, DF-014, DF-015, DF-017, DF-043, DF-047 | UXW-004, UXW-006 | 2+3+4 | Sì: quattro dimensioni + motivazioni | Nessuno |
| D-F15-R1 | DF-015 | UXW-004 | 2+3 | Completezza per tipologia e destinazione | Nessuno |
| D-F15-R2 | DF-043 | UXW-006 | 4 | Requisiti comuni OMNIA + per canale | Nessuno |
| D-F16 | DF-021, DF-023 | UXW-004 | 4 | Sì: tre categorie; presente ≠ verificato | Nessuno |
| D-F16-R1 | DF-021, DF-023 | UXW-004 | 4 | Obblighi di legge verificati / pratica / interna | Nessuno |
| HAL Legal | DF-052 | UXW-008 | 4 | Requisito strategico; fonti DA SVOLGERE | Nessuno |
| D-F04 | DF-036–039 | UXW-005 | 2+3 | Sì: Trattative/Trattativa; stati Aperta, Proposta preparata, Conclusa, Persa | Nessuno |
| D-F05 | DF-030 | UXW-007 | 4 | Sì: direzione FEA OTP, non operativa finché non attiva | Nessuno |
| D-F06 | DF-024 | — | 4 | Sì: gate crediti visure | Nessuno |
| D-F07 | DF-023 | — | 4 | Upload APE mantenuto; API obiettivo | Nessuno |
| D-F08 | DF-042 | UXW-006 | 4 | Sì: portale non disponibile senza accordi/test | Nessuno |
| D-F09 | — | UXW-001 | 3 | Sì: onboarding non bloccante | Nessuno |
| D-F10 | — | — | documentale | PAM già corretta | Nessuno |

---

## 3. Duplicati tra rilievi (un intervento, più ID)

| Gruppo | ID | Intervento unico |
|---|---|---|
| Duplicati anagrafiche/deal/fixture | DF-001, DF-040, DF-019 | C2-INT-02 analisi fixture, no cleanup |
| Match incoerente | DF-006, DF-007 | C2-INT-01 semantica Match |
| Provenienza cliente | DF-003, UXW-002 | C2 + D-F13 |
| Ruolo / stato / priorità | DF-002, DF-005, DF-009, UXW-002 | C2 + D-F14 |
| Match poco operativo + priorità | DF-008, DF-009 | C2-INT-01 + UXW-002/003 · D-F14 separa Match da priorità agente |
| Cronologia | DF-004, DF-010, DF-037 | C2-INT-01 filo commerciale |
| Lessico richieste | DF-011, UXW-003 | C3 + UXW |
| Completezza / pubblicato / foto / canale | DF-013, DF-014, DF-015, DF-017, DF-043, DF-047 | C2/C4 quattro dimensioni (D-F15) |
| Checklist documenti | DF-021, DF-023 | C4 D-F16 |
| Scheda/form immobile lunghi | DF-012, DF-016, DF-017 | C3 IA, non restyling P2 |
| Proprietario duplicato | DF-005, DF-018 | C1 fonte unica persona |
| Incarico / Mandati / PDF / firma | DF-027…030, UXW-007 | C1 + C4 honesty |
| Visite / attività / deal stati | DF-031…039, UXW-005 | C2 + D-F11 |
| Visure | DF-024 | C4-INT-02 |
| Publishing / MLS / sito / canali | DF-041…047, UXW-006 | C4 |
| HAL / care | DF-025, DF-052, DF-053, DF-058…060, UXW-008 | C4/C5; HAL operativo avanzato = P3 (DF-060) |
| Piani/crediti | DF-056, UXW-009 | C5 riconciliazione UI, non riaprire GTM-06C |

---

## 4. Chiusure da conservare — non riaprire senza nuove evidenze

| Perimetro | Evidenza | Non dimostra |
|---|---|---|
| Isolamento tenant | GTM-04E | UX desk |
| Journey API | GTM-05B/08B PASS | Click-path già dogfoodato |
| Wallet / attribuzione | GTM-06C, S-03, S-04 | Riconciliazione UI DF-056 |
| VS generate/delivery | GTM-10B→12 | Copy tecnico DF-048 |
| VS → Fascicolo / scheda | GTM-13 / S-10 / O-P07 | DF-020 conteggio 3 vs 1 (nuova OBS) |
| Peer ACL | O-P06 | Customer Care |
| O-P08 | OPEN cosmetico | Non è DF-014 né DF-020 |

Nessun DF del registro risulta **RESOLVED** con commit+test sul rilievo stesso.

---

## 5. Matrice DF → evidenza → cantiere → intervento → test → stato

Legenda: **OPEN** da fare · **HYPOTHESIS** causa non dimostrata · **VERIFY** controllo mirato senza ripetere T0–T8 · **NO-REOPEN** chiusura pregressa.

| ID | Classe registro | Evidenza Cursor | Cantiere | Intervento | Test / accettazione | Stato |
|---|---|---|---|---|---|---|
| DF-001 | UI-OBS | Non riverificato su staging. D-F03. | 2 | C2-INT-02: identificare 05B vs 08B; UI distinguibile; no merge | Due record omonimi distinguibili per origine/id/data | OPEN · VERIFY fixture |
| DF-002 | UI-OBS | Lista clienti mostra tipi e temperature | 2+3 | Vocabolario D-F14 + D-F14-R1; UXW-002 | Agente distingue ruolo, stato relazione, priorità; nessuna temperatura | OPEN · decisione approvata, non implementata |
| DF-003 | UI-OBS | CODE: `clients.py` default `source or "manual"` | 2+3 | Catalogo D-F13 + R1/R2; UXW-002 | UI non mostra `manual`; originaria distinta e modificabile solo a mano | OPEN · default CODE-CONFIRMED · decisione approvata |
| DF-004 | UI-OBS | i18n “Modifica cliente” | 2+3 | Scheda persona: consulta ≠ modifica; richieste/immobili/cronologia | Titolo e struttura da scheda, non solo form | OPEN |
| DF-005 | UI-OBS | CODE: `ClientFormPage` mostra preferenze anche se `isSellerType` | 1+2 | Preferenze secondo ruoli D-F14; seller = immobili incarico | Chi non cerca non vede il blocco ricerca | OPEN · UI preferenze seller CODE-CONFIRMED |
| DF-006 | UI-OBS | CODE: `/app/matches` ≠ `/requests/{id}/matches` | 2 | C2-INT-01 unificare semantica visibile | Stessa richiesta: conteggio dettaglio = lista aperta | OPEN · scope diversi CODE-CONFIRMED; 9 vs 0 resta UI-OBS |
| DF-007 | UI-OBS + CODE PARZIALE | Tre percorsi: matches / request matches / `clients_smart.matches_count` | 2 | Come DF-006 | Un significato dichiarato per ogni superficie | OPEN · causa end-to-end ancora HYPOTHESIS |
| DF-008 | UI-OBS | Match page mostra score; breakdown esiste in API | 2+3 | Mostrare criteri, provenienza, prossima azione | Agente capisce perché l’immobile è proposto | OPEN |
| DF-009 | UI-OBS | `clients_smart` hint “Chiama oggi” | 2+3 | UXW-002; D-F14 priorità agente ≠ Match score; D-F14-R1 temperature eliminate | Etichette azionabili; punteggio Match distinto; nessuna temperatura | OPEN · decisione approvata |
| DF-010 | UI-OBS | Non verificato in UI da Cursor | 2 | Cronologia richiesta | Storia contatti/proposte/esiti visibile | OPEN |
| DF-011 | UI-OBS | Request form: auto_match, tolleranze, min_score | 3 | UXW-003 | Lessico italiano coerente | OPEN |
| DF-012 | UI-OBS | Titolo codice “Bancone Immobili” | 3 | UXW-001 + gerarchia lista | Consultazione quotidiana chiara | OPEN |
| DF-013 | UI-OBS | Card: `status===active` + `listing_flags`; flag incomplete indipendenti | 2+4 | D-F15 quattro dimensioni + motivazioni | Non “pubblicato completo” se gaps | OPEN · logica flag CODE; incoerenza UI resta OBS |
| DF-014 | UI-OBS | Card “Senza foto” se manca `cover_photo_url`; flag `no_photos` se `photo_count==0` | 2 | Allineare cover, count, badge; completezza D-F15 | Property A: badge coerente con foto reali | OPEN · HYPOTHESIS causa |
| DF-015 | UI-OBS | Flag incomplete non includono sempre superficie | 2 | Completezza D-F15 contestuale a tipologia e destinazione (D-F15-R1) | Superficie mancante visibile in lista | OPEN · decisione approvata |
| DF-016 | UI-OBS | Form immobile monolitico | 3 | Sezioni funzionali | Progressione chiara | OPEN |
| DF-017 | UI-OBS | Stesso form create | 3 | Minimi / pubblicazione / consigliati / riservati; D-F15 | Inserimento guidato | OPEN |
| DF-018 | UI-OBS | Form ha `owner{}` e `seller_client_id` | 1 | Fonte unica anagrafica | Niente doppio proprietario divergente | OPEN |
| DF-019 | UI-OBS | Testi fixture in staging | 2+3 | Non presentare fixture come contenuto commerciale; no cleanup | Copy test riconoscibile o assente in demo reale | OPEN · D-F03 |
| DF-020 | UI-OBS | GTM-13 chiuso sul collegamento; conteggio 3 vs 1 **non** riverificato | 4 | VERIFY conteggio VS scheda vs Fascicolo; distinguere originale/render | Stesso insieme asset sulle due viste | OPEN · non riapre S-10 in automatico |
| DF-021 | UI-OBS | Fascicolo esiste | 3+4 | Gerarchia documentale; stati D-F16 / D-F16-R1 | Dossier consultabile; presente ≠ verificato; tre categorie | OPEN · P2 grafica, P1 chiarezza stati |
| DF-022 | UI-OBS | Valutazione in Fascicolo | 4 | Mostrare metodo, data, limiti | Stima non presentata come certezza | OPEN |
| DF-023 | UI-OBS | `DOC_TYPES` required true/false già in codice | 4 | D-F16 / D-F16-R1 tre categorie verificate | Checklist non dice “obbligatorio” a tutto | OPEN · decisione approvata |
| DF-024 | UI-OBS + CODE | CODE: visura B2B senza debito; UI servizio non attivo | 4 | C4-INT-02 D-F06 gate crediti + errori/rimborsi/traccia | No crediti → no chiamata provider | OPEN · decisione approvata · impl. NON AVVIATA |
| DF-025 | UI-OBS | Pulsante HAL Fascicolo; analisi non eseguita in dogfood | 4+5 | Chiarire scopo, costo, fonti, conferma | Nessun uso HAL opaco | OPEN · VERIFY comportamento al click |
| DF-026 | UI-OBS | SoT: host Railway contiene `production` ma è staging | 4 | VERIFY URL pubblici; copy ambiente | Link non confondono staging/commerciale | OPEN · HYPOTHESIS finché URL non letti |
| DF-027 | CODE-CONFIRMED | Ricognizione incarichi; D-F01 APPROVATA record distinto | 1 | C1-INT-01 entità incarico | Secondo incarico nel tempo sullo stesso immobile | OPEN · modello deciso |
| DF-028 | UI-OBS + CODE | Nav Mandati → opportunità | 1+3 | Distinguere opportunità / incarico / PDF | Tre oggetti, tre stati | OPEN |
| DF-029 | CODE-CONFIRMED | Autofill default non da incarico | 1 | PDF legge incarico; firma ≠ PDF generato | Documento con condizioni dell’incarico | OPEN |
| DF-030 | UI-OBS + CODE | `ESIGN_PROVIDER` default mock | 1+4 | Honesty firma; D-F05 FEA OTP subordinata | UI non promette firma legale | OPEN · decisione approvata · impl. NON AVVIATA |
| DF-031 | UI-OBS | Activities: title, kind, due, client, property, status | 2 | Valutare assegnatario, esito, link trattativa | Attività quotidiana sufficiente o gap dichiarato | OPEN · gap campi CODE parziale |
| DF-032 | UI-OBS | Codice locale label “Follow-up” | 3 | UXW-005 italiano | Catalogo italiano | OPEN · staging può differire dal tip locale |
| DF-033 | UI-OBS + CODE | Activities todo vs visite MLS con stati | 2 | D-F11 UX coerente, backend distinti | Appuntamento, conferma, esito, link Deal | OPEN |
| DF-034 | UI-OBS | CODE: `next_action = "open_deal_or_feedback"` | 2+3 | Tradurre next_action in UI | Nessun token tecnico in schermata | OPEN · token CODE-CONFIRMED |
| DF-035 | UI-OBS | Sezioni viste vuote | 2 | VERIFY se feature operativa o vuota | Non promettere mini-dossier se incompleto | OPEN · HYPOTHESIS |
| DF-036 | UI-OBS | CODE: submit disabled se manca property_id **o** client_id | 2 | VERIFY perché disabled dopo entrambe le selezioni | Apri Deal abilitato quando i requisiti ci sono | OPEN · HYPOTHESIS causa |
| DF-037 | UI-OBS | Deal UI: titolo, stato, ruolo; history in API | 2 | Dettaglio trattativa ricco | Cronologia e prossime azioni | OPEN |
| DF-038 | UI-OBS | UI stampa `d.status` grezzo | 2+3 | UXW-005; D-F04 stati Aperta / Proposta preparata / Conclusa / Persa | Nessuno `proposal_prepared` in chiaro | OPEN · stati grezzi CODE-CONFIRMED · impl. NON AVVIATA |
| DF-039 | UI-OBS + CODE PARZIALE | `visit_id`/`collaboration_id` opzionali in API | 2 | Deal interno senza MLS | Binario A apre Deal proprio | OPEN |
| DF-040 | UI-OBS + HYPOTHESIS | Due Deal 05B/08B plausibili | 2 | Come DF-001, no delete | Relazioni fixture documentate | OPEN · VERIFY |
| DF-041 | UI-OBS | Pagine import esistono | 4 | Piano import P2: formati, errori, rollback | Import dichiarato con limiti onesti | OPEN · P2 |
| DF-042 | UI-OBS | Catalogo publishing ready/false | 4 | D-F08: non disponibile senza accordi, credenziali, integrazione, test | Feed ≠ pubblicazione diretta | OPEN · decisione approvata |
| DF-043 | UI-OBS | Requisiti pubblicazione in UI | 4 | D-F15-R2 requisiti comuni OMNIA + per canale | Lista requisiti verificata; motivazioni visibili | OPEN · VERIFY |
| DF-044 | UI-OBS | MLS page | 4 | Definire metriche | Conteggi spiegati | OPEN · HYPOTHESIS incoerenza |
| DF-045 | UI-OBS | Visibility / MLS | 4 | Cosa è condiviso, con chi, revoca | Agente capisce la condivisione | OPEN |
| DF-046 | UI-OBS | Website “ho già un sito” / restyling | 4 | Distinguere registrare vs integrare | Nessuna promessa DNS/SSL non verificata | OPEN · P2 |
| DF-047 | UI-OBS | Canali multipli | 3+4 | Spiegare canali; stato pubblicazione per canale D-F15 | Dove va l’annuncio e chi lo vede | OPEN |
| DF-048 | UI-OBS | CODE: copy SAM 2 / Flux / upscale in `VirtualStagingPage` | 4 | UXW: risultato agente, costi, originale/render | UI non da laboratorio | OPEN · copy tecnico CODE-CONFIRMED |
| DF-049 | UI-OBS | Catalogo 7 template | 4 | Verificare esistenti, non ampliare | Catalogo dichiarato | OPEN · P2 |
| DF-050 | UI-OBS | Recenti vuoti in dogfood | 4 | Persistenza e archivio | Documento generato ritrovabile | OPEN · HYPOTHESIS se vuoto = bug o nessun doc |
| DF-051 | UI-OBS | Comparatore mutui | 4 | Fonti, data, natura indicativa | Offerte non spacciate per vincolanti | OPEN · P2 |
| DF-052 | UI-OBS | HAL Legal | 4 | C4-INT-08 requisito strategico; fonti DA SVOLGERE | Risposta con fonte, data, ambito, limite; nessun obbligo inventato | OPEN · requisito approvato · impl. NON AVVIATA |
| DF-053 | UI-OBS | Guida HAL + O-P04 OPEN | 5 | Knowledge fondata; reindex se serve al care | Risposte allineate al manuale | OPEN |
| DF-054 | UI-OBS | Members page; RBAC già testato in GTM-05C/O-P06 | 5 | Mostrare ruoli/permessi; non riaprire invite | Admin vede ruolo e differenza sospendi/rimuovi | OPEN · P2 UI, non riaprire O-P06 |
| DF-055 | UI-OBS | Cestino 30 giorni | 5 | Copertura entità, GDPR, permessi | Restore dichiarato = restore reale | OPEN · P2 |
| DF-056 | UI-OBS | Wallet GTM-06C chiuso in API; UI 18 vs 0 **non** riverificata | 5 | Riconciliare UI crediti/piani/soglie, no backfill O-P03 | Saldi e piano comprensibili e coerenti | OPEN · HYPOTHESIS causa discrepanza |
| DF-057 | UI-OBS | Settings | 5 | Verifica avanzata P2 | Impostazioni senza promesse vuote | OPEN · P2 |
| DF-058 | UI-OBS + CODE PARZIALE | HAL sì; ticket no | 5 | C5-INT-01 D-F12 | Canale, ticket, escalation, SA | OPEN |
| DF-059 | CODE PARZIALE | OPS = coda attivazioni | 5 | Estendere OPS, non rifarlo | SA vede richieste care | OPEN |
| DF-060 | FOUNDER-DECISION | HAL oggi Q&A | 5 | Pre-GTM: fondato + limiti + umano. Azioni autonome = P3 | HAL non inventa; escalation presente | OPEN · P3 agente operativo |

---

## 6. Matrice UXW → evidenza → cantiere → intervento → test → stato

Regola: nessuna sostituzione automatica. Ogni intervento produce tabella testo attuale / proposto / contesto / motivo / approvazione / componente. UXW è requisito **trasversale obbligatorio** di tutti i cantieri.

| ID | Evidenza Cursor | Cantiere | Intervento | Test | Stato |
|---|---|---|---|---|---|
| UXW-001 | “Bancone Immobili”, “Operativo · bancone”, “Modifica cliente”, nav Mandati in codice | 3 + ogni cantiere UI | Revisione titoli/nav; D-F09 onboarding non bloccante | Agente riconosce la schermata | OPEN |
| UXW-002 | Temperature e “Chiama oggi” in smart list; source `manual` | 2+3 | Lessico CRM D-F13/D-F14; temperature eliminate | Priorità spiegate; niente `manual` né Rovente | OPEN |
| UXW-003 | Brief / auto-match / soglia in form richieste | 2+3 | Lessico richieste/match | Parametri comprensibili | OPEN |
| UXW-004 | Flag “Senza foto”; badge Render VS; O-P08 | 1+3+4 | Lessico immobili D-F15/D-F16; D-F15-R1 completezza contestuale; D-F16-R1 tre categorie | Flag in italiano operativo; checklist non tutta obbligatoria | OPEN |
| UXW-005 | Follow-up; stati Deal grezzi; `open_deal_or_feedback` in API | 2+3 | Lessico attività/visite; D-F04 Trattativa | Nessun token EN in UI | OPEN |
| UXW-006 | Publishing “in arrivo”; feed | 4 | Lessico canali D-F15; D-F15-R2 requisiti comuni + per canale; D-F08 portali non disponibili | Feed vs pubblicazione diretta; stato per canale | OPEN |
| UXW-007 | Mock firma; white-label | 1+4 | Distinguere disponibile / simulato / non attivo; D-F05 | Nessuna promessa falsa | OPEN |
| UXW-008 | HAL messaggi; care assente | 4+5 | Copy assistenza, HAL Legal, escalation | Utente sa come chiedere aiuto; Legal dichiara fonti e limiti | OPEN |
| UXW-009 | Billing UI | 5 | Copy crediti/piani/soglie | DF-056 comprensibile | OPEN |

Master Plan canonico, sezione 2, rende UXW obbligatorio in C1–C5. C3 resta il custode del lessico.

---

## 7. Osservazioni trasferite / lacune

**Trasferite integralmente:** DF-001…DF-060, UXW-001…UXW-009, regole operative, decisioni, chiusure.

**Non mappate:** nessuna.

**Non verificate da Cursor in UI** (restano UI-OBS): tutti i rilievi di schermata. Cursor non ha riaperto staging.

**CODE-CONFIRMED spot (non dogfood):**
DF-003 default `manual` · DF-005 preferenze visibili anche per seller · DF-006/007 tre percorsi match · DF-024 visura senza debito · DF-027 assenza entità incarico · DF-029 autofill · DF-030 mock · DF-033 due modelli visita · DF-034 token `open_deal_or_feedback` · DF-036 bottone richiede immobile+cliente · DF-038 status grezzo · DF-039 link visita opzionali · DF-048 copy SAM/Flux · UXW-001 Bancone/Modifica cliente.

**HYPOTHESIS (causa non dimostrata):** DF-007 divergenza end-to-end · DF-014 foto · DF-020 conteggio VS · DF-026 URL · DF-035 sezioni vuote · DF-036 perché disabled · DF-040 duplicati deal · DF-044 conteggi MLS · DF-050 archivio vuoto · DF-056 18 vs 0.

**Registro:** persistito in `docs/pre-gtm/`. Non è SoT `memory/`. Ricostruzione dichiarata, non parola per parola delle note storiche D-01–D-60.

**PAM:** SoT corretta in passaggio precedente autorizzato. Questo consolidamento non la modifica. Il delta `PAM_DOGFOOD_VENUE_CORRECTION.md` resta storico e non aggiornato.

---

## 8. Destinazione: intervento oppure motivo di non-intervento

Tutti i DF/UXW hanno una destinazione.

| ID | Non-intervento |
|---|---|
| DF-001 / DF-040 | Nessuna cancellazione/merge finché D-F03 non chiude l’analisi |
| DF-020 | Non riaprire GTM-13; solo verificare il conteggio osservato |
| DF-054 | Non riaprire invite O-P06; resta gap di chiarezza ruoli |
| DF-056 | Non riaprire GTM-06C; resta riconciliazione UI |
| DF-060 | Agente HAL operativo = P3; pre-GTM solo fondatezza + escalation |
| O-P08 | Cosmetico, fuori da questi DF salvo sovrapposizione badge |

---

## 9. Cosa resta fuori da questo passaggio

1. Implementazione codice.
2. Migrazione D-F* in `memory/DECISIONS.md`.
3. Progettazione e verifica fonti HAL Legal DA SVOLGERE. Pulizia operativa staging `manual` non eseguita. Nessuna reindicizzazione HAL.
4. Commit, push, deploy / migrazione `memory/DECISIONS.md`.
5. Implementazione prodotto.

---

## 10. STOP

Nessun codice. Nessun DB. Nessuna SoT. Nessun commit/push/deploy. Dogfooding non ripetuto.

File: `docs/pre-gtm/OMNIA_DOGFOOD_TRACEABILITY_MATRIX.md`

**STOP.**
