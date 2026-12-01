# Report — Fix finale runbook A2 VeraCrypt **v1.3**

**Data:** 2026-12-01 Europe/Rome  
**Base:** v1.2 @ `72456ff` · **nessun** tunnel/dump/Mongo commerciale in questo ciclo  

---

## 1. Correzioni bloccanti

| # | Problema | Fix v1.3 |
|---|----------|----------|
| 1 | `mongorestore --dryRun` senza host/port → default `localhost:27017` (tunnel) | §11: comando implicito **VIETATO**; L2a SHA offline; L2b dryRun su **27018 locale** esplicito; fallback tunnel solo con host/port/user espliciti; lab: dryRun → `0 document(s) restored` |
| 2 | Due Mongo; anti-API insufficiente | §7.3: nome servizio = reference `${{Servizio.MONGO_URL}}` su `omnia-api` + check host; STOP se non dimostrabile |
| 3 | Checklist preflight prima di firma dump | §14 A/B/C · §15 **Auth A** ≠ **Auth B** |

Altri: path installer VeraCrypt via `Get-ChildItem`; budget 15 MB etichettato **STIMA**; MANIFEST con `ConvertTo-Json` completo.

## 2. Test locali

| Test | Esito |
|------|--------|
| mongorestore --dryRun su archive di lab | exit 0 · `0 document(s) restored` · count DB invariato |
| Default host docs MongoDB | localhost:27017 |
| `railway connect --help` | `--project` `--environment` |
| Accesso commerciale | **NON eseguito** |

## 3. File

- `docs/ops/EXT001-A2-WINDOWS-VERACRYPT-RUNBOOK.md` v1.3  
- questo report  
- `docs/ops/FOUNDER-AUTH-REQUEST-COMMERCIAL-MONGO-COPY.md`  
- `docs/ops/EXTERNAL-OPERATIONS-AUTH-REGISTRY.md`  

## 4. Verdetto

**A2 PRONTA PER REVISIONE FOUNDER** (documentazione).  

**NON PRONTA** per autorizzare il dump (Auth B).  
**Auth A non concessa** da questo ciclo — da valutare separatamente.

## 5. STOP

Nessuna operazione commerciale autorizzata o eseguita.
