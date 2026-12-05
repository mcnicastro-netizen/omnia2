# REPORT — G2-B Preservation + Cleanup Execution V1

Data locale: 2026-12-03  
Autorizzazione: `OMNIA — AUTORIZZAZIONE ESPLICITA — PRESERVAZIONE E CLEANUP G2-B`  
**probe_debug.sh: NON eseguito**

---

## Verdetto

### PRESERVATION + CLEANUP PASS — PROBE READY FOR SEPARATE AUTHORIZATION

Tutte le fasi A–F: **PASS**.  
12/12 preservati e verificati; sorgente assente; destinazione integra; nessuno scope violation.

---

## Fase A — Integrità script

| Script | Tipo | SHA-256 | Atteso | Esito |
|--------|------|---------|--------|-------|
| `preserve_cleanup_g2b_v1.py` | file regolare | `ec1a065f2f0fc96ecfddf7ec696dd750177b820cf783b1a63b79a58038fa507e` | uguale | **MATCH** |
| `test_preserve_cleanup_g2b_v1.py` | file regolare | `eab357473070a65dc8646783c09c622c3d5e8a470d4bc7728b179462f2aae7b2` | uguale | **MATCH** |

**PHASE_A PASS**

---

## Fase B — PLAN

Comando:
```text
wsl python3 /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/preserve_cleanup_g2b_v1.py --plan
```
Exit code: **0**

Evidenza:
- `src=/tmp/g2b-mongo-v4`
- `dst=/tmp/g2b-mongo-v4-preserved`
- `dst_exists=no`
- `files=12`
- 12 FILE con size/hash coincidenti all’inventario
- `PLAN_OK`
- Nessuna scrittura/cancellazione

**PHASE_B PASS**

---

## Fase C — PRESERVE

Comando:
```text
wsl python3 /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/preserve_cleanup_g2b_v1.py --preserve
```
Exit code: **0**

Output: 12 righe `PRESERVED <name>` + `PRESERVE_OK count=12`

**PHASE_C PASS**

---

## Fase D — Verifica indipendente (pre-cleanup)

| Controllo | Esito |
|-----------|-------|
| SRC presente, 12 file regolari, no symlink | PASS |
| DST presente, 12 file regolari, no symlink | PASS |
| Set nomi esatto (no extra/missing) | PASS |
| 12/12 hash SRC = manifest | PASS |
| 12/12 hash DST = manifest = SRC | PASS |

### Tabella file (hash originale = preservato = manifest)

| File | Hash | SRC | DST |
|------|------|-----|-----|
| `baseline_after.txt` | `69a0e708…1a8f` | MATCH | MATCH |
| `baseline_before.txt` | `69a0e708…1a8f` | MATCH | MATCH |
| `last_probe_meta.txt` | `7330f533…d301` | MATCH | MATCH |
| `log_stderr.txt` | `e3b0c442…b855` | MATCH | MATCH |
| `log_stdout.txt` | `63b961d5…3fdb` | MATCH | MATCH |
| `runner.log` | `63b961d5…3fdb` | MATCH | MATCH |
| `sample_bad_agg.js` | `0598c8cd…9516` | MATCH | MATCH |
| `scrub_selftest.txt` | `9bd203f7…75ba` | MATCH | MATCH |
| `scrub_unit.out` | `a6c9fee3…4b86` | MATCH | MATCH |
| `suite_results.tsv` | `3b179054…ee7a` | MATCH | MATCH |
| `suite_summary.txt` | `af009521…ed6f` | MATCH | MATCH |
| `suite_transcript.txt` | `10fdb223…031f` | MATCH | MATCH |

**PHASE_D PASS**

---

## Fase E — CLEANUP

Comando:
```text
wsl python3 /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/preserve_cleanup_g2b_v1.py --cleanup --i-confirm-cleanup
```
Exit code: **0**

Evidenza: 12× `REMOVED <name>` + `CLEANUP_OK preserved_intact=yes src_absent=yes`  
Unica operazione distruttiva: procedura V1 (no `rm -rf` manuale).

**PHASE_E PASS**

---

## Fase F — Verifica finale

| Controllo | Esito osservato |
|-----------|-----------------|
| `/tmp/g2b-mongo-v4` assente | **True** |
| `/tmp/g2b-mongo-v4-preserved` presente, dir, non symlink | **True** |
| Destinazione esattamente 12 file | **True** |
| 12/12 SHA-256 = manifest | **True** |
| Nessun symlink/speciale in DST | **True** |
| Script V1 hash invariati | **True** |

**PHASE_F PASS**

---

## Conferme di perimetro

- `probe_debug.sh`: **non eseguito**
- helper/runner/suite V4: **non eseguiti**
- Railway/Mongo/rete/SSH/`.env`/Toshiba/Git: **nessun accesso**
- Script V1: **non modificati**
- Destinazione preservata: **non cancellata**
- Nessuna operazione fuori da SRC/DST autorizzati

---

## Anomalie / limiti

Nessuna anomalia operativa.  
Limite residuo: l’esecuzione del probe resta **non autorizzata** da questo report (fase successiva Founder).

---

### PRESERVATION + CLEANUP PASS — PROBE READY FOR SEPARATE AUTHORIZATION
