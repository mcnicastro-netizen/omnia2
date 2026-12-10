# REPORT — G2-B Probe Load Telemetry V5 Implementation

Data locale: 2026-12-03  
Autorizzazione: `OMNIA — AUTORIZZAZIONE ESPLICITA ALL'IMPLEMENTAZIONE`  
Ambito: telemetria fail-closed ramo `load()` + test isolati a fixture  
**Probe operativo / mongosh / runner / suite: NON eseguiti**

---

## A. Verdetto

### PASS

- Codice V5 implementato in `.tmp-v4-build/`
- Suite isolata: **30/30 OK**, exit code **0**
- Gate ufficiale: marker obbligatorio su **stdout scrubbed**; stderr-only → FAIL
- Telemetria fail-closed; grezzi mai persistiti
- V4 originali e archivio preservato: **invariati**
- Runtime operativo del probe V5: **non verificato** (non autorizzato)

Comando test eseguito:
```text
wsl python3 /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/test_probe_load_telemetry_v5.py
```
Exit code effettivo: **0**  
`pgrep mongosh` durante/dopo: **NO_MONGOSH**

---

## B. Matrice modifiche

| Originale V4 | Nuovo V5 | Modifica | Motivazione | SHA-256 V5 |
|--------------|----------|----------|-------------|------------|
| `/tmp/probe_debug.sh` (non toccato) | `.tmp-v4-build/probe_debug_v5.sh` | Ramo load delegato a evaluator V5; ramo `--file` invariato | Telemetria + gate senza alterare V4 | `75b2113086c7e05d47da2a07e699ba3df50f4424490cdec678dc0e35bdf2459f` |
| — | `.tmp-v4-build/g2b_mongo_ro_load_telemetry_v5.py` | Nuovo modulo eval/persist/meta | Distinguere A/B/C; byte/flag; diag scrubbed O_EXCL | `31a3a914100895b160eb2c1ae0db0ace2c2d30abd2fefd9d8a643a69a7a5c2b7` |
| — | `.tmp-v4-build/test_probe_load_telemetry_v5.py` | Suite fixture T01–T24 + adversarial | Dimostrazione isolata senza mongosh | `aebecad2c58e86aee21b301bb2e1cc58435bcb1038d05d8916b561d803745cf9` |
| scrub / meta_io / JS V4 | — | **nessuna modifica** | Conservazione baseline | — |

Nota path: gli helper installati usano underscore (`g2b_mongo_ro_*`), non i nomi con hyphen del testo d’autorizzazione.

### Telemetria registrata (solo post-scrub / boolean / counts)

- `load_rc`
- `load_raw_stdout_bytes` / `load_raw_stderr_bytes` (**solo dimensioni**, non contenuto)
- `load_marker_raw_stdout|stderr=yes|no` (boolean da grep su buffer volatile)
- `load_stdout_scrubbed_bytes` / `load_stderr_scrubbed_bytes`
- `load_marker_stdout|stderr=yes|no`
- `load_root_cause_class=A|B|C|OK|OTHER`
- `load_acquire_ok` / `load_scrub_ok` / `load_diag_persist`
- `load_verdict=…`

Persistenza opzionale sotto `OUT_DIR` (O_EXCL|NOFOLLOW|0600): `load_stdout.scrub`, `load_stderr.scrub` — **solo scrubbed**.

Classi residuali:
- **A** = marker assente già nel raw stdout  
- **B** = marker nel raw stdout, assente dopo scrub  
- **C** = marker solo su stderr  

Gate PASS solo se `rc==0` e `load_marker_stdout=yes`.

---

## C. Matrice test-evidenza-verdetto

Comando unico per tutti:  
`wsl python3 …/test_probe_load_telemetry_v5.py` (unittest verbosity 2)  
Exit suite: **0**

