# DEC-2 — Stato: in attesa preflight Founder

**Data:** 2026-11-30 Europe/Rome  
**Decisione:** DEC-2 autorizzata (solo preflight topologia/versione)  
**EXT-001 dump:** **NON firmato**  
**Esecuzione agent:** nessuna connessione Mongo · nessun dump · nessun bucket  

## Istruzioni operative Founder

→ `docs/ops/FOUNDER-PREFLIGHT-MONGO-TOPOLOGY-DEC2.md`

## Cosa farà Cursor al ricevimento del template §D

| Se topology = | Decisione tecnica preparata (solo documento) |
|---------------|-----------------------------------------------|
| `replica_set` | Proposta Mode A (`--oplog`) + limiti + auth; L4 completa solo post EXT-003 restore |
| `standalone` | Mode A esclusa; quadro Mode B (PASS-P0) vs EXT-002 L4-alternativa; **EXT-001C non proposto come default** |
| Ambiguo / errore | Chiedere chiarimento non sensibile; nessun dump |

## Registro auth

`EXTERNAL-OPERATIONS-AUTH-REGISTRY.md` → EXT-001 stato **DEC-2 preflight only**.

## Stop

Attendere blocco `DEC-2 PREFLIGHT RESULT` dal Founder · poi decisione documentata · **nuova auth** prima di qualsiasi operazione.
