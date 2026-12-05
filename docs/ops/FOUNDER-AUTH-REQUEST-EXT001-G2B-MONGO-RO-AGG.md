# RICHIESTA AUTORIZZAZIONE — EXT-001 **G2-B-MONGO-RO-AGG**

**Stato:** **AUTORIZZATA** (firma Founder chat 2026-12-02) · esecuzione in corso / da chiudere con report risultato · Toshiba **non** toccare  
**Prerequisiti:**  
- G2-A **PASS CON LIMITAZIONI**  
- G2-B-RAIL-RO **PASS CON LIMITAZIONI** (`docs/reports/EXT001-G2B-RAIL-RO-RECONCILIATION-2026-12-02.md`)  
**Baseline repo:** branch `cursor/ciclo2-deep-tenant-isolation-b894` · HEAD `49eeb33`  
**HOLD commerciale:** **CONFERMATO** · rollback **NON raccomandato** allo stato attuale  
**Toshiba / Auth B / VeraCrypt:** **non toccare**  
**Forensics G2:** **APERTA** (Railway RO chiuso; impatto dati non chiuso)

---

## 1. Scopo

Restringere l’incertezza sull’**impatto dati** del deploy commerciale `a6ad51cf…` (30 novembre 2026) mediante **sole verifiche aggregate read-only** sul database commerciale `omnia`.

Obiettivo: produrre conteggi e metadati indici confrontabili (dove possibile) **senza** leggere documenti, PII, credenziali o contenuti commerciali.

**Non** è obiettivo di questa auth: dichiarare integrità CRM/wallet/billing; rollback; restore; Auth C; toccare backup Railway UI; mutare produzione.

---

## 2. Perimetro autorizzabile

| Campo | Valore |
|-------|--------|
| Progetto Railway | `omnia-api` (`1b31e62e-7ba7-4082-b643-72d221ee7fbe`) |
| Environment | `production` |
| Servizio Mongo | **`MongoDB`** (non `MongoDB-mkOx`) — come Auth A / DEC-2 |
| Database | `omnia` |
| Modalità | **READ-ONLY · AGGREGATI · NO DOCUMENT EXPORT** |
| Host esecutore | PC Founder (WSL2) · tunnel solo se necessario e già nel modello Auth A **senza** dump |

### Operazioni consentite (solo dopo firma §9)

1. Consultazione **read-only** dei metadati del database (`db.stats`, topologia già nota, elenco **nomi** collection).  
2. **Conteggio** documenti per collection (`countDocuments` / equivalente aggregato count) **senza** proiezione di documenti.  
3. Metadati / statistiche **indici** (`getIndexes`, eventuali `collStats` limitati a size/count/indexSizes — **senza** sample documenti).  
4. Focus collection rilevanti (nomi da elenco SoT / AUTH-NAMES-57, senza dump):  
   - Users / Admin → tipicamente `users`  
   - Membership / Representation → `memberships`, eventuali correlate RBAC  
   - CommercialCustomer → `commercial_customers`  
   - Wallet / movimenti → `credit_wallets`, `credit_ledger`, `cc_credit_wallets`, `cc_credit_ledger`, `credit_lots`, `credit_allocations`  
   - Subscription / Billing → `subscriptions`, `invoices`, `payment_transactions`, `plan_catalog_versions`  
   - Listing / Property → `properties`, correlate listing  
   - Richieste / trattative / visite → `client_requests`, `deals`, `mls_visits`, chat MLS se presenti  
   - Publishing catalog → `publishing_catalog` (atteso allineamento con log `update=15` **solo come metadato count**, non come prova di quali 15)  
   - Trash / orphan **solo se** collection identificabili per **nome** senza leggere documenti  
5. Confronto con baseline storiche **solo** se esistono evidenze attendibili e confrontabili già in repo/report (es. Auth A `dataSize`, DEC-2 conteggio 57 coll.). Dichiarare esplicitamente i confronti **impossibili**.

### Canale tecnico ammissibile (se firmato)

- Tunnel Railway verso servizio **`MongoDB`** in sola connessione locale `127.0.0.1`, oppure console RO Founder, **senza** `mongodump` / `mongorestore`.  
- Comandi `mongosh` limitati a: `show collections` / `getCollectionNames`, `countDocuments({})`, `getIndexes()`, `db.stats()`, `collStats` campi non-document.  
- **Vietato** stampare URI con credenziali; usare env/prompt già collaudati in Auth A senza eco secret in report.

Se un comando non è dimostrabilmente read-only (es. write concern side-effect, createIndex implicito, aggregation con `$out`/`$merge`) → **STOP**.

---

## 3. Esclusioni assolute

Anche con firma §9:

