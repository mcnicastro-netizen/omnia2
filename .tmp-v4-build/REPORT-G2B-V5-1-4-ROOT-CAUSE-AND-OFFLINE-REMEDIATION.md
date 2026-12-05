# REPORT — G2-B V5.1.4 Root Cause and Offline Remediation (STEP G2B-09)

Data: 2026-12-04  
Autorizzazione: **STEP G2B-09**  
Probe / install / mongosh: **NON eseguiti**

---

## 1. Verdetto finale

### PASS — diagnosi dimostrata (meccanismo) + correzione locale V5.1.4 verificata offline

| Significato | Non significa |
|-------------|---------------|
| Causa class-B post-V5.1.3 circoscritta alle famiglie di framing non-quote | Framing mongosh byte-for-byte noto |
| V5.1.4 supera le fixture compatibili con firma 28→48 | Probe runtime PASS |
| Gate invariato nei test | Install autorizzata |

Report FAIL V5.1.2 e V5.1.3: **PRESERVATI**.

---

## 2. Fatti dimostrati / esclusi / non recuperabili

### Dimostrati
1. Entrambi i probe (`--file` OK, `load()` FAIL) con `load_rc=0`, raw marker yes, scrubbed no, class **B**, firma **28→48** (3×`[REDACTED_LINE]`).
2. Scrub installato in G2B-08 = V5.1.3 (hash match) ⇒ quote-unwrap **era attivo**.
3. Fixture `true\n"MARKER"\n!\n` (28B) con V5.1.3 → **marker conservato** ⇒ il framing reale **non** è (solo) coppia ASCII di virgolette.
4. Quindi la riga contenente il marker **non** è allowlist-esatta né semplicemente quotata ASCII.
5. Famiglie sintetiche che riproducono la firma sotto V5.1.3 includono: **ANSI/CSI**, prefisso **`> `**, wrapper **`[]`/`()`/`{}`**, embedding, smart-quotes (enum: centinaia di hit esatti 28B).

### Esclusi
- Fallimento del load JS (marker grezzo presente; `--file` OK).
- Mismatch scrub installato ≠ V5.1.3.
- CRLF da solo come causa primaria (marker nudo CRLF passa).
- Telemetria che scambia stdout/stderr (stderr 0; class B coerente).

### Non recuperabili
- Byte grezzi esatti del probe (mktemp rimossi; policy no-raw).

---

## 3. Flusso V5.1.3 (codice)

```
JS print(MARKER)
  → mongosh --file        → stdout bare-ish → scrub V5.1.3 → marker OK → PROBE_FILE_OK
  → printf load|mongosh   → stdout 28B framed → scrub V5.1.3 → 3×REDACTED → class B → FAIL
```

Ordine scrub V5.1.3: `looks_secret` → exact/quote-unwrap → else REDACTED.

---

## 4. Correzione V5.1.4 (locale, non installata)

### Scrub
1. secret-first invariato  
2. strip ANSI/CSI **solo per matching**; emit token nudo  
3. unwrap **una** coppia delimitatore da set fisso `" ' [ ] ( ) { }` con inner allowlist esatto  
4. strip prefissi fissi `"> "`, `"| "` solo se il resto è allowlist-form  

### Probe (fonte)
`env NO_COLOR=1 TERM=dumb FORCE_COLOR=0` sulle invocazioni mongosh.

### Telemetria
Feature strutturali sicure sulla prima riga contenente MARKER (len/flag ansi/quote/delim/prefix) — **nessun raw**.

### Path-lock
OUT_DIR `/tmp/g2b-mongo-v5-1-4`; reject V5.1.3/2/….

---

## 5. Hash artefatti V5.1.4 (staging)

| Artefatto | SHA-256 |
|-----------|---------|
| `g2b_mongo_ro_scrub_v5_1_4.py` | `9b56324284935b3d045c41682a0fcd541549868012b0bb661d18ee75f1b4ae01` |
| `g2b_mongo_ro_meta_io_v5_1_4.py` | `dbb56219e21b41065539f90f2a7147c820a462122c9a4d08f12a04fed4d8b64f` |
| `g2b_mongo_ro_load_telemetry_v5_1_4.py` | `4ecc9d7d6dd3f0586dc48b61fa3e6f16b9882939ba3d82457bb14cee2af9485f` |
| `probe_debug_v5_1_4.sh` | `8f797b7fbb5883b596e85edaf6540a5180f9fb669ffb025876541b22da6ad4af` |

### Storici immutati
| Artefatto | SHA-256 |
|-----------|---------|
| FAIL V5.1.2 | `b342a83dc233a81f8cc7a1ed13d5bedee0f76b3dff7c38382e860ba900feab2e` |
| FAIL V5.1.3 | `77e9d896a36af8924a5368118ff020d1f82b949132fbb5ecefa470226579c972` |
| scrub V5.1.3 | `6c17ff21d54ff65cbfc98287ba4c7f73189f4dfa4cf1892e8d0a5ccea3ce5249` |

---

## 6. Test

```text
comando: python3 -m unittest ... (embedded in _g2b09_finish_v514.py)
tests: 12
exit: 0
```

Copertura: quote regressione; ANSI/bracket/gt firme 28B; secret-first; embed/smart/nested fail-closed; gate rc0/rc≠0; NO_COLOR probe; immutabilità storici.

---

## 7. Matrice requisito / evidenza / verdetto

| Requisito | Evidenza | Verdetto |
|-----------|----------|----------|
| Diagnosi senza mongosh | enum + confronti hash | **PASS** |
| Quote non sufficiente | V5.1.3 quote PASS vs probe FAIL | **PASS** |
| Famiglie compatibili 28→48 | ANSI/gt/brackets synth | **PASS** |
| V5.1.4 corregge quelle famiglie | unit tests | **PASS** |
| Privacy secret-first | same-line secret fixtures | **PASS** |
| Gate invariato | PASS_GATE solo rc0+marker scrub | **PASS** |
| V5.1.2/3 immutati | hash | **PASS** |
| Nessun install/probe | — | **PASS** |

---

## 8. Limiti residui

| Limite | Impatto |
|--------|---------|
| Framing runtime ancora non byte-noto | prossimo probe (auth separata) userà forensic flags |
| Famiglie non coperte (embedding, smart quotes) | restano fail-closed (voluto) |
| Install / probe V5.1.4 | **non autorizzati qui** |

---

## 9. STOP

Attendo decisione Founder per eventuale install V5.1.4 e/o singolo probe.
