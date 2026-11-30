# Registro autorizzazioni e operazioni esterne

**Regola:** nessuna operazione esterna fuori perimetro senza riga firmata (Founder).  
**Aggiornato:** 2026-11-30 Europe/Rome

| ID | Data (Europe/Rome) | Operazione | Ambiente | Dati | Rischio | Costo | Auth Founder | Eseguito | Esito |
|----|--------------------|------------|----------|------|---------|-------|--------------|----------|-------|
| EXT-001 | 2026-11-30 | `mongodump` off-box DB `omnia` (v2 pre-firma) | Commerciale Mongo | Tutte le collection `omnia` | Latenza; non-PIT se Mode B | A1 R2 ~$0,08/mese o A2 €0 | **IN ATTESA firma v2** | No | Pre-sign report OK; no exec |
| EXT-002 | — | Snapshot Railway Mongo aggiuntivo | Commerciale | Volume `mongodb-volume` | Basso se non overwrite | Piano Railway | Non richiesta | No | — |
| EXT-003 | — | Restore drill isolato da dump | Isolato / dogfood | Copia dump | Basso | Compute | Post-EXT-001 | No | — |
| EXT-004 | — | Restart / redeploy / rollback `omnia-api` | Commerciale API | Runtime | Alto (scheduler/seed) | — | Vietato pre-G1 | No | — |
| EXT-005 | — | Merge PR #249 / #250 | GitHub | Codice | Medio | — | Vietato in mandato | No | — |
| EXT-006 | — | Stripe Live / email reali | Commerciale | Clienti | Alto | — | Vietato | No | — |
| EXT-007 | — | Staging-deep deploy isolato | Staging `23ad930c…` | Sintetici | Medio | — | Da richiedere | No | — |

### Perimetro già autorizzato (mandato 2026-11-30)

Analisi locale · branch/commit · implementazioni/test locali · docs · push · verifiche read-only esterne · staging sintetico solo se isolato e ulteriormente pin-checked.

### Template nuova richiesta

1. Operazione esatta  
2. Ambiente + project/service ID  
3. Dati coinvolti  
4. Rischio  
5. Costo  
6. Verifica  
7. Rollback / interruzione  
