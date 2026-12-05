# Report test RBAC (#249) e tenant isolation (#250) — locale

**Data:** 2026-11-30 Europe/Rome  
**Branch:** `cursor/ciclo2-deep-tenant-isolation-b894`  
**Merge:** non eseguito  

## Comando

```bash
cd backend && .venv/bin/python -m pytest \
  tests/test_backup_scope.py \
  tests/test_members_page_contract.py \
  tests/test_ciclo2_deep_tenant_isolation.py \
  tests/test_rbac_membership_role_matrix.py -q
```

## Risultato

**40 passed** (log: `/opt/cursor/artifacts/mandato-unico-pytest.log`)

### Copertura esercitata

| Area | Esito |
|------|-------|
| Membership role dual-write + audit + revoke session | PASS |
| Suspend / unsuspend / self+owner guards | PASS |
| Branch admin denied role change | PASS |
| Cross-org member 404 | PASS |
| B01 active membership bind | PASS |
| `security_events` anti-forgery | PASS |
| MLS Deal/Visit/Collab/Chat outsider 404 | PASS |
| AI draft / video download fail-closed | PASS |
| MembersPage FE contract (testid + endpoints) | PASS |
| Backup DR critical collections in scope | PASS |

## Non dichiarato

- Isolamento su staging/prod  
- E2E browser MembersPage  
- Capacità carico  
- Chiusura G4 formale (resta “in avanzamento” finché suite ampia + staging auth)  