| ID | Scenario | Atteso | Effettivo | Exit caso | Verdetto |
|----|----------|--------|-----------|-----------|----------|
| T01 | Marker solo stdout scrubbed | PASS_GATE | PASS_GATE | 0 (`emit`) | **PASS** |
| T02 | Marker solo stderr scrubbed | FAIL/STOP | FAIL_LOAD_MARKER | 1 | **PASS** |
| T03 | Marker assente entrambi | FAIL/STOP | FAIL_LOAD_MARKER class A | 1 | **PASS** |
| T04 | rc=0 marker assente | FAIL/STOP | FAIL_LOAD_MARKER | 1 | **PASS** |
| T05 | rc≠0 con marker | FAIL_LOAD_RC | FAIL_LOAD_RC | 1 | **PASS** |
| T06 | stdout/stderr vuoti | FAIL/STOP | FAIL_LOAD_MARKER | — | **PASS** |
| T07 | Marker alterato | FAIL/STOP | FAIL_LOAD_MARKER | — | **PASS** |
| T08 | Scrub elimina marker | FAIL class B | FAIL_LOAD_MARKER + raw yes/scrub no | — | **PASS** |
| T09 | Errore acquisizione stdout | STOP | `ACQUIRE_OPEN_FAIL` | — | **PASS** |
| T10 | Acquisizione symlink stderr | STOP | SYMLINK/OPEN fail-closed | — | **PASS** |
| T11 | Errore scrub stdout | STOP | `SCRUB_FAIL` | — | **PASS** |
| T12 | Errore scrub stderr | STOP | `SCRUB_FAIL` | — | **PASS** |
| T13 | Marker duplicato | PASS deterministico | PASS_GATE ×2 identico | — | **PASS** |
| T14 | CRLF/LF | PASS coerente | entrambi PASS_GATE | — | **PASS** |
| T15 | URI/token artificiali | nessun secret in meta/diag | scrub V4: secret assenti; gate PASS | — | **PASS** |
| T16 | Errore scrittura telemetria | STOP | `META_OPEN_FAIL` | — | **PASS** |
| T17 | Diag già esistente | no overwrite | `DIAG_EXISTS`; contenuto integro | — | **PASS** |
| T18 | Symlink al posto diag | STOP | EXISTS/SYMLINK; link resta | — | **PASS** |
| T19 | Path traversal | STOP | `PATH_TRAVERSAL` | — | **PASS** |
| T20 | OUT_DIR non valida | STOP | `OUT_DIR_NOT_DIR` | — | **PASS** |
| T21 | Marker stderr, stdout vuoto | FAIL/STOP class C | FAIL_LOAD_MARKER C | — | **PASS** |
| T22 | Marker stdout + stderr noise | PASS_GATE | PASS_GATE | — | **PASS** |
| T23 | Byte count coerente | match len(stream) | match + meta | — | **PASS** |
| T24 | Byte count incoerente | detection | assert coerenza + forged inequality | — | **PASS** |
| ADV1 | Errore telemetria ≠ PASS | no PASS upgrade | raised; no PASS_GATE recorded | — | **PASS** |
| ADV2 | No raw in diag | secret assenti | OK | — | **PASS** |
| ADV3 | No write fuori OUT_DIR | STOP | name/path reject | — | **PASS** |
| ADV4 | production OUT_DIR reject | STOP | `OUT_DIR_REJECT` | — | **PASS** |
| ADV5 | stderr-only never PASS | FAIL | FAIL | — | **PASS** |
| ADV6 | A/B/C distinguibili | A,B,C | A,B,C | — | **PASS** |

---

## D. Verifica sicurezza

| Controllo | Esito |
|-----------|-------|
| stdout/stderr grezzi mai persistiti | **PASS** (solo byte count + boolean marker raw) |
| Redazione (T15 + ADV2) | **PASS** |
| Gate stdout invariato | **PASS** (`PASS_GATE` solo con marker stdout scrubbed) |
| stderr diagnostico senza promozione a PASS | **PASS** (T02/T21/ADV5) |
| Scritture protette O_EXCL\|NOFOLLOW\|0600 | **PASS** |
| No overwrite | **PASS** (T17) |
| No symlink dest | **PASS** (T18) |
| Nessuna scrittura fuori perimetro | **PASS** (T19/ADV3; production path lock) |
| Errore telemetria non → PASS | **PASS** (T16/ADV1) |

---

## E. Integrità

### V4 prima = dopo

| File | SHA-256 |
|------|---------|
| `/tmp/probe_debug.sh` | `16ecbb13e4dc149d4f70d80979acbafd415a6cce5ad2ff2ddb85ed952e782de6` |
| `/tmp/g2b_mongo_ro_scrub_v4.py` | `b340a1f9c97a6dbda9b5d69897c63ee5ac7a39e7088da00b43ff51bd1819fd7f` |
| `/tmp/g2b_mongo_ro_meta_io_v4.py` | `b702c05f2cd6842cf0b114faba32a6e9352dcce1ce1365d9b03fbc080e112e83` |
| `/tmp/g2b_mongo_ro_stdin_probe_v4.js` | `2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d` |

### Output probe precedente (invariati)

| File | SHA-256 |
|------|---------|
| `probe_debug_meta.txt` | `b106fb062ab670feee9f438744c6afba051ba22a62a3a2bce15267ddc751f9af` |
| `stdin_probe_staged.js` | `2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d` |
| `scrub_staged.py` | `b340a1f9c97a6dbda9b5d69897c63ee5ac7a39e7088da00b43ff51bd1819fd7f` |
| `meta_io_staged.py` | `b702c05f2cd6842cf0b114faba32a6e9352dcce1ce1365d9b03fbc080e112e83` |

### Archivio preservato (12 file, hash inventario invariati)

Confermato match con inventario/preservazione precedente (baseline, suite_*, scrub_*, log_*, ecc.).

### V5 hash

Vedi tabella §B.

---

## F. Limiti residui

1. **Runtime operativo** di `probe_debug_v5.sh` con mongosh reale: **non eseguito** — richiede autorizzazione Founder separata (e OUT_DIR libero / cleanup dedicato).
2. Installazione V5 sotto `/tmp`: **non autorizzata** in questo ciclo (`TELEMETRY_PY` punta allo staging `.tmp-v4-build`).
3. La classificazione A/B/C è dimostrata su fixture; la classificazione sulla run STOP storica V4 resta irrecuperabile (mktemp già distrutti).
4. `probe_debug_v5.sh` non è stato eseguito neppure in dry-run con mongosh.

---

### IMPLEMENTATION AND ISOLATED TESTS PASS — READY FOR SEPARATE PROBE AUTHORIZATION
