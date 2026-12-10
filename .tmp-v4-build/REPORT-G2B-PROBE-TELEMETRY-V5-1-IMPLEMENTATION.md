# REPORT — G2-B Probe Telemetry V5.1 Implementation

Data locale: 2026-12-03  
Autorizzazione: `OMNIA — AUTORIZZAZIONE ESPLICITA ALL'IMPLEMENTAZIONE`  
Ambito: path-lock remediation V5.1 + test isolati avversari + static check  
**Nessuna installazione · nessun probe · nessun mongosh operativo**

---

## 1. Verdetto complessivo

### V5.1 IMPLEMENTATION AND ISOLATED TESTS PASS — READY FOR OPERATIONAL PREFLIGHT

Suite: **35/35 OK**, exit code shell **0**.  
Nessuna scrittura operativa su `/tmp/g2b-mongo-v4`. Artefatti V5/V4 originali invariati.

---

## 2. Ricostruzione del difetto V5

Il preflight/install V5 è fallito perché **tre** componenti path-lockavano l’output su `/tmp/g2b-mongo-v4`, incompatibile con isolamento da evidenze V4 e con OUT_DIR dedicato `/tmp/g2b-mongo-v5`.

---

## 3. Matrice componenti / path / scritture (difetto → correzione)

| Componente | Path attuale (V5) | Operazione | Correzione V5.1 |
|------------|-------------------|------------|-----------------|
| `probe_debug_v5.sh` | `OUT_DIR=/tmp/g2b-mongo-v4` | init-dir, stage, meta, scrub staged | `probe_debug_v5_1.sh` → `/tmp/g2b-mongo-v5` |
| `probe_debug_v5.sh` | staged paths sotto v4 | scrittura staged | staged sotto v5 |
| `g2b_mongo_ro_load_telemetry_v5.py` | `PRODUCTION_OUT_DIR=…/v4` | persist scrubbed + meta | `…_v5_1.py` → `ALLOWED_OUT_DIR=…/v5` |
| `g2b_mongo_ro_meta_io_v4.py` | allowlist solo v4 | init/append/stage | **nuovo** `meta_io_v5_1.py` allowlist solo v5 |
| cleanup wrapper | solo mktemp | rm mktemp | invariato (mai OUT_DIR/V4) |
| scrub/js installati `/tmp/g2b_mongo_ro_*` | lettura sorgente | stage-dep → OUT_DIR | lettura OK; scrittura solo sotto v5 |

---

## 4. Architettura V5.1

```
probe_debug_v5_1.sh
├── g2b_mongo_ro_meta_io_v5_1.py     [init-dir/meta/stage/append — ONLY /tmp/g2b-mongo-v5]
├── g2b_mongo_ro_load_telemetry_v5_1.py  [evaluate gate + diag scrubbed — ONLY v5]
├── read-only deps: /tmp/g2b_mongo_ro_stdin_probe_v4.js, …_scrub_v4.py
└── OUT_DIR=/tmp/g2b-mongo-v5 (hard-lock; ENV override → STOP)
```

Nessuna invocazione di `meta_io` V4. Nessun fallback a v4.

---

## 5. Matrice path-lock

| Controllo | Esito | Evidenza |
|-----------|-------|----------|
| Destinazione V5 accettata (costante) | PASS | `ALLOWED_OUT_DIR="/tmp/g2b-mongo-v5"` |
| V4 rifiutata | PASS | `V4_PATH_REJECT` (tele+meta) |
| Path esterno / relativo / traversal / trailing `/` | PASS | test P04–P07 |
| Symlink OUT_DIR | PASS | P08 |
| Preesistente | PASS | P09 / META_DIR_EXISTS |
| Override env | PASS | P10–P11 `ENV_OVERRIDE_REJECT` |
| No overwrite diag | PASS | P12 |
| Regressione assenza OUT_DIR=v4 nei sorgenti V5.1 | PASS | P13 |

Limite dichiarato: race TOCTOU ridotta con `O_EXCL`/`O_NOFOLLOW`; non eliminabile al 100% su tutti i filesystem — fail-closed su collisione.

---

## 6. Matrice meta_io V5.1

| Controllo | Esito |
|-----------|-------|
| Creazione esclusiva dir/meta | PASS (M01) |
| Append solo meta autorizzato | PASS (M02) |
| Append senza create | STOP META_NOT_CREATED (M03) |
| Symlink | STOP (M04) |
| Preesistente non alterato | PASS (M05) |
| Scrittura fuori OUT_DIR | STOP (M06) |
| Dest V4 | STOP V4_PATH_REJECT (M07) |
| Stage esclusivo + collisione | PASS (M08) |
| subprocess/shell | assenti |
| NOFOLLOW/EXCL/CLOEXEC | richiesti; assenza → STOP |

Errore parziale: create esclusiva vuota poi write; se write fallisce → STOP senza dichiarare OK; non si cancellano preesistenti.

---

## 7. Matrice telemetria (semantica invariata)