- Nessuna lettura o esportazione di **documenti** (find, aggregate che ritorna docs, `$sample`, ecc.).  
- Nessun dump, restore, Auth C.  
- Nessuna scrittura: insert / update / delete / replace / findAndModify.  
- Nessun `createIndex` / `dropIndex` / `reIndex` / compact / collMod mutativo.  
- Nessuna query applicativa OMNIA (HTTP API) e nessuna procedura di manutenzione.  
- Nessuna modifica Railway, variabili, secret.  
- Nessun accesso Toshiba / VeraCrypt / remount Auth B.  
- Nessun commit, push, merge, deploy, restart, rollback.  
- Nessuna estensione a `MongoDB-mkOx` senza nuova auth.  
- Nessuna acquisizione staging.

---

## 4. Requisiti di sicurezza e interpretazione

- Verificare **prima** ogni comando e la modalità RO.  
- Output limitato a: nomi collection, conteggi, sizes aggregati, nomi/opzioni indici (no valori documento).  
- Non stampare URI, password, token, email, P.IVA, contenuti listing.  
- **Non** dedurre integrità da un conteggio corrente isolato.  
- `publishing_catalog` count ≠ prova di quali 15 update; confrontare solo se baseline count storica esiste.  
- Assenza di delta dimostrabile ≠ “nessun danno”.  
- Scrub obbligatorio in report.

---

## 5. Baseline storiche confrontabili (già note — incomplete)

| Evidenza | Cosa offre | Limite |
|----------|------------|--------|
| DEC-2 / AUTH-NAMES-57 | 57 collection · standalone 8.0.38 | Nomi sì; counts per coll. **non** necessariamente completi in SoT |
| Auth A 2026-12-01 | `dataSize` 10768436 · 57 coll. | **Post**-incidente; non baseline 30-nov pre-deploy |
| Auth B Mode B | Archive non-PIT | **Non** usare come count live; non aprire in questo ciclo |
| Log G2-B | catalog `update=15` | Mutazione catalogo; non count storico |

Confronti **pre-incidente (29/30-nov mattina)** su counts: tipicamente **IMPOSSIBILI** salvo artefatti Founder non ancora in perimetro.

---

## 6. Deliverable (se autorizzata)

| Artefatto | Dove |
|-----------|------|
| Report risultato | `docs/reports/EXT001-G2B-MONGO-RO-AGG-RESULT-YYYY-MM-DD.md` |
| Report inline | chat Founder |
| Registry | riga esito + limitazioni |

Contenuto minimo: comandi RO · collection · conteggi/stats · limiti · matrice collection/evidenza/confronto/verdetto · valutazione separata CRM / wallet / billing / altro.

---

## 7. Rischio e costo

| Voce | Valutazione |
|------|-------------|
| Rischio mutazione DB | **Basso** se RO rigoroso · **Alto** se comando errato |
| Rischio leak PII | Basso se no document export |
| Costo | €0 (+egress tunnel minimo) |
| Impatto Toshiba | **Nullo** |

---

## 8. Decisione richiesta al Founder

| Opzione | Effetto |
|---------|---------|
| **Firmare** §9 | Autorizza **solo** G2-B-MONGO-RO-AGG come sopra |
| **Non firmare** | Nessuna query Mongo; impatto dati resta **NON VERIFICABILE** |
| Differire | Nessuna azione |

**Cursor non apre tunnel né esegue mongosh aggregati** finché §9 non è firmato in chat.

---

## 9. Testo di autorizzazione (modello — **non** firmato qui)

Copiare **alla lettera** se il Founder concede G2-B-MONGO-RO-AGG:

```
OMNIA — AUTORIZZAZIONE ESPLICITA G2-B-MONGO-RO-AGG

Autorizzo esclusivamente le operazioni read-only aggregate descritte in
docs/ops/FOUNDER-AUTH-REQUEST-EXT001-G2B-MONGO-RO-AGG.md,
limitatamente al progetto omnia-api, environment production,
servizio MongoDB (non MongoDB-mkOx), database omnia.

Consentito esclusivamente:
- metadati DB e nomi collection;
- countDocuments (o equivalente) senza restituire documenti;
- getIndexes / collStats aggregati senza sample documenti;
- confronto solo con baseline storiche già documentate e confrontabili.

VIETATO: lettura/export documenti; dump; restore; Auth C; insert/update/delete;
createIndex/dropIndex; query applicative mutative; modifica Railway/variabili;
Toshiba/VeraCrypt; commit/push/deploy; accesso a MongoDB-mkOx o staging.

Esecutore: Cursor su PC Founder, solo dopo questa firma.
Accetto che i conteggi correnti non dimostrano da soli l'integrità commerciale.
```

---

## 10. Dopo questa auth (fuori perimetro)

| ID | Contenuto |
|----|-----------|
| G2-B-BAK-UI | Cronologia backup Railway |
| A3-COPY | Seconda copia fisica `.hc` |
| Valutazione recuperabilità / EXT-004 | Solo dopo evidenze |
| Auth C | Restore isolato — auth dedicata |
