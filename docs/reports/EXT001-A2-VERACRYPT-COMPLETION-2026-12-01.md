# Report — Completamento tecnico EXT-001 A2 VeraCrypt (solo preparazione)

**Data:** 2026-12-01 Europe/Rome  
**Mandato:** completare runbook · **nessun** dump/tunnel/Mongo commerciale/Railway mutativo  
**Runbook:** `docs/ops/EXT001-A2-WINDOWS-VERACRYPT-RUNBOOK.md` **v1.1**

---

## 1. Stato iniziale

- Contenitore Founder già creato (`omnia-ext001.hc` 512 MB, NTFS interno, smontato).  
- Runbook v precedente (commit `084f2c3`) analitico ma incompleto per Founder non tecnico (rinvii vaghi, `railway link`, age con chiave nello stesso volume, poca enfasi anti-progetto-sbagliato).

## 2. Modifiche effettuate

| File | Azione |
|------|--------|
| `docs/ops/EXT001-A2-WINDOWS-VERACRYPT-RUNBOOK.md` | Riscritto v1.1: fasi 2–11, STOP, checklist, auth phrase, anti-link, password prompt, age offline-only |
| `docs/ops/FOUNDER-AUTH-REQUEST-COMMERCIAL-MONGO-COPY.md` | Punta a v1.1 + gate frase |
| `docs/ops/EXTERNAL-OPERATIONS-AUTH-REGISTRY.md` | Riga EXT-001-A2V aggiornata |
| Questo report | Nuovo |

## 3. Test eseguiti (solo locali / statici)

| Test | Risultato |
|------|-----------|
| `railway connect --help` | Conferma `--project`, `--environment`, `--tunnel-only`, `-P` |
| `railway status --help` | Conferma status esplicito senza link |
| `mongodump --help` / docs MongoDB | Password prompt se manca `--password`; URI con password sconsigliato (ps) |
| Docs VeraCrypt Digital Signatures | Metodi X.509 / PGP / alternativa `Get-AuthenticodeSignature` |
| Connessione Mongo commerciale | **NON eseguita** |
| Tunnel / mongodump | **NON eseguiti** |

## 4. Punti di sicurezza chiave recepiti

1. **Niente `railway link` / `up`** — solo `connect`/`status` con `--project` + `--environment`; servizio **MongoDB** non API.  
2. **Password** solo al prompt `mongosh`/`mongodump` — mai in URI/argv/file/repo.  
3. **age**: non raccomandato con privata dentro lo stesso `.hc`; A2 primario = VeraCrypt; age solo con privata offline.  
4. **Firma installer**: non dichiarata verificata; procedura alternativa in §2.1.  
5. **Preparazione contenitore ≠ auth dump** — frase gate §13.

## 5. Verdetto

**A2 PRONTA PER NUOVA REVISIONE FOUNDER.**  
**NON PRONTA all’esecuzione dump** senza checklist 1–9 + firma §13.

## 6. STOP

Nessun dump autorizzato da questo mandato.
