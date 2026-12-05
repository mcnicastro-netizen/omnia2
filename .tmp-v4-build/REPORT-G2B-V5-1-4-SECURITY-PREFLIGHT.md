# REPORT — G2-B V5.1.4 Security Preflight (STEP G2B-10)

Data: 2026-12-04  
Autorizzazione: **STEP G2B-10**  
Install / probe / mongosh: **NON eseguiti**

---

## 1. Verdetto finale

### PASS — V5.1.4 hardenata e validata localmente; pronta per valutazione autorizzativa di installazione

| Significato | Non significa |
|-------------|---------------|
| Bypass ANSI-split secret chiuso; suite avversariale verde | Installazione autorizzata |
| Emissione mongosh unificata via `run_mongosh` | Probe runtime PASS |
| Gate invariato | Framing byte-for-byte noto |

---

## 2. Inventario e preservazione

| Artefatto | SHA-256 | Note |
|-----------|---------|------|
| scrub PRE-G2B10 | `9b56324284935b3d045c41682a0fcd541549868012b0bb661d18ee75f1b4ae01` | snapshot preservato |
| scrub V5.1.4 (hard) | `ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced` | post G2B-10 |
| meta_io V5.1.4 | `dbb56219e21b41065539f90f2a7147c820a462122c9a4d08f12a04fed4d8b64f` | |
| telemetry V5.1.4 | `4ecc9d7d6dd3f0586dc48b61fa3e6f16b9882939ba3d82457bb14cee2af9485f` | |
| probe V5.1.4 | `60b89bbc03373d10d949e24f69c4e250b19220817ea0cad178ebb922881c6bd3` | |
| JS V5.1.4 | `2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d` | |
| installer (non eseguito) | `0b13ac401cfe2f6ad10eb8762648aad1328f966569589311dcf4a15ed3dd9875` | |
| scrub V5.1.3 | `6c17ff21d54ff65cbfc98287ba4c7f73189f4dfa4cf1892e8d0a5ccea3ce5249` | immutato |
| FAIL V5.1.2 | `b342a83d…` | immutato |
| FAIL V5.1.3 | `77e9d896…` | immutato |
| OUT_DIR v5-1-2 / v5-1-3 | presenti | non toccati |
| OUT_DIR v5-1-4 | assente | corretto |

---

## 3. Strategia: emissione alla fonte

Percorso: JS `print(MARKER)` → mongosh (file|stdin load) → raw → scrub → gate.

### Correzioni emissione (preferite)
1. Helper unico `run_mongosh()` con `NO_COLOR=1 TERM=dumb FORCE_COLOR=0 MONGODB_FORCE_COLOR=0`.
2. Applicato a **tutte** le invocazioni: `--version`, `--file`, pipeline `load()`.
3. `env` agisce sul **processo mongosh** (anche in pipeline: a destra di `|`).
4. JS dedicato `g2b_mongo_ro_stdin_probe_v5_1_4.js` = solo `print("G2B_STDIN_PROBE_OK");`.

### Limite dimostrato
La presenza di queste variabili **non prova** da sola output senza framing (no mongosh in questo step). Restano come hardening di emissione + difesa scrub.

---

## 4. Hardening scrub (G2B-10)

| Prima (PRE-G2B10) | Dopo |
|-------------------|------|
| `looks_secret` solo su riga grezza | anche su testo **post-strip ANSI** |
| rischio secret spezzato da CSI | **chiuso** (`pass\x1b[0mword=…`) |
| prefisso/delim/ANSI | invariati come ampiezza; secret-first rafforzato |

Nessuna whitelist ampia; nessun marker embedded; nessun PASS su solo `load_rc=0`.

---

## 5. Matrice avversariale (sintesi)

| Famiglia | Esempio | Atteso | Esito |
|----------|---------|--------|-------|
| bare/quote/bracket/gt/ANSI | `\x1b[0m[MARKER]` | keep | PASS |
| CSI incompleto | `\x1b[0MARKER` | redact | PASS |
| nested/mismatch delim | `[[MARKER]]`, `[MARKER)` | redact | PASS |
| prefisso ripetuto | `> > MARKER` | redact | PASS |
| secret same-line | `MARKER password=` | redact | PASS |
| ANSI-split secret | `pass\x1b[0mword=` | redact | PASS |
| smart/BOM/ZWSP/embed | | redact | PASS |
| gate rc0+marker | | PASS_GATE | PASS |
| gate secret / rc≠0 | | FAIL_* | PASS |

---

## 6. Suite

```text
comando: python3 .tmp-v4-build/_g2b10_harden_and_preflight.py
tests: 14
exit: 0
```

`bash -n probe_debug_v5_1_4.sh` → 0  
`py_compile` scrub/meta/tele/installer → 0  

---

## 7. Preflight installer (NON eseguito)

File: `_install_v5_1_4_exclusive.py`

| Controllo | Stato |
|-----------|-------|
| O_EXCL / O_NOFOLLOW / O_CLOEXEC | presente |
| OUT_DIR `/tmp/g2b-mongo-v5-1-4` assente richiesto | sì |
| Forbid v5-1-2 / v5-1-3 paths | sì |
| Hash pin artefatti | sì |
| Mode 0600/0700 | sì |
| Esecuzione in G2B-10 | **NO** |

---

## 8. Matrice requisito / evidenza / verdetto

| Requisito | Evidenza | Verdetto |
|-----------|----------|----------|
| Preservazione storici | hash + OUT dirs | **PASS** |
| Secret-first + ANSI-split | test secret variants | **PASS** |
| Delim/prefix non ricorsivi | nested/repeat tests | **PASS** |
| Emissione run_mongosh | probe source review | **PASS** |
| Gate invariato | tele integration | **PASS** |
| Nessun install/probe | — | **PASS** |

---

## 9. Limiti residui

| Limite | Impatto |
|--------|---------|
| Framing runtime ancora non byte-noto | serve probe auth-separato |
| NO_COLOR non dimostrabile senza mongosh | rischio residuale accettato per install decision |
| JS ancora da installare in `/tmp` | incluso nell'installer futuro |

---

## 10. Condizioni step successivo

Install V5.1.4 richiede **nuova auth** e deve usare `_install_v5_1_4_exclusive.py` una sola volta, O_EXCL, senza toccare V5.1.2/3.  
Probe: auth ulteriore e separata.

---

## 11. STOP

PASS G2B-10 = validazione locale. Attendo decisione Founder.