| Caso | Classe / verdict | Esito test |
|------|------------------|------------|
| Marker stdout scrubbed | OK / PASS_GATE | T01 |
| Solo stderr | C / FAIL | T02 |
| Raw sì, scrub no | B / FAIL | T03 |
| Assente entrambi | A / FAIL | T04 |
| rc=0 senza marker | FAIL | T05 |
| Stream mancanti | STREAM_MISSING_UNVERIFIED STOP | T06 |
| Scrub/meta error | STOP | T07–T08 |
| No raw persistito | PASS | T09 |
| rc≠0 con marker | FAIL_LOAD_RC | T10 |
| mongosh exit 0 ≠ PASS | confermato (gate marker) | statico + T05 |

---

## 8. Matrice test avversari (eseguiti)

Comando:
```text
wsl python3 /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/test_probe_load_telemetry_v5_1.py
```
Risultato: `Ran 35 tests in 0.873s` / `OK` / `EXIT:0`

| ID | Scenario | Atteso | Effettivo | Verdetto |
|----|----------|--------|-----------|----------|
| P01–P13 | Path-lock / regressione V5 | PASS/STOP | come atteso | **PASS** |
| M01–M08 | Meta I/O | PASS/STOP | come atteso | **PASS** |
| T01–T10 | Telemetria | PASS/FAIL/STOP | come atteso | **PASS** |
| I01–I04 | Isolamento + hash V5 immutati | PASS | PASS | **PASS** |

Nessun test saltato.

---

## 9. Static check

| Controllo | Esito |
|-----------|-------|
| Import subprocess/network nei moduli V5.1 | assenti (I01) |
| Fallback operativo a meta_io V4 | assente |
| `OUT_DIR=/tmp/g2b-mongo-v4` nei V5.1 | assente (P13) |
| Cleanup tocca V4 | assente (I02) |
| Fixture non usano path operativi V4/V5 | monkeypatch temp (design test) |

---

## 10. Hash SHA-256 artefatti V5.1

| Artefatto | SHA-256 |
|-----------|---------|
| `g2b_mongo_ro_meta_io_v5_1.py` | `a2288d9e248dae4f74e0c15fff929b6c8a132e45884fcd4ad7c84bb374bfb8c9` |
| `g2b_mongo_ro_load_telemetry_v5_1.py` | `db6b833334dff3bcca9cedcdf934deb1dc112682d21906e2d17fc6f4885ee4bc` |
| `probe_debug_v5_1.sh` | `afac079cc17b645d81232b4efd1b58f593306ebdd846c4daa4e38a8b96d5b06a` |
| `test_probe_load_telemetry_v5_1.py` | `f2bb5dbb9c53ef9c0ceda36c31e1ec90a7a42f8d5883b9d3b1f73c0066f7a901` |

---

## 11–12. Confronto V5 / V4 invariati

| Artefatto V5 (non modificato) | SHA-256 (invariato) |
|-------------------------------|---------------------|
| `g2b_mongo_ro_load_telemetry_v5.py` | `31a3a914100895b160eb2c1ae0db0ace2c2d30abd2fefd9d8a643a69a7a5c2b7` |
| `probe_debug_v5.sh` | `75b2113086c7e05d47da2a07e699ba3df50f4424490cdec678dc0e35bdf2459f` |
| `test_probe_load_telemetry_v5.py` | `aebecad2c58e86aee21b301bb2e1cc58435bcb1038d05d8916b561d803745cf9` |

Archivio preservato / `/tmp/g2b-mongo-v4`: **non scritti** in questo ciclo (nessun accesso operativo di modifica). Verifica hash 12/12 non ripetuta qui — evidenza di non-scrittura = assenza di operazioni su quei path.

---

## 13. Limiti residui

1. Runtime operativo V5.1 (install + una probe) **non eseguito** — richiede auth Founder separata.  
2. Helper scrub/JS restano letti da install V4 in `/tmp` (nomi file, non OUT_DIR v4); stage scrive solo sotto v5.  
3. TOCTOU residuo mitigato ma non azzerabile su tutti i FS.  
4. Preflight operativo successivo dovrà verificare OUT_DIR v5 assente create-only e hash installati.

---

## 14. Operazioni non eseguite

- installazione in `/tmp`  
- `probe_debug_v5*.sh`  
- mongosh  
- runner / suite G2-B  
- rete / Railway / Mongo dati / `.env` / Git  

---

## 15. Prerequisiti per il successivo preflight operativo

1. Hash V5.1 ancora MATCH.  
2. Piano install create-only: `probe_debug_v5_1.sh`, `meta_io_v5_1.py`, `load_telemetry_v5_1.py` → `/tmp` (o path staging verificato).  
3. `/tmp/g2b-mongo-v5` assente (o cleanup dedicato autorizzato).  
4. `/tmp/g2b-mongo-v4` e preserved **non** toccati.  
5. Singola esecuzione solo dopo auth esplicita.

---

### V5.1 IMPLEMENTATION AND ISOLATED TESTS PASS — READY FOR OPERATIONAL PREFLIGHT
