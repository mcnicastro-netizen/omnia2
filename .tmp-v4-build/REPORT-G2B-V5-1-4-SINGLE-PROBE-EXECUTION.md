# REPORT — G2-B V5.1.4 Single Probe Execution

Data: 2026-12-04  
Autorizzazione: **OMNIA — AUTORIZZAZIONE ESPLICITA — UNA SOLA ESECUZIONE PROBE G2-B V5.1.4**  
Retry: **nessuno**

---

## 1. Verdetto complessivo

### PASS

| Requisito gate | Esito |
|----------------|-------|
| Exit code == 0 | **PASS** (rc=0) |
| Marker `G2B_STDIN_PROBE_OK` in `load_stdout.scrub` | **PASS** |
| Emit `PROBE_DEBUG_PASS` | **PASS** |
| Gate complessivo (tutti e tre) | **PASS** |

---

## 2. Autorizzazione e perimetro

- Formula ricevuta ed eseguita una sola volta.
- Nessuna reinstallazione, modifica artefatti, mongosh autonomo, retry o accesso remoto.
- Nessun raw mongosh persistito oltre le evidenze già previste dal probe (meta allowlist + `*.scrub`).

---

## 3. Precheck

| Controllo | Esito |
|-----------|-------|
| 5 artefatti installati hash/mode/regular/no-symlink | **PASS** |
| `bash -n` probe | **PASS** (0) |
| OUT_DIR assente pre-run | **PASS** |
| Storici V5.1.2 / V5.1.3 invariati | **PASS** |

Hash installati (verificati):

| Artefatto | SHA-256 | Mode |
|-----------|---------|------|
| scrub | `ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced` | 0600 |
| meta_io | `dbb56219e21b41065539f90f2a7147c820a462122c9a4d08f12a04fed4d8b64f` | 0600 |
| telemetry | `4ecc9d7d6dd3f0586dc48b61fa3e6f16b9882939ba3d82457bb14cee2af9485f` | 0600 |
| JS | `2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d` | 0600 |
| probe | `60b89bbc03373d10d949e24f69c4e250b19220817ea0cad178ebb922881c6bd3` | 0700 |

---

## 4. Esecuzione unica

| Campo | Valore |
|-------|--------|
| Comando | `bash /tmp/probe_debug_v5_1_4.sh` |
| Inizio UTC | 2026-12-04T12:35:43Z |
| Fine UTC | 2026-12-04T12:35:46Z |
| Exit code | **0** |
| Retry | **0** |

### stdout allowlist (probe)

```text
PROBE_DEBUG_START
PROBE_FILE_OK
PROBE_LOAD_OK
PROBE_DEBUG_PASS

```

### stderr allowlist

```text
(vuoto)
```

---

## 5. Evidenze scrub / meta (sicure)

| Evidenza | Valore |
|----------|--------|
| `PROBE_FILE_OK` | True |
| `PROBE_LOAD_OK` | True |
| `PROBE_DEBUG_PASS` | True |
| `load_rc` | 0 |
| `load_raw_stdout_bytes` | 28 |
| `load_stdout_scrubbed_bytes` | 51 |
| `load_marker_raw_stdout` | yes |
| `load_marker_stdout` | True |
| `load_verdict` | PASS_GATE |
| `load_marker_line_len` | 20 |
| `load_marker_line_exact` | no |
| `load_marker_line_prefix_gt` | True |
| `load_marker_line_ansi` | no |

### load_stdout.scrub

```text
G2B_STDIN_PROBE_OK
[REDACTED_LINE]
[REDACTED_LINE]

```

### Meta allowlist (estratto diagnostico)

```text
mongosh_version=ok
file_rc=0
file_stderr_scrubbed_bytes=0
load_rc=0
load_raw_stdout_bytes=28
load_raw_stderr_bytes=0
load_stdout_scrubbed_bytes=51
load_stderr_scrubbed_bytes=0
load_marker_raw_stdout=yes
load_marker_raw_stderr=no
load_marker_stdout=yes
load_marker_stderr=no
load_root_cause_class=OK
load_acquire_ok=yes
load_scrub_ok=yes
load_diag_persist=yes
load_verdict=PASS_GATE
load_marker_line_found=yes
load_marker_line_len=20
load_marker_line_exact=no
load_marker_line_ansi=no
load_marker_line_ascii_quote=no
load_marker_line_delim=no
load_marker_line_prefix_gt=yes
verdict=PASS

```

---

## 6. Confronto con FAIL V5.1.2 / V5.1.3

| Generazione | Exit | Marker scrubbed | Class / note |
|-------------|------|-----------------|--------------|
| V5.1.2 | 1 | no (3× REDACTED) | class B; report `b342a83dc233a81f8cc7a1ed13d5bedee0f76b3dff7c38382e860ba900feab2e` immutato |
| V5.1.3 | 1 | no (3× REDACTED) | class B; quote-unwrap insufficiente; report `77e9d896a36af8924a5368118ff020d1f82b949132fbb5ecefa470226579c972` immutato |
| V5.1.4 | 0 | **yes** | PASS_GATE; riga marker len=20, `prefix_gt=True` |

I report FAIL storici **non** sono stati modificati.

Interpretazione tecnica (evidenza meta): il framing reale di questa run è compatibile con prefisso REPL `> ` sul marker (len 20 = `"> "` + 18), non con sole virgolette ASCII. Coerente con la correzione V5.1.4 (strip prefisso + scrub).

---

## 7. Matrice controllo / evidenza / verdetto

| Controllo | Evidenza | Verdetto |
|-----------|----------|----------|
| Precheck | §3 | **PASS** |
| Una sola esecuzione | exit log; nessun retry | **PASS** |
| Exit 0 | rc=0 | **PASS** |
| Marker scrubbed | §5 | **PASS** |
| PROBE_DEBUG_PASS | §4 | **PASS** |
| Gate complessivo | §1 | **PASS** |
| Nessun intervento fuori perimetro | — | **PASS** |

---

## 8. Limitazioni

| Limite | Nota |
|--------|------|
| Chiusura intero G2-B | **non dichiarata automaticamente** — attende valutazione Founder |
| Ulteriori operazioni Mongo / Production | **non autorizzate** da questo PASS |

---

## 9. Conferme finali

- Retry: **nessuno**
- Reinstall/modifica artefatti: **nessuna**
- mongosh autonomo: **nessuno**
- Raw sensibile nuovo: **non pubblicato** (solo allowlist + scrub)
- Commit/push/deploy: **nessuno**

---

## 10. STOP

Verdetto runtime: **PASS**

STOP — nessuna ulteriore attività senza nuova decisione Founder.
