#!/usr/bin/env python3
from pathlib import Path
import hashlib

text = r'''# REPORT — G2-B V5.1.2 FIFO/TOCTOU Remediation

Data locale: 2026-12-04  
Ambiente: Ubuntu WSL, Python 3.10.6  
Mandato: micro-fix locale V5.1.2 — **nessuna installazione, nessun probe, nessun mongosh**

Baseline immutabile: V5.1.1 (e precedenti) **non modificati**.

---

## 1. Verdetto finale

### PASS

**Lacuna FIFO/TOCTOU (hang su sostituzione tra `lstat` e `open`) eliminata e dimostrata con test avversariali reali.**

| Voce | Esito |
|------|-------|
| Suite isolata V5.1.2 | **Ran 29 tests — OK — exit 0** |
| Hang su FIFO preesistente | **PASS** (`R01` → `META_NOT_REGULAR`, timeout watchdog) |
| Hang su FIFO sostituita (race) | **PASS** (`R02` → `META_OPEN_ENXIO`, no hang) |
| Symlink TOCTOU | **PASS** (`R03` → `META_SYMLINK`) |
| Sostituzione file regolare | **PASS** (`R04`/`R07` → `META_SIZE_CHANGED`) |
| Directory TOCTOU | **PASS** (`R05` → `META_OPEN_FAIL`, no hang) |
| Flag `O_NONBLOCK`+`O_NOFOLLOW` | **PASS** (`R06` intercetta flags reali) |
| Hash / LF / `bash -n` | **PASS** |
| V5.1.1 e precedenti invariati | **PASS** |
| OUT_DIR `/tmp/g2b-mongo-v5-1-2` | **non creata** |
| Probe / install / mongosh | **non eseguiti** |

Non dichiara probe PASS / G2-B PASS / GTM readiness.

---

## 2. Analisi V5.1.1 (punto di partenza)

In `cmd_append` V5.1.1 la sequenza era:

1. `lstat` → rifiuto non-regular / symlink  
2. `open(O_WRONLY|O_APPEND|O_NOFOLLOW|O_CLOEXEC)` **senza `O_NONBLOCK`**  
3. `fstat` + identity `(st_dev, st_ino)`

Finestra: tra (1) e (2) una sostituzione regular→FIFO faceva sì che `open` **bloccasse** (nessun reader), senza raggiungere `fstat`.  
Questo era il blocker B1 della verifica statica V5.1.1.

---

## 3. Implementazione V5.1.2

Nuova generazione indipendente (path-lock `/tmp/g2b-mongo-v5-1-2`):

| Artefatto | Ruolo |
|-----------|-------|
| `g2b_mongo_ro_meta_io_v5_1_2.py` | I/O + fix `cmd_append` |
| `g2b_mongo_ro_load_telemetry_v5_1_2.py` | Telemetria path-locked V5.1.2 |
| `probe_debug_v5_1_2.sh` | Wrapper (non eseguito) |
| `test_probe_load_telemetry_v5_1_2.py` | Suite isolata + race |

### Protezioni in `cmd_append`

1. `require_flags` richiede anche `O_NONBLOCK` (`NO_ONONBLOCK` se assente).  
2. `lstat` pre-open: symlink / non-regular → STOP senza open.  
3. `open` con `O_WRONLY|O_APPEND|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK`.  
4. Errori open fail-closed: `ELOOP`→`META_SYMLINK`, `ENXIO`→`META_OPEN_ENXIO`, `EAGAIN`/`EWOULDBLOCK`→STOP dedicati.  
5. `fstat` sul fd: regular obbligatorio; FIFO/socket/chr/blk/dir → STOP.  
6. Identity vs snapshot lstat: `(st_dev, st_ino)` **e** `st_size` / `st_mtime_ns` / `st_ctime_ns` (mitiga riuso inode).  
7. `fcntl` drop NONBLOCK sul fd già verificato, poi write+fsync; `finally: close(fd)`.

**Nota tecnica:** `O_NONBLOCK` da solo non “chiude” ogni race astratta; chiude la classe di **hang su FIFO**. La sostituzione con altro regular è gestita dagli attribute checks (dimostrato). Un device node non è stato creato nei test (permessi); il rifiuto è coperto dal branch `S_ISREG` / `META_SPECIAL` a livello di codice.

---

## 4. Matrice requisito / test / evidenza / verdetto

| Requisito | Test | Evidenza | Esito |
|-----------|------|----------|-------|
| FIFO già presente, no hang | R01 | `STOP:META_NOT_REGULAR`, completed&lt;2s | **PASS** |
| FIFO sostituita lstat→open, no hang | R02 | race reale via hook `lstat` + thread; `STOP:META_OPEN_ENXIO` | **PASS** |
| Symlink presente | M02 | SystemExit, no hang | **PASS** |
| Symlink TOCTOU | R03 | `STOP:META_SYMLINK` | **PASS** |
| Directory presente / TOCTOU | M03 / R05 | SystemExit / `META_OPEN_FAIL` | **PASS** |
| Socket presente | M04 | SystemExit | **PASS** |
| Regular diverso (identity) | R04 | seed + replace → `META_SIZE_CHANGED` | **PASS** |
| Errori open/verifica fail-closed | R02–R05, M05 | STOP codes | **PASS** |
| Assenza hang (watchdog 2–3s) | `run_with_timeout` | nessun thread vivo oltre timeout | **PASS** |
| FD chiusi su fail | R07 | `/proc/self/fd` delta ≤2 dopo `META_SIZE_CHANGED` | **PASS** |
| Flag reali NONBLOCK+NOFOLLOW | R06 | hook su `os.open` | **PASS** |
| Path-lock V5.1.2 / reject V5.1.1 | P01–P05 | constants + STOP | **PASS** |
| Telemetria regressione | T01–T05 | PASS_GATE / FAIL / no raw | **PASS** |
| LF / bash -n | F01–F02 | cr=0, `bash -n` 0 | **PASS** |
| Prev immutabili | I02/I04 | hash match | **PASS** |

---

## 5. Risultati suite

```text
comando: python3 test_probe_load_telemetry_v5_1_2.py
Ran 29 tests in 1.031s
OK
SUITE_EXIT=0
OUT_ABSENT
```

Log: `.tmp-v4-build/_v5_1_2_suite_output.txt`

Evidenza chiave race FIFO:
```text
test_R02_fifo_replaced_between_lstat_and_open_no_hang ... STOP:META_OPEN_ENXIO ok
```

---

## 6. Hash SHA-256 finali V5.1.2

```text
a3553aa561f6ffff1171f0df1cac287d82804340e2b331543a3c0df46faa65a7  g2b_mongo_ro_meta_io_v5_1_2.py (10940)
6f652c9241caf5a0ef635947406725e7c7193aa21a6b2c39fe0e9d709317fdad  g2b_mongo_ro_load_telemetry_v5_1_2.py (17945)
8eeaf556a8c3cd3779c5da9ff41291b0797f6e253fc54b5d4d10f8067d4d504e  probe_debug_v5_1_2.sh (4756)
8f953392d207eeb46da287128fa8928b69c7de7eec98f8ced44260276eb35206  test_probe_load_telemetry_v5_1_2.py (19175)
```

### Integrità versioni precedenti (sample)

```text
7986013282706c661ed10bcf9ca1c9afcec44c7544c97a01b20605f1ab49c049  g2b_mongo_ro_meta_io_v5_1_1.py  MATCH
8f49c38deb43915853ec8cf21c1a6f55d4b147c86178eef78bc3e8a973986c9a  g2b_mongo_ro_load_telemetry_v5_1_1.py  MATCH
5cd559cd54ec9d30f0eabb94a1bb7d4acebc23f50f0a4517850db8a06526757d  probe_debug_v5_1_1.sh  MATCH
23f6d9dfa3582deb9bf80c6b85b53bd936929bc8df950e6b19c4eb5777aa8ca3  test_probe_load_telemetry_v5_1_1.py  MATCH
afac079cc17b645d81232b4efd1b58f593306ebdd846c4daa4e38a8b96d5b06a  probe_debug_v5_1.sh  MATCH
```

---

## 7. Analisi finestra TOCTOU post-fix

| Scenario | Prima (V5.1.1) | Dopo (V5.1.2) |
|----------|----------------|---------------|
| FIFO già presente | lstat STOP (ok) | invariato STOP |
| regular→FIFO tra lstat e open | **hang** | `open` non bloccante → `ENXIO` → `META_OPEN_ENXIO` |
| regular→symlink | ELOOP / SYMLINK | confermato R03 |
| regular→altro regular | identity ino (fragile se reuse) | ino **+** size/mtime/ctime (R04) |
| regular→directory | open fail / non-regular | R05 no hang |

La finestra temporale esiste ancora in astratto, ma **non produce più blocco** sulla classe FIFO; produce STOP fail-closed.

---

## 8. Dependency graph e preflight

```text
probe_debug_v5_1_2.sh
  → g2b_mongo_ro_meta_io_v5_1_2.py
  → g2b_mongo_ro_load_telemetry_v5_1_2.py
  → /tmp/g2b_mongo_ro_stdin_probe_v4.js   (dep esterna, non usata qui)
  → /tmp/g2b_mongo_ro_scrub_v4.py        (dep esterna, non usata qui)
OUT_DIR = /tmp/g2b-mongo-v5-1-2
Reject  = V4, V5, V5.1.1 OUT paths + env override
```

Preflight operativo (install/probe) **non eseguito**. Prossima auth Founder dovrà usare **V5.1.2** (non V5.1.1).

---

## 9. Attività non eseguite

- nessuna installazione in `/tmp`
- nessuna creazione di `/tmp/g2b-mongo-v5-1-2` (né v5-1-1)
- nessun `probe_debug_v5_1_2.sh` eseguito
- nessun mongosh
- nessun runner G2-B operativo
- nessun accesso Mongo/Railway/segreti/Toshiba
- nessun commit/push/merge/deploy
- nessuna modifica a V5.1.1 o precedenti

---

## 10. Limiti residui

| Limite | Nota |
|--------|------|
| Device node (chr/blk) runtime | Non creato nei test; rifiuto via `S_ISREG`/`META_SPECIAL` **statico** |
| Semantica `ENXIO` | Tipica Linux per FIFO write+O_NONBLOCK senza reader |
| Probe reale | **NON VERIFICATO** |
| Deps JS/scrub in `/tmp` | Da verificare in post-install futuro |

Nessuno di questi riapre il hang FIFO/TOCTOU dimostrato chiuso da R02.

---

## 11. Conclusione

**PASS** — micro-fix V5.1.2 completo: hang FIFO/TOCTOU rimosso, dimostrato con race avversariali e timeout; suite 29/29 exit 0; V5.1.1 intatta.

Il pacchetto V5.1.2 è il candidato corretto per una **futura** autorizzazione Founder a installazione + singolo probe. Quell’autorizzazione **non** è concessa da questo ciclo.

STOP.
'''

out = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/REPORT-G2B-V5-1-2-FIFO-TOCTOU-REMEDIATION.md")
# unescape HTML entities used for markdown table
text = text.replace("&lt;", "<")
data = text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
if not data.endswith(b"\n"):
    data += b"\n"
assert b"\r" not in data
out.write_bytes(data)
print("REPORT", len(data), hashlib.sha256(data).hexdigest())
