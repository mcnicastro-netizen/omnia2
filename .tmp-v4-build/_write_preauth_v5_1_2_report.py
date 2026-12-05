#!/usr/bin/env python3
from pathlib import Path
import hashlib

text = r'''# REPORT — G2-B V5.1.2 Final Pre-Authorization Review

Data locale: 2026-12-04  
Ambiente: Ubuntu WSL  
Mandato: verifica pre-autorizzazione **sola lettura** sul pacchetto V5.1.2  
**Nessuna modifica artefatti · nessuna riesecuzione suite · nessuna installazione · nessun probe**

Report remediation letto integralmente:  
`.tmp-v4-build/REPORT-G2B-V5-1-2-FIFO-TOCTOU-REMEDIATION.md`

---

## 1. Verdetto complessivo

### PASS — IDONEO A NUOVA AUTORIZZAZIONE FOUNDER

Il pacchetto **V5.1.2** è integro (hash match), la race FIFO R02 è una **sostituzione filesystem reale nella finestra lstat→open** (con sincronizzazione deterministica), e le versioni precedenti risultano invariate.

Questo verdetto **autorizza a chiedere** una nuova auth Founder per install + singolo probe.  
**Non** costituisce ancora autorizzazione operativa, né probe PASS.

Candidato esclusivo: **V5.1.2**. Non riusare auth V5.1 / V5.1.1.

---

## 2. Matrice requisito → evidenza → verdetto

| Requisito | Evidenza | Verdetto |
|-----------|----------|----------|
| SHA-256 = valori attesi Founder | ricalcolo indipendente 4/4 `match=True` | **PASS** |
| File regolari, non symlink | `regular=True`, `symlink=False` | **PASS** |
| LF / CR=0 | `cr=0` su tutti i V5.1.2 | **PASS** |
| Report remediation coerente | lettura completa + allineamento hash/log | **PASS** |
| R02 race nella finestra TOCTOU | hook `lstat` + thread `unlink`/`mkfifo` prima di `open` | **PASS** |
| R02 non hang | `run_with_timeout` 3s + log `META_OPEN_ENXIO` | **PASS** |
| `O_NONBLOCK` in open | codice L198–204; R06 intercetta flags | **PASS** |
| Gestione `ENXIO` | codice L214–215; log suite R02 | **PASS** |
| `fstat` + identity + size/mtime/ctime | codice L221–238; R04/R07 | **PASS** |
| Cleanup hook / unlink FIFO | `finally` R02 ripristina `lstat` e unlink path | **PASS** |
| FD close su path successo post-open fail | `finally: os.close(fd)` dopo open riuscito; su ENXIO open fallisce → nessun fd | **PASS statico** |
| V4/V5/V5.1/V5.1.1 invariati | hash PREV tutti `match=True` | **PASS** |
| Reject preserved path | `V4_PRESERVED` in `reject_forbidden_targets` | **PASS statico** |
| Dependency graph V5.1.2-only | wrapper punta a `*_v5_1_2.py`, OUT `/tmp/g2b-mongo-v5-1-2` | **PASS** |
| Anti-overwrite / O_EXCL | `init-dir`/`init-meta`/`stage-dep`/`persist scrub` | **PASS statico** |
| Gate marker + rc0 | telemetria `PASS_GATE` solo con marker scrubbed stdout e rc=0 | **PASS statico** |
| OUT_DIR non creata | `lexists(/tmp/g2b-mongo-v5-1-2)=False` | **PASS** |
| Suite non rieseguita in questo ciclo | mandato rispettato; log precedente usato come evidenza | **PASS** |

---

## 3. Hash attesi e riscontrati

Verifica indipendente 2026-12-04 (ricalcolo, nessuna modifica).

| Artefatto | Atteso | Riscontrato | Match |
|-----------|--------|-------------|-------|
| `g2b_mongo_ro_meta_io_v5_1_2.py` | `a3553aa561f6ffff1171f0df1cac287d82804340e2b331543a3c0df46faa65a7` | idem | **YES** |
| `g2b_mongo_ro_load_telemetry_v5_1_2.py` | `6f652c9241caf5a0ef635947406725e7c7193aa21a6b2c39fe0e9d709317fdad` | idem | **YES** |
| `probe_debug_v5_1_2.sh` | `8eeaf556a8c3cd3779c5da9ff41291b0797f6e253fc54b5d4d10f8067d4d504e` | idem | **YES** |
| `test_probe_load_telemetry_v5_1_2.py` | `8f953392d207eeb46da287128fa8928b69c7de7eec98f8ced44260276eb35206` | idem | **YES** |

`file`: Python/shell UTF-8 executable, **senza** CRLF line terminators sul probe.

### Precedenti (immutabilità)

Tutti i controlli PREV eseguiti in questo ciclo: **match=True** per V5.1.1, V5.1, V5 (meta/telemetry/probe/test dove presenti in baseline).

`/tmp/g2b-mongo-v4-preserved` risulta **presente** sull’host (`lexists=True`). Questo ciclo non lo ha modificato (sola lettura hash codice). Il codice V5.1.2 rifiuta scritture su quel path (`PRESERVED_PATH_REJECT`).

---

## 4. Analisi R02 — race FIFO

### 4.1 Classificazione

**Race filesystem reale nella finestra TOCTOU, resa deterministica da sincronizzazione.**

Non è una simulazione sequenziale che evita `open`.  
Non è una race “cieca” probabilistica.  
È: `lstat` reale → attesa sincronizzata → **unlink + mkfifo sul path reale** in thread concorrente → poi `os.open` del codice di produzione sul path già sostituito.

### 4.2 Sequenza (test `test_R02_…`, L215–248)

1. Crea meta **regular** (`_init_meta_file`).
2. Sostituisce `meta.os.lstat` con hook che:
   - chiama `lstat` reale;
   - se path target e regular → `gate.set()` e **attende** `replaced` (fino a 2s).
3. Thread `attacker`: attende `gate` → `os.unlink(path)` → `os.mkfifo(path)` → `replaced.set()`.
4. `cmd_append` prosegue dopo il ritorno di `lstat` (snapshot ancora “regular”) e chiama `os.open` **dopo** la sostituzione.
5. Watchdog: `run_with_timeout(..., 3.0)` — hang ⇒ fail esplicito.
6. `finally`: ripristina `lstat`, join attacker, `unlink` path se ancora presente.

### 4.3 Collegamento al codice di produzione

In `cmd_append` V5.1.2, dopo lo snapshot lstat “regular”, l’open usa:

`O_WRONLY | O_APPEND | O_NOFOLLOW | O_CLOEXEC | O_NONBLOCK`

Su FIFO senza reader, Linux restituisce **`ENXIO`** → `die("META_OPEN_ENXIO")`.

Evidenza suite (log `_v5_1_2_suite_output.txt`, non rieseguita qui):

```text
test_R02_fifo_replaced_between_lstat_and_open_no_hang ... STOP:META_OPEN_ENXIO
...
Ran 29 tests in 1.031s
OK
SUITE_EXIT=0
```

Nota onesta: l’asserzione unittest di R02 verifica `completed` + `SystemExit`; il codice STOP specifico `META_OPEN_ENXIO` è evidenziato dallo **stdout del `die()`** nel log e dal branch L214–215. R06 verifica separatamente che i flag di open includano `O_NONBLOCK` e `O_NOFOLLOW`.

### 4.4 Controlli dopo open (non raggiunti in R02 se ENXIO)

Se open riuscisse: `fstat`, reject special, identity `(dev,ino)`, `size`/`mtime`/`ctime`, drop NONBLOCK via `fcntl`, write, `finally: close(fd)`.  
In R02 open fallisce con ENXIO → nessun fd da chiudere (corretto). R07 copre chiusura FD sul path identity-fail post-open.

---

## 5. Regressione e dependency graph

### Wrapper `probe_debug_v5_1_2.sh`

```text
META_IO / TELEMETRY → …/g2b_mongo_ro_*_v5_1_2.py
OUT_DIR  = /tmp/g2b-mongo-v5-1-2
OUT_META = /tmp/g2b-mongo-v5-1-2/probe_debug_meta.txt
stage    = stdin_probe_staged.js, scrub_staged.py, meta_io_staged.py sotto OUT_DIR
deps est = /tmp/g2b_mongo_ro_stdin_probe_v4.js , /tmp/g2b_mongo_ro_scrub_v4.py
reject   = V4 (+preserved), V5, V5.1.1 OUT; env override STOP
cleanup  = solo mktemp del processo
```

Nessun puntamento operativo a moduli `*_v5_1_1.py` / `*_v5_1.py` come catena attiva.

### Scritture previste (solo a runtime probe futuro)

- `init-dir` esclusivo OUT_DIR (fail se esiste)
- `init-meta` O_EXCL
- `stage-dep` O_EXCL verso basenames allowlist
- append meta allowlist
- telemetria: solo `*.scrub` O_EXCL (no raw)

### Gate successo

PASS telemetria solo con `rc==0` **e** marker su stdout **scrubbed**; stderr-only / assente / errori → FAIL/STOP.

### Versioni precedenti

Hash V5.1.1 / V5.1 / V5 riscontrati invariati. V5.1.2 è generazione distinta.

---

## 6. Attività non eseguite (questo ciclo)

- installazione in `/tmp`
- creazione OUT_DIR `/tmp/g2b-mongo-v5-1-2`
- esecuzione probe / mongosh / runner G2-B
- riesecuzione suite isolata
- accesso MongoDB / Railway / credenziali / Auth B / Toshiba
- commit / push / merge / deploy
- modifica di qualsiasi artefatto

---

## 7. Limitazioni residue

| Limite | Impatto su pre-auth |
|--------|---------------------|
| Device node non esercitato a runtime | Residuo minore; rifiuto statico presente |
| `ENXIO` tipico Linux | Ambiente target del probe è Linux/WSL |
| Deps JS/scrub in `/tmp` non verificate qui | Da gate **post-install** nell’auth futura |
| Probe reale non eseguito | Atteso; fuori perimetro |
| R02 sincronizzata (non race cieca) | Accettabile: dimostra la finestra TOCTOU con sostituzione reale |

Nessuna di queste limita l’idoneità a **richiedere** auth Founder per install+singolo probe, purché l’auth includa check post-install (hash, LF, `bash -n`, deps presenti).

---

## 8. Conclusione esplicita

**Sì: il pacchetto V5.1.2 è idoneo a essere sottoposto a una nuova autorizzazione Founder** per:

1. installazione esclusiva degli artefatti V5.1.2 (hash di questa tabella),  
2. **una sola** esecuzione del probe,

con perimetro rigoroso e **senza** riuso delle autorizzazioni V5.1 / V5.1.1.

Questa review **non** autorizza ancora installazione o probe.

STOP.
'''

out = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/REPORT-G2B-V5-1-2-FINAL-PRE-AUTHORIZATION.md")
data = text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
if not data.endswith(b"\n"):
    data += b"\n"
assert b"\r" not in data
out.write_bytes(data)
print("REPORT", len(data), hashlib.sha256(data).hexdigest())
