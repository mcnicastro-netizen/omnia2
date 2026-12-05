# RICHIESTA AUTORIZZAZIONE — EXT-001 **G2-B-RAIL-RO**

**Stato:** **AUTORIZZATA** (firma Founder chat) · esecuzione **PASS CON LIMITAZIONI** · riconciliazione `EXT001-G2B-RAIL-RO-RECONCILIATION-2026-12-02.md`  
**Prerequisito:** G2-A **PASS CON LIMITAZIONI** (`docs/reports/EXT001-G2A-EVIDENCE-RECONCILIATION-2026-12-02.md`)  
**Baseline repo:** branch `cursor/ciclo2-deep-tenant-isolation-b894` · HEAD `49eeb33`  
**HOLD commerciale:** confermato · rollback **NON raccomandato** allo stato attuale  
**Toshiba / Auth B:** **non toccare** · backup materiale verificato ma **non** PIT dell’incidente

---

## 1. Scopo

Acquisire le evidenze Railway necessarie per ricostruire il deploy commerciale non intenzionale del **30 novembre 2026**, **senza modificare** lo stato remoto.

Obiettivo immediato: chiudere (o restringere) l’incertezza su:

- quale deploy/digest è davvero attivo;
- cosa è successo in boot (seed / indexes / scheduler / orphan);
- se esiste attestazione digest ↔ commit;
- se le condizioni `OMNIA_SEED_*` / `ORPHAN_GC_*` erano presenti **come nomi**.

**Non** è obiettivo di questa auth: decidere rollback, accedere a MongoDB, toccare backup, mutare produzione.

---

## 2. Perimetro autorizzabile

| Campo | Valore |
|-------|--------|
| Progetto | `omnia-api` |
| Environment | `production` |
| Service | `omnia-api` |
| Modalità | **READ-ONLY ASSOLUTO** |
| Host esecutore | PC Founder (WSL2 o UI Railway) · **non** Cloud Agent errato |

### Operazioni consentite (solo lettura)

1. Consultazione **deploy history** nella finestra dell’incidente (e contesto Nov-17 → oggi se necessario al confronto).
2. Acquisizione dei **log** disponibili a partire dalle **10:25 CET del 30 novembre 2026** (finestra primaria ~10:25–12:00 CET; eventuale coda se l’export lo consente senza mutate).
3. Identificazione del **deploy attivo** e del relativo **digest**.
4. Acquisizione degli **identificativi** dei deploy e degli eventi **cancel/redeploy**.
5. Confronto tra **digest commerciale** e **digest staging** (solo metadati pubblici/UI).
6. Verifica del collegamento **digest / immagine / commit**, **esclusivamente se attestabile** (nessuna inferenza).
7. Lettura dei **soli NOMI** delle variabili `OMNIA_SEED_*` e `ORPHAN_GC_*` — **senza** leggere o esportare i **valori**.

### Riferimenti noti da G2-A (da riconciliare, non da dare per chiusi)

| Elemento | Valore storico locale |
|----------|----------------------|
| Deploy SUCCESS | `a6ad51cf…` |
| Digest osservato | `7025abf6…` |
| Intent HEAD | `49e38c3` (**intent**, non SHA runtime attestato) |
| Baseline pre-incidente (da verificare recuperabilità) | `e3b17942` / digest `41fc7f88…` |

---

## 3. Protezioni obbligatorie / divieti

Anche con firma §9:

- Nessun `railway up`.
- Nessun deploy, rollback, restart, redeploy.
- Nessun `railway link` o modifica del progetto/ambiente attivo.
- Nessuna modifica alle variabili (create/update/delete).
- Nessuna lettura o esportazione di password, token, URI, secret o **valori** di variabili.
- Nessun accesso MongoDB (né tunnel, né query, né console via questo ciclo).
- Nessuna modifica a servizi, volumi, networking.
- Nessun remount VeraCrypt / Toshiba / Auth B.
- Nessun commit, push, checkout, fetch, pull.
- Se un’operazione **non** è chiaramente read-only → **STOP** e nuova richiesta al Founder.

