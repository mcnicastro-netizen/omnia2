# EXT-001 — Verifica pre-firma (NESSUNA ESECUZIONE)

**Data:** 2026-11-30 Europe/Rome  
**Branch:** `cursor/ciclo2-deep-tenant-isolation-b894`  
**Mandato:** documentale + read-only · **STOP** a fine report  

---

## Matrice requisito / evidenza / esito

| # | Requisito | Evidenza | Esito |
|---|-----------|----------|-------|
| 1 | Procedura EXT-001 eseguibile senza ambiguità | Revisione v1 → riscrittura **v2** con destinazione, mode A/B, abort, anti-leak | **PASS (documentale)** — v1 era troppo generica |
| 2 | Destinazione off-box concreta | A1 Cloudflare R2 WEUR `omnia-dr-commercial` · A2 disco Founder cifrato · costi listino | **PASS proposto** — bucket **non** creato (no acquisto) |
| 3 | Metodo auth/esecuzione senza segreti | Founder + Database Tools + `MONGO_URL` da UI; placeholder only | **PASS documentale** |
| 4 | Coerenza mongodump vs write concorrenti | Docs MongoDB Tools: `--oplog` vs `--db`; scheduler OMNIA possono scrivere | **PASS con limiti** — Mode B non-PIT se standalone; topologia **NON VERIFICATA** |
| 5 | Integrità / completezza / restore isolato | checksum + dry-run + EXT-003 drill | **PASS procedura** — restore non eseguito (corretto) |
| 6 | Abort + temp files | Ctrl+C sicuro; shred incompleti; unset URI | **PASS documentale** |
| 7 | Anti-leak repo/log/CI/artifacts | `.gitignore` rafforzato; divieti path | **PASS parziale** — enforcement operativo resta sul Founder |
| 8 | Distinzione bak app vs mongodump | `backup_scope.py` / DR_CRITICAL vs dump completo | **PASS** |
| 9 | Staging deployments post-`railway link` | GraphQL RO progetto staging | **PASS read-only** — nessun deploy nuovo nella finestra link |

---

## Staging — evento `railway link` (solo lettura)

| Campo | Valore |
|-------|--------|
| Progetto | `omnia-api-staging` `23ad930c-5061-4d8a-924c-30796f6d80d2` |
| Metodo | GraphQL `deployments` read-only · **nessun** `railway up` |
| Deploy più recente in lista | `d22253a3-…` **SUCCESS** · **2026-11-30 10:37:21 CET** (09:37 UTC) |
| Finestra link accidentale | ~**11:15–12:25 CET** stesso giorno |
| Deploy creati in quella finestra (top-10 API) | **Nessuno** |
| Verdetto agent | Link **non** ha prodotto un nuovo deployment visibile |
| Residuo | Conferma Founder in UI **Distribuzioni** (lista API senza `serviceId` filtrato; meta commit/digest spesso null) |

Artifact: `/opt/cursor/artifacts/ext001-staging-deployments-ro.json`

---

## Comando previsto (segreti = placeholder)

Vedi EXT-001 v2 §4.B — Mode B default:

```bash
mongodump --uri="$MONGO_URL" --db=omnia --gzip \
  --archive="$OUTDIR/omnia-commercial-${STAMP}.archive.gz"
```

---

## Destinazione e costi

| Opzione | Costo stimato | Note |
|---------|---------------|------|
| A1 R2 WEUR | ~$0,015/GB-mese (≤5 GB ≈ **$0,08/mese**), egress $0 | Richiede creazione bucket se assente |
| A2 disco cifrato Founder | **€0** | SPOF dispositivo; ok per P0 immediato |

Nessun servizio attivato in questo ciclo.

---

## Rischi residui (espliciti)

1. Topologia Mongo commerciale (RS vs standalone) **NON VERIFICATA** → Mode A forse impossibile.  
2. Mode B = dump **non** point-in-time sotto write scheduler.  
3. Size/durata dump **NON MISURATE**.  
4. `BACKUP_ROOT` commerciale persistente: **NON VERIFICATO**.  
5. Integrità CRM bit-a-bit: **NON VERIFICATA** (serve dump + analisi post-G1).  
6. Staging UI: conferma umana consigliata oltre GraphQL.  
7. Attivazione bucket R2 = costo/contratto minimo — solo se firmato in A1.

---

## Esito pre-firma

**EXT-001 v2 è pronto per firma Founder** con scelta A1 e/o A2 e accettazione Mode B.  
**Nessuna esecuzione** fino a nuova autorizzazione esplicita post-firma.

P0 resta **aperto**. G1 resta **BLOCCATO**. Nessun merge #249/#250. Nessun rollback.
