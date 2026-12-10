# REPORT — G2-B Single Local Probe Execution V4

Data locale: 2026-12-03  
Autorizzazione: `OMNIA — AUTORIZZAZIONE ESPLICITA — UNA SOLA ESECUZIONE LOCALE PROBE G2-B`  
Esecuzioni del probe: **1** (nessun rilancio)

---

## Verdetto

### PROBE STOP — NO RETRY

Il probe è partito, ha superato il ramo `--file`, poi si è fermato con marker di STOP esplicito  
`STOP:PROBE_LOAD_FAIL` / `FAIL:PROBE_LOAD_MARKER` (exit code **1**).  
Nessun retry. Runner/suite/Mongo remoto/Railway **non** eseguiti.

---

## 1. Hash pre-esecuzione

| Artefatto | Tipo | SHA-256 | Baseline pre-flight | Esito |
|-----------|------|---------|---------------------|-------|
| `/tmp/probe_debug.sh` | file regolare, non symlink | `16ecbb13e4dc149d4f70d80979acbafd415a6cce5ad2ff2ddb85ed952e782de6` | uguale | **MATCH** |
| `/tmp/g2b_mongo_ro_scrub_v4.py` | file regolare | `b340a1f9c97a6dbda9b5d69897c63ee5ac7a39e7088da00b43ff51bd1819fd7f` | uguale | **MATCH** |
| `/tmp/g2b_mongo_ro_stdin_probe_v4.js` | file regolare | `2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d` | uguale | **MATCH** |
| `/tmp/g2b_mongo_ro_meta_io_v4.py` | file regolare | `b702c05f2cd6842cf0b114faba32a6e9352dcce1ce1365d9b03fbc080e112e83` | uguale | **MATCH** |

Post-esecuzione: gli stessi quattro hash risultano **invariati** (nessuna modifica agli script).

Nota nomi: i path installati usano underscore (`g2b_mongo_ro_*`), come nel pre-flight; coincidono con le dipendenze dirette del probe.

---

## 2. Precondizioni

| # | Controllo | Esito osservato |
|---|-----------|-----------------|
| 1 | `/tmp/probe_debug.sh` file regolare, non symlink | **PASS** (`-rw-------`, `test -L` → non symlink; `file` → Bourne-Again shell script) |
| 2 | SHA-256 = `16ecbb13…782de6` | **PASS** |
| 3 | Hash scrub / stdin JS / meta_io = baseline | **PASS** (tabella §1) |
| 4 | `/tmp/g2b-mongo-v4` assente | **PASS** (`SRC=ABSENT` pre-run) |
| 5 | `/tmp/g2b-mongo-v4-preserved` presente con 12 artefatti e hash inventario | **PASS** (12 file; hash identici a inventario / report preservazione) |
| 6 | Nessuna azione che ampli il perimetro (no env override impostati, no rete/SSH/.env/Git) | **PASS** (confine operativo rispettato dall’esecutore) |

**Tutte le precondizioni PASS → esecuzione unica autorizzata.**

---

## 3. Esecuzione

| Campo | Valore |
|-------|--------|
| Comando esatto | `wsl bash /tmp/probe_debug.sh` |
| Numero esecuzioni | **1** |
| Timestamp inizio (locale) | `2026-12-03T15:47:13+01:00` |
| Timestamp fine (locale) | `2026-12-03T15:47:29+01:00` |
| Exit code | **1** |
| Wrapper/tee | nessuno |
| Interruzione manuale | no |

### stdout (integrale osservato)

```text
PROBE_DEBUG_START
PROBE_FILE_OK
FAIL:PROBE_LOAD_MARKER
STOP:PROBE_LOAD_FAIL
```

### stderr

Vuoto / nessun contenuto osservato nel canale tool.

### Marker

- Completamento PASS: **assente**
- STOP: **`STOP:PROBE_LOAD_FAIL`** presente
- Fail intermedio: **`FAIL:PROBE_LOAD_MARKER`** presente
- Progressione parziale: `PROBE_DEBUG_START`, `PROBE_FILE_OK`

---

## 4. Inventario output post-esecuzione

Percorso confinato: **`/tmp/g2b-mongo-v4`** (creato dal probe; mode `0700`).  
Nessuna sottodirectory. Solo file regolari. Nessun symlink.