Comandi ammessi solo se **dimostrabilmente** non mutativi (es. `railway deployment list`, log RO, status RO, variables **names-only** via UI o flag che non stampano secret). In dubbio: **STOP**.

---

## 4. Scrubbing e report

- Oscurare prima di riportare: password, token, URI Mongo, API key, valori env, PII nei log.
- Consentito riportare: timestamp, deploy ID, digest (hash), status, messaggi di boot **non sensibili**, **nomi** variabili.
- Deliverable: report inline + eventuale file  
  `docs/reports/EXT001-G2B-RAIL-RO-RESULT-YYYY-MM-DD.md`  
  con: timeline · deploy ID · digest · attestazione SHA/commit se disponibile · log boot rilevanti scrubbati · nomi var · evidenze mancanti · matrice test-evidenza-verdetto.

---

## 5. Fuori perimetro (richiedono auth separate)

| ID proposto | Contenuto |
|-------------|-----------|
| `G2-B-MONGO-RO-AGG` | Aggregati Mongo (counts/indexes) · no documenti |
| `G2-B-BAK-UI` | Cronologia backup Railway ~16g |
| `A3-COPY` | Seconda copia fisica `.hc` |
| Auth C / EXT-003 | Restore isolato |
| EXT-004 | Restart / rollback / redeploy produzione |
| EXT-007 | Staging-deep |

---

## 6. Rischio e costo

| Voce | Valutazione |
|------|-------------|
| Rischio mutazione remoto | **Basso** se RO rigoroso · **Alto** se si sbaglia comando |
| Rischio leak secret in chat/report | Medio → mitiga scrub |
| Costo | €0 (+eventuale egress log minimo) |
| Impatto Toshiba | **Nullo** (non toccare) |

---

## 7. Criterio di chiusura di questo ciclo

G2-B-RAIL-RO si chiude quando risultano acquisiti **o** dichiarati non disponibili:

1. Deploy history incidente + ID rilevanti.  
2. Digest del deploy attivo (e confronto con `7025abf6…` se ancora presente).  
3. Log boot nella finestra (o prova di assenza/retention).  
4. Eventi cancel/redeploy con esito.  
5. Nomi `OMNIA_SEED_*` / `ORPHAN_GC_*` (presenti/assenti).  
6. Attestazione digest↔commit **oppure** esplicito **NON ATTESTATO**.

Poi: riconciliazione G2-B (decisionale) — **senza** mutare produzione.

---

## 8. Decisione richiesta al Founder

| Opzione | Effetto |
|---------|---------|
| **Firmare** il testo §9 | Autorizza **solo** G2-B-RAIL-RO come sopra |
| **Non firmare** | Nessuna acquisizione Railway; G2 forensics resta APERTO; HOLD resta |
| Differire | Nessuna azione |

**Cursor non avvia alcun comando Railway** finché §9 non è firmato dal Founder in chat.

---

## 9. Testo di autorizzazione (modello — **non** firmato qui)

Copiare **alla lettera** se il Founder concede G2-B-RAIL-RO:

```
OMNIA — AUTORIZZAZIONE ESPLICITA G2-B-RAIL-RO

Autorizzo esclusivamente le operazioni read-only descritte in
docs/ops/FOUNDER-AUTH-REQUEST-EXT001-G2B-RAIL-RO.md,
limitatamente al progetto omnia-api, environment production, service omnia-api.

Consentito esclusivamente:
- consultazione deploy history e identificativi deploy/cancel/redeploy;
- acquisizione log dal 2026-11-30 10:25 CET in avanti (finestra incidente);
- identificazione deploy attivo e digest;
- confronto digest commerciale vs staging;
- attestazione digest/immagine/commit solo se effettivamente disponibile;
- lettura dei soli NOMI delle variabili OMNIA_SEED_* e ORPHAN_GC_* (mai i valori).

Sono esclusi tutti gli interventi mutativi e ogni accesso MongoDB.
VIETATO: railway up; deploy; rollback; restart; railway link; modifica variabili;
lettura/export di secret o valori env; tunnel/query Mongo; tocco Toshiba/VeraCrypt;
Auth C; restore; commit/push.

Esecutore: Cursor su PC Founder, solo dopo questa firma.
```
