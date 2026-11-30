# Decisione tecnica post–DEC-2 (COMPILATA)

**Stato:** Compilata 2026-11-30 Europe/Rome dopo preflight Founder.  
**SoT esteso:** `docs/reports/DEC2-DR-STRATEGY-DECISION-2026-11-30.md`  
**Nessuna operazione autorizzata da questo documento da solo.**

## Input (preflight)

| Campo | Valore |
|-------|--------|
| mongod_version | **8.0.38** |
| topology | **standalone** |
| collection_count_omnia | **57** |
| replica_set_name_present | **no** |
| writablePrimary | **true** (≠ RS) |

## Ramo applicato — standalone

| Voce | Contenuto |
|------|-----------|
| Mode A | **Non disponibile** sullo stato attuale |
| Mode B | Protezione PASS-P0 L1–L3 con gap L4 — candidata **EXT-001** post-firma |
| Alternativa L4 near-term | **EXT-002** snapshot Railway da validare con restore; **non** EXT-001C |
| Futuro Mode A | Solo dopo mandato conversione RS + PoC staging |
| Raccomandazione | **Strategia D ibrida** (B off-box + C infra + EXT-003) — **non certificata** |

## Auth successive (richiedono firma Founder)

1. EXT-001 Mode B + A1 (o A2 bridge)  
2. EXT-002 snapshot/schedule  
3. EXT-003 restore isolato  
4. (Opzionale, separato) Mandato RS  

**STOP** fino a nuova autorizzazione esplicita.
