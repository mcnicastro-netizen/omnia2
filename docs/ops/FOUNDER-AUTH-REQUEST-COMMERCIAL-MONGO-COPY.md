# RICHIESTA AUTORIZZAZIONE FOUNDER — Copia fresca MongoDB commerciale

**Stato:** IN ATTESA DI APPROVAZIONE ESPLICITA  
**Data:** 2026-11-30 (Europe/Rome)  
**Priorità:** P0 — prima di qualsiasi rollback / restart commerciale  
**Esecutore proposto:** Founder (o operatore da lui designato) — **non** Cloud Agent senza mandato dedicato  

---

## 1. Operazione richiesta

Creare una **copia logica completa e aggiornata** del database MongoDB commerciale:

| Campo | Valore |
|-------|--------|
| Origine | Railway progetto `omnia-api` · servizio Mongo identificato `MongoDB` · DB applicativo **`omnia`** · host privato `mongodb.railway.internal` |
| Volume origine | `mongodb-volume` (non sovrascrivere) |
| Metodo raccomandato | `mongodump --gzip --archive=...` (dump logico completo) |
| Destinazione | Storage **indipendente** dal volume originale (es. Object Storage / disco cifrato esterno / progetto backup dedicato) |
| Alternativa Railway | Snapshot/backup plugin Mongo **aggiuntivo** (non sostituisce il dump off-box; non cancellare il backup esistente ~16g) |

**Non incluso in questa richiesta:** restore su commerciale, restart API, modifica variabili, rollback deploy, accesso agent al DB.

---

## 2. Procedura esatta proposta (da eseguire solo dopo OK Founder)

### 2.A — Preflight (Founder / UI)

1. Confermare in UI: servizio `MongoDB` Online, volume `mongodb-volume`, DB name `omnia`.  
2. Annotare spazio libero sul volume (capienza max 5 GB).  
3. Annotare orario Europe/Rome di inizio.  
4. **Non** riavviare `omnia-api` durante il dump.  
5. **Non** disabilitare scheduler via restart (riesegue lifespan).  

### 2.B — Dump (operatore autorizzato)

```bash
# ESEMPIO — adattare MONGO_URL da Railway Variables UI (non committare, non incollare in chat)
# Preferire connessione privata / tunnel ufficiale Railway se disponibile.

STAMP=$(date -u +%Y%m%dT%H%M%SZ)
OUTDIR="/path/to/OFFBOX_SECURE/$STAMP"   # fuori da mongodb-volume
mkdir -p "$OUTDIR"

mongodump \
  --uri="$MONGO_URL" \
  --db=omnia \
  --gzip \
  --archive="$OUTDIR/omnia-commercial-${STAMP}.archive.gz"

sha256sum "$OUTDIR/omnia-commercial-${STAMP}.archive.gz" \
  | tee "$OUTDIR/omnia-commercial-${STAMP}.sha256"

# Manifest senza segreti
python3 - <<PY
import json, os, time
print(json.dumps({
  "created_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
  "db_name": "omnia",
  "method": "mongodump_archive_gzip",
  "source_service": "MongoDB",
  "source_volume": "mongodb-volume",
  "operator": "FOUNDER_OR_DESIGNEE",
  "note": "No URI/secrets in this file",
}, indent=2))
PY
> "$OUTDIR/MANIFEST.json"
```

### 2.C — Verifica minima (senza restore commerciale)

```bash
# Elenco collection dal dump (read-only sul file)
mongorestore --gzip --archive="$OUTDIR/omnia-commercial-${STAMP}.archive.gz" --dryRun
# oppure, se tool disponibile:
# mongodump --archive=... non elenca; usare restore dry-run / mongo tools inspect
sha256sum -c "$OUTDIR/omnia-commercial-${STAMP}.sha256"
```

### 2.D — Restore di prova (solo ambiente isolato, seconda autorizzazione)

Restore su dogfood/staging **dedicato** — **mai** come primo test sul commerciale.  
Richiede autorizzazione separata.

---

## 3. Collection / completezza

- Obiettivo: **tutte** le collection del DB `omnia` (dump completo).  
- Il backup applicativo JSONL (`BACKUP_COLLECTIONS`) è **parziale** e **non** sostituisce questo dump.  
- Collection note fuori o a rischio di esclusione dal bak app: MLS/Deal/chat, `security_events`, `publishing_catalog`, draft AI, ecc. (vedi `BACKUP_AND_DISASTER_RECOVERY.md`).

---

## 4. Protezione segreti e dati

- Non stampare `MONGO_URL` / password in chat, PR, log agent.  
- Destinazione cifrata at-rest; accesso least-privilege.  
- Nessun upload del dump su repo Git.  
- Retention proposta immediata: conservare dump finché incidente P0 non è chiuso + almeno 30 giorni.

---

## 5. Impatto / durata / costo (stime — da confermare a runtime)

| Voce | Stima |
|------|-------|
| Impatto DB | Lettura sostenuta; possibile aumento latenza — evitare ore di picco |
| Durata | Dipende da size DB (NON MISURATA qui; tipicamente minuti–decine di minuti sotto pochi GB) |
| Spazio | ≤ footprint compresso del DB (volume max 5 GB ⇒ dump compresso tipicamente minore) |
| Costo | Tempo operatore; eventuale storage esterno (da quotare se bucket nuovo) |
| Interruzione sicura | Ctrl+C sul dump lascia DB integro; cancellare solo file dump incompleto |

---

## 6. Verifiche successive all’OK

1. Checksum match.  
2. Dry-run restore / list collections.  
3. Conteggio collection vs aspettative.  
4. Solo dopo: decisione mantenimento vs rollback pianificato.  

---

## 7. Testo di approvazione richiesto al Founder

> **Approvo** l’esecuzione della copia fresca `mongodump` del DB commerciale `omnia` (servizio MongoDB / volume `mongodb-volume`) verso destinazione off-box indipendente, senza restore su produzione e senza restart/redeploy di `omnia-api`, secondo `docs/ops/FOUNDER-AUTH-REQUEST-COMMERCIAL-MONGO-COPY.md`.

Firma / data: ______________________

---

## 8. Cosa Cursor **non** farà finché manca questa firma

- Collegarsi al Mongo commerciale  
- Eseguire `mongodump`  
- Creare snapshot Railway  
- Attivare bucket a pagamento  
- Rollback / restart commerciale  