| File | Size | SHA-256 | Note |
|------|------|---------|------|
| `probe_debug_meta.txt` | 68 | `b106fb062ab670feee9f438744c6afba051ba22a62a3a2bce15267ddc751f9af` | meta probe |
| `stdin_probe_staged.js` | 29 | `2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d` | = hash sorgente JS |
| `scrub_staged.py` | 3107 | `b340a1f9c97a6dbda9b5d69897c63ee5ac7a39e7088da00b43ff51bd1819fd7f` | = hash sorgente scrub |
| `meta_io_staged.py` | 6297 | `b702c05f2cd6842cf0b114faba32a6e9352dcce1ce1365d9b03fbc080e112e83` | = hash sorgente meta_io |

### Contenuto meta (solo status, nessun secret)

```text
mongosh_version=ok
file_rc=0
file_stderr_scrubbed_bytes=0
load_rc=0
```

`stdin_probe_staged.js` contiene esclusivamente il marker atteso: `print("G2B_STDIN_PROBE_OK");`  
**Nessun secret / credential / URI osservato** nei quattro file prodotti.

### Fuori perimetro

| Controllo | Esito |
|-----------|-------|
| Artefatti nuovi solo sotto `/tmp/g2b-mongo-v4` | **PASS** (osservato) |
| `/tmp/g2b-mongo-v4-preserved` intatto (12 file, hash inventario) | **PASS** |
| Script `/tmp/probe_debug.sh` + helper invariati | **PASS** |
| Cleanup/cancellazioni manuali | **non eseguite** |

---

## 5. Matrice controllo / evidenza / verdetto

| Controllo | Evidenza | Verdetto |
|-----------|----------|----------|
| Avvio probe | stdout `PROBE_DEBUG_START` | osservato OK |
| `mongosh --version` / disponibilità | meta `mongosh_version=ok` | OK |
| Init OUT_DIR esclusivo | dir creata; pre-run era assente | OK |
| Stage dipendenze | 3 staged + hash = sorgenti | OK |
| Ramo `--file` (prima invocazione mongosh) | stdout `PROBE_FILE_OK`; meta `file_rc=0`, `file_stderr_scrubbed_bytes=0` | **PASS osservato** |
| Ramo `load(...)` — exit mongosh | meta `load_rc=0` | exit processo OK |
| Ramo `load(...)` — marker scrubbed | stdout `FAIL:PROBE_LOAD_MARKER` | **FAIL** |
| Completamento probe | `STOP:PROBE_LOAD_FAIL`; exit 1; nessun marker PASS finale | **STOP** |
| Contatto Mongo/Railway/rete/.env/SSH | non autorizzato; non eseguito da questo ciclo; meta senza URI | **confine rispettato** (non prova positiva di assenza totale lato binario mongosh) |
| Runner / suite / `debug_v4.py` | non invocati in questo ciclo | **confermato non eseguiti** |

Distinzione richiesta dal mandato:

- probe terminato con PASS → **no**
- probe terminato con limitazioni → **no** (c’è STOP esplicito, non un PASS parziale dichiarato)
- probe fermato da STOP → **sì** (`STOP:PROBE_LOAD_FAIL`)
- runtime non verificato → il ramo `load` marker resta **non dimostrato**; il solo `load_rc=0` non basta (conforme al divieto di dichiarare PASS su exit code/marker isolati)

---

## 6. STOP e anomalie

| Voce | Dettaglio |
|------|-----------|
| STOP | `STOP:PROBE_LOAD_FAIL` |
| Fail correlato | `FAIL:PROBE_LOAD_MARKER` |
| Anomalia | `load_rc=0` in meta ma marker load non accettato dopo scrub → fallimento sul controllo marker, non sull’exit di mongosh |
| Retry | **nessuno** (vietato) |
| Correzione automatica | **nessuna** |

---

## 7. Conferme di perimetro

- Runner: **non eseguito**
- Suite: **non eseguita**
- Checker / `debug_v4.py` / altri helper autonomi: **non eseguiti**
- Railway / MongoDB remoto o locale di prodotto / tunnel / rete operativa: **non acceduti** da questo mandato
- `.env` / segreti / SSH agent / Toshiba / VeraCrypt: **non acceduti**
- Git (commit/push/merge/deploy): **nessuna operazione**
- Modifica script/dipendenze: **nessuna**
- Cleanup manuale: **nessuno**
- Seconda esecuzione probe: **nessuna**

---

## 8. Stato percorsi a chiusura

| Percorso | Stato |
|----------|-------|
| `/tmp/g2b-mongo-v4` | **presente** — 4 file staged/meta della run STOP |
| `/tmp/g2b-mongo-v4-preserved` | **presente** — 12 artefatti, hash inventario invariati |
| `/tmp/probe_debug.sh` + helper V4 | **invariati** (hash baseline) |

Residuo: OUT_DIR della run STOP rimane sul filesystem; nessuna rimozione autorizzata in questo mandato.

---

### PROBE STOP — NO RETRY
