# EXT-001 A2 — Auth A Preflight Result

**Data:** 2026-12-01 Europe/Rome  
**Runbook:** `docs/ops/EXT001-A2-WINDOWS-VERACRYPT-RUNBOOK.md` **v1.4 FINAL** @ `0ad51ec`  
**Esecutore:** Cursor Cloud Agent (mandato Auth A Founder)  
**Verdetto:** **AUTH A PASS**

---

## Perimetro rispettato

| Operazione | Stato |
|------------|-------|
| Identità progetto/env/Mongo | Eseguita |
| Tunnel temporaneo `--tunnel-only` | Aperto e **chiuso** |
| mongosh RO | Eseguita |
| mongodump / mongorestore | **Non** eseguiti |
| Toshiba / VeraCrypt | **Non** toccati |
| Auth B / Auth C | **Non** avviate |
| Mutazioni Railway | **Nessuna** |

---

## Identità

| Campo | Valore verificato |
|-------|-------------------|
| Project | `omnia-api` (UUID da `RAILWAY_PROJECT_ID`, non staging `23ad930c…`) |
| Environment Railway | **`production`** (docs storici dicevano `produzione` — stesso env commerciale, nome EN) |
| Servizi Mongo presenti | `MongoDB`, `MongoDB-mkOx` (docs: `MongoDB-mkDx` — **nome reale mkOx**) |
| `omnia-api` `MONGO_URL` unrendered | `${{MongoDB.MONGO_URL}}` |
| `$RailMongo` | **`MongoDB`** |
| Private host | `mongodb` + `.railway.internal` |

---

## Evidenze mongosh (no secret)

| Controllo | Evidenza | Gate |
|-----------|----------|------|
| Versione | **8.0.38** | PASS |
| Topologia | **standalone** (`setName` = null) | PASS |
| `isWritablePrimary` | true (standalone) | informativo |
| DB `omnia` | presente | PASS |
| Collection count | **57** | PASS |
| dataSize | **10 768 436** byte (~10,27 MiB) | PASS (~1e7) |
| storageSize | 9 637 888 | informativo |
| objects | 1 945 | informativo |

Nomi collection: artifact `auth-a-collection-names.txt` / JSON evidence (57 nomi).

---

## Tunnel

- Comando: `railway connect MongoDB --project <UUID> --environment production --tunnel-only -P 27017`
- Bind locale: `127.0.0.1:27017`
- Chiusura: **confermata** (Ctrl+C · port rilasciata · `TUNNEL_EXIT` registrato)
- Log tunnel: scrubbati (URI/password rimossi)

---

## Anomalie / note

1. Env name Railway = `production` ≠ label storica `produzione`.  
2. Secondo servizio = `MongoDB-mkOx` ≠ `MongoDB-mkDx` in alcuni docs.  
3. Locale: `mongod` dogfood su `:27017` temporaneamente fermato per liberare la porta del tunnel; riavviato dopo.  
4. OpenSSH client assente sull’immagine → binario estratto user-local (necessario al tunnel).  
5. Residuo: password mongosh breve in argv processo (non loggata).  
6. **Auth B non autorizzata** — nessun dump.

---

## Verdetto

**AUTH A PASS**

Auth B resta **non concessa**. Richiesta dedicata (senza dump):  
`docs/ops/FOUNDER-AUTH-REQUEST-EXT001-A2-AUTH-B.md`. Non rifare Auth A.
