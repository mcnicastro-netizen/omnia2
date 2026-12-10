# REPORT — G2-B V5.1.2 Single Probe Execution

Data: 2026-12-04  
Autorizzazione: **una sola esecuzione** `bash /tmp/probe_debug_v5_1_2.sh`  
Retry: **nessuno**

---

## 1. Verdetto complessivo

### FAIL

| Criterio | Esito |
|----------|-------|
| Exit code == 0 | **FAIL** (rc=1) |
| Marker `G2B_STDIN_PROBE_OK` su stdout scrubbed / telemetria | **FAIL** (scrub=False, tele_stdout_yes=False) |
| Emit `PROBE_DEBUG_PASS` | **FAIL** |
| Gate complessivo (rc0 ∧ marker ∧ emit) | **FAIL** |



**Nota:** exit 0 da solo **non** costituisce PASS se manca il marker.

---

## 2. Precheck (prima dell'esecuzione)

| Controllo | Esito |
|-----------|-------|
| Hash / mode / regular / no-symlink sui 3 file | **PASS** (vedi log) |
| OUT_DIR assente pre-run | **PASS** |

```text
PASS /tmp/g2b_mongo_ro_meta_io_v5_1_2.py sha=a3553aa561f6ffff1171f0df1cac287d82804340e2b331543a3c0df46faa65a7 mode=0o600
PASS /tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py sha=6f652c9241caf5a0ef635947406725e7c7193aa21a6b2c39fe0e9d709317fdad mode=0o600
PASS /tmp/probe_debug_v5_1_2.sh sha=8eeaf556a8c3cd3779c5da9ff41291b0797f6e253fc54b5d4d10f8067d4d504e mode=0o700
PASS OUT_DIR_ABSENT
```

---

## 3. Esecuzione unica

| Campo | Valore |
|-------|--------|
| Comando | `bash /tmp/probe_debug_v5_1_2.sh` |
| Timestamp UTC | 2026-12-04T11:25:19.753408+00:00 |
| Elapsed s | 3.848 |
| Exit code | **1** |
| Retry | **0** |

### stdout

```text
PROBE_DEBUG_START
PROBE_FILE_OK
FAIL:PROBE_LOAD_MARKER
STOP:PROBE_LOAD_FAIL

```

### stderr

```text
(vuoto)
```

Log file: `/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_probe_v5_1_2_stdout.txt` / `/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_probe_v5_1_2_stderr.txt`

---

## 4. Marker e gate

| Evidenza | Valore |
|----------|--------|
| `PROBE_FILE_OK` | True |
| `PROBE_DEBUG_PASS` | False |
| `load_marker_stdout=yes` | False |
| `PASS_GATE` in stdout | False |
| Marker in `load_stdout.scrub` | False |
| STOP lines | ['STOP:PROBE_LOAD_FAIL'] |
| FAIL lines | ['FAIL:PROBE_LOAD_MARKER'] |

### Meta (se presente)

```text
mongosh_version=ok
file_rc=0
file_stderr_scrubbed_bytes=0
load_rc=0
load_raw_stdout_bytes=28
load_raw_stderr_bytes=0
load_stdout_scrubbed_bytes=48
load_stderr_scrubbed_bytes=0
load_marker_raw_stdout=yes
load_marker_raw_stderr=no
load_marker_stdout=no
load_marker_stderr=no
load_root_cause_class=B
load_acquire_ok=yes
load_scrub_ok=yes
load_diag_persist=yes
load_verdict=FAIL_LOAD_MARKER

```

### Scrubbed load stdout (se presente)

```text
[REDACTED_LINE]
[REDACTED_LINE]
[REDACTED_LINE]

```

---

## 5. Matrice controllo / evidenza / verdetto

| Controllo | Evidenza | Verdetto |
|-----------|----------|----------|
| Precheck hash/permessi | §2 | **PASS** |
| Una sola esecuzione | nessun retry nel processo | **PASS** |
| Exit code | 1 | **FAIL** |
| Marker scrubbed/telemetria | scrub=False tele=False | **FAIL** |
| Gate probe | §1 | **FAIL** |
| Nessun mongosh autonomo | solo via probe | **PASS** |
| Nessun retry | codice | **PASS** |

---

## 6. Anomalie

- STOP:PROBE_LOAD_FAIL
FAIL:PROBE_LOAD_MARKER

OUT_DIR dopo run: lexists=True (atteso creato dal probe se ha superato init-dir)

---

## 7. Attività non eseguite

- nessun retry
- nessun runner / suite G2-B autonoma
- nessun mongosh fuori dal probe
- nessuna reinstall/modifica artefatti
- nessun accesso Railway/Production/Toshiba/Auth B
- nessun commit/push

---

## 8. Conclusione

Verdetto: **FAIL**

STOP — nessuna ulteriore attività senza nuova autorizzazione Founder.
