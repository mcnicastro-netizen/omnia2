# REPORT — G2-B V5.1.3 Single Probe Execution

Data: 2026-12-04  
Autorizzazione: **STEP G2B-08 — una sola esecuzione**  
Retry: **nessuno**

---

## 1. Verdetto complessivo

### FAIL

| Criterio | Esito |
|----------|-------|
| Exit code == 0 | **FAIL** (rc=1) |
| Marker `G2B_STDIN_PROBE_OK` in `load_stdout.scrub` | **FAIL** (False) |
| Emit `PROBE_DEBUG_PASS` | **FAIL** (False) |
| Emit `PROBE_LOAD_OK` | **FAIL** (False) |
| Gate (rc0 ∧ marker scrubbed ∧ pass emit) | **FAIL** |

**Nota:** marker solo nel raw / solo stderr / solo `load_rc=0` **non** costituiscono PASS.

**Causa FAIL:** FAIL_LOAD_MARKER / class B: marker in raw stdout (28B) but absent after scrub (48B = 3×[REDACTED_LINE]). File-branch OK. Scrub staged == V5.1.3 install hash; therefore actual mongosh load framing is NOT the simple ASCII quote-wrap handled by V5.1.3 unwrap (residual: prefix/ANSI/embedding/other non-quote frame).

---

## 2. Precheck (prima dell'esecuzione)

Tutti **PASS** (hash/mode/regular/no-symlink dei 4 artefatti; OUT_DIR V5.1.3 assente; V5.1.2 e FAIL report invariati; `bash -n` 0; path coherence).

| Artefatto installato | SHA-256 | Mode |
|----------------------|---------|------|
| scrub | `6c17ff21d54ff65cbfc98287ba4c7f73189f4dfa4cf1892e8d0a5ccea3ce5249` | 0600 |
| meta_io | `09b3f7ca4135feb3e032c9a49cb45e36bdaf1af7f3b6ad425c63c9a2e7c44182` | 0600 |
| telemetry | `8c1c94a90e1b17a1884e3819125fa90ed7792599aff986811d83032344bad6f6` | 0600 |
| probe_debug | `1cef3bcc170d36e4f4f4440a2aacaadef4b766b9bc53ad80fd569bdaa6663f0a` | 0700 |

FAIL report V5.1.2: `b342a83dc233a81f8cc7a1ed13d5bedee0f76b3dff7c38382e860ba900feab2e` — **invariato**.

---

## 3. Esecuzione unica

| Campo | Valore |
|-------|--------|
| Comando | `bash /tmp/probe_debug_v5_1_3.sh` |
| Timestamp UTC | 2026-12-04T12:07:07Z |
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

---

## 4. Marker / scrub / meta (evidenze consentite)

| Evidenza | Valore |
|----------|--------|
| `PROBE_FILE_OK` | True |
| `PROBE_LOAD_OK` | False |
| `PROBE_DEBUG_PASS` | False |
| `load_rc` | 0 (meta) |
| `load_raw_stdout_bytes` | 28 |
| `load_stdout_scrubbed_bytes` | 48 |
| `load_marker_raw_stdout` | True |
| `load_marker_stdout` | False |
| `load_root_cause_class` | B |
| `load_verdict` | FAIL_LOAD_MARKER |
| Marker in scrub file | False |
| scrub_staged.py SHA | `6c17ff21d54ff65cbfc98287ba4c7f73189f4dfa4cf1892e8d0a5ccea3ce5249` |
| scrub installato SHA | `6c17ff21d54ff65cbfc98287ba4c7f73189f4dfa4cf1892e8d0a5ccea3ce5249` |
| Match scrub staged↔install | YES |

### Meta allowlist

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

### load_stdout.scrub

```text
[REDACTED_LINE]
[REDACTED_LINE]
[REDACTED_LINE]

```

### load_stderr.scrub

```text
(vuoto)
```

Nessun raw mongosh pubblicato.

---

## 5. Classificazione causa

1. Ramo `--file`: **OK** (`PROBE_FILE_OK`) — marker nudo sopravvive allo scrub V5.1.3.
2. Ramo `load()`: `load_rc=0`, marker **presente nel grezzo**, **assente dopo scrub** → class **B** → `FAIL_LOAD_MARKER`.
3. Scrub usato = V5.1.3 validato (hash match) → la correzione quote-unwrap **è attiva** ma **non sufficiente** per il framing reale di questa run.
4. Firma identica al FAIL V5.1.2 (28→48, 3×`[REDACTED_LINE]`, class B) ⇒ framing mongosh load **non** ridotto alla sola coppia ASCII di virgolette (o non solo a quella).

Ipotesi residue (non determinate byte-for-byte; raw non persistito): prefisso REPL, ANSI, embedding, virgolette non-ASCII, o altra struttura a 3 linee.

---

## 6. Matrice controllo / evidenza / verdetto

| Controllo | Evidenza | Verdetto |
|-----------|----------|----------|
| Precheck | §2 | **PASS** |
| Una sola esecuzione | exit log; nessun retry | **PASS** |
| Exit code 0 | rc=1 | **FAIL** |
| Marker scrubbed stdout | §4 | **FAIL** |
| Gate complessivo | §1 | **FAIL** |
| Conservazione V5.1.2 / FAIL | hist_ok=True | **PASS** |
| Nessuna reinstall/modifica | — | **PASS** |

---

## 7. Conservazione storici

| Artefatto | Stato |
|-----------|-------|
| Report FAIL V5.1.2 | invariato |
| Helper / OUT_DIR V5.1.2 | non modificati da G2B-08 |
| Artefatti installati V5.1.3 | non reinstallati; non modificati |
| OUT_DIR V5.1.3 | creato dal probe (evidenza FAIL conservata) |

---

## 8. Attività non eseguite

- nessun retry
- nessuna reinstall/modifica artefatti
- nessun mongosh fuori dal probe
- nessun accesso Railway/Production
- nessun commit/push

---

## 9. Conclusione

Verdetto: **FAIL**

La correzione V5.1.3 (quote-unwrap) **non** ha prodotto PASS runtime sul ramo `load()`. Gate correttamente fallito.

STOP — nessuna ulteriore attività senza nuova autorizzazione Founder.
