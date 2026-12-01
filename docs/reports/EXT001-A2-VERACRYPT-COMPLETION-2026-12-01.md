# Report — Revisione finale runbook A2 VeraCrypt **v1.2**

**Data:** 2026-12-01 Europe/Rome  
**Mandato:** correzione criticità Founder · **nessun** dump/tunnel/Mongo commerciale  
**Runbook SoT:** `docs/ops/EXT001-A2-WINDOWS-VERACRYPT-RUNBOOK.md` **v1.2**

---

## 1. Criticità Founder → correzione

| # | Criticità | Correzione v1.2 |
|---|-----------|-----------------|
| 1 | Dump con rinvio BitLocker / comandi incompleti | §10–13 comandi PowerShell completi, STOP, interruzione; **zero** rinvii BitLocker |
| 2 | `connect` senza project/env | §8 comando obbligatorio con `$RailProject` `$RailEnv` `$RailMongo`; riga **vietata** senza flag |
| 3 | Contraddizione age (dentro vs fuori) | §1: **solo VeraCrypt**; age **fuori scope** EXT-001 A2; niente `V:\keys` |
| 4 | Checklist §9 vs §12 | Checklist = **§14**; auth = **§15**; frase aggiornata a v1.2 |

## 2. Spazio 512 MB

Budget §2: dump+temp+meta+margine ≪ 100 MB vs ~500 MB usable · STOP se `SizeRemaining < 100MB` · **non** ricreare `.hc`.

## 3. Test locali (statici)

| Test | Esito |
|------|--------|
| `railway connect --help` | `--project` `--environment` `--tunnel-only` `-P` presenti |
| Assenza stringa BitLocker reuse / `V:\keys` / age-keygen nel runbook v1.2 | Verificato con ripgrep |
| Assenza URI con credenziali | OK |
| Tunnel/mongodump commerciali | **NON eseguiti** |

## 4. File toccati

- `docs/ops/EXT001-A2-WINDOWS-VERACRYPT-RUNBOOK.md` (v1.2)
- questo report
- `docs/ops/FOUNDER-AUTH-REQUEST-COMMERCIAL-MONGO-COPY.md`
- `docs/ops/EXTERNAL-OPERATIONS-AUTH-REGISTRY.md`

## 5. Verdetto

**A2 PRONTA PER REVISIONE FOUNDER.**  
**NON PRONTA all’esecuzione dump** (serve §14 voci 1–9 + frase §15).

## 6. STOP

Questo mandato **non** autorizza EXT-001 dump.
