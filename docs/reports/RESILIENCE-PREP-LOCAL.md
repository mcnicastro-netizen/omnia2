# Resilienza e carico — preparazione (pre-GTM)

**Stato:** preparazione locale · **nessun** load su produzione · staging solo con auth  

## Campagna prevista (ambiente sintetico)

- Rampa progressiva → picchi → concorrenza tenant  
- Metriche: throughput, p50/p95/p99, error rate, pool Mongo, CPU/RSS  
- Aree: auth/RBAC, listing, upload, job lunghi, scheduler overlap, rate limit  

## Guardrail script

`scripts/resilience-synthetic-guard.sh` rifiuta URL commerciali noti (`api.omniarealestateecosystem.it`) e richiede `OMNIA_LOADTEST_TARGET` allowlist.

## Verdetto

| Voce | Stato |
|------|-------|
| Capacità traffico dichiarata | **NO** — senza misure |
| Load su prod | **VIETATO** |
| Drill locale/staging | Da autorizzare / eseguire post-G6 |

## Riferimento implementativo

Vedi anche test di isolamento sotto concorrenza concettuale nei unit tenant (`test_ciclo2_*`, `test_w3_http_dual_tenant_mongo.py`). Non equivalgono a load test.
