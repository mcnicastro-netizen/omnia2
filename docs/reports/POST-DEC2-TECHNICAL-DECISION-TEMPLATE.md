# Decisione tecnica post–DEC-2 (TEMPLATE — da compilare dopo il preflight)

**Stato:** VUOTO — in attesa del blocco `DEC-2 PREFLIGHT RESULT` dal Founder.  
**Nessuna operazione autorizzata da questo template da solo.**

## Input (da preflight)

| Campo | Valore |
|-------|--------|
| mongod_version | _TBD_ |
| topology | _TBD_ |
| collection_count_omnia | _TBD_ |

## Ramo A — se `replica_set`

| Voce | Contenuto da redigere |
|------|------------------------|
| Proposta | Mode A: `mongodump --oplog` (full, senza `--db`) + restore con `--oplogReplay` in EXT-003 |
| Garanzie | Candidata L4 sul momento di fine dump; **non** = restore dimostrato finché manca EXT-003 |
| Limiti | Ops vietate durante dump (renameCollection, ecc. per docs Tools); size maggiore (istanza) |
| Impatto | Lettura + cattura oplog; no restart richiesto |
| Auth successiva | Firma Mode A + (separata) creazione A1 se upload R2 + EXT-003 restore isolato |

## Ramo B — se `standalone`

| Voce | Contenuto da redigere |
|------|------------------------|
| Mode A | **Non disponibile** |
| Mode B | Solo PASS-P0 L1–L3 con gap L4 esplicito (DEC-1 consapevole) |
| Alternativa L4 | EXT-002 snapshot Railway (valutare coerenza piattaforma) · **non** EXT-001C di default |
| Impatto EXT-002 | Auth dedicata; non cancellare backup ~16g; verify procedura |
| Impatto EXT-001C | Alto — fuori scope finché non chiesto |

## Chiusura

Raccomandazione Cursor: _TBD_  
Auth richiesta successiva: _TBD_  
**STOP** fino a nuova autorizzazione esplicita.
