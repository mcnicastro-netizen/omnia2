# REPORT — G2-B V5.1 Operational Preflight

Data locale: 2026-12-03  
Ambito: verifica **read-only** del pacchetto V5.1 prima di eventuale auth install/probe  
**Nessuna installazione · nessuna creazione `/tmp/g2b-mongo-v5` · nessun probe · nessun mongosh**

Dichiarazione sotto esame: `V5.1 IMPLEMENTATION AND ISOLATED TESTS PASS — READY FOR OPERATIONAL PREFLIGHT` (35/35).

---

## A. Verdetto complessivo

### V5.1 PREFLIGHT PASS — READY FOR SEPARATE INSTALL AND PROBE AUTHORIZATION

Il pacchetto V5.1 è coerente, path-locked su `/tmp/g2b-mongo-v5`, senza dipendenze di **scrittura** su V4.  
Pronto per una **autorizzazione separata** di install create-only + una sola probe — non per esecuzione in questo ciclo.

---

## B. Hash

### V5.1 (ricalcolati in questo ciclo)

| File | Atteso | Effettivo | Tipo | Verdetto |
|------|--------|-----------|------|----------|
| `g2b_mongo_ro_meta_io_v5_1.py` | `a2288d9e…b8c9` | `a2288d9e248dae4f74e0c15fff929b6c8a132e45884fcd4ad7c84bb374bfb8c9` | regular | **MATCH** |
| `g2b_mongo_ro_load_telemetry_v5_1.py` | `db6b8333…e4bc` | `db6b833334dff3bcca9cedcdf934deb1dc112682d21906e2d17fc6f4885ee4bc` | regular | **MATCH** |
| `probe_debug_v5_1.sh` | `afac079c…b06a` | `afac079cc17b645d81232b4efd1b58f593306ebdd846c4daa4e38a8b96d5b06a` | regular | **MATCH** |
| `test_probe_load_telemetry_v5_1.py` | `f2bb5dbb…a901` | `f2bb5dbb9c53ef9c0ceda36c31e1ec90a7a42f8d5883b9d3b1f73c0066f7a901` | regular | **MATCH** |

### V5 originali (ricalcolati — invariati)

| File | Atteso documentato | Effettivo | Verdetto |
|------|--------------------|-----------|----------|
| `g2b_mongo_ro_load_telemetry_v5.py` | `31a3a914…507e` → atteso report `31a3a914…c2b7` | `31a3a914100895b160eb2c1ae0db0ace2c2d30abd2fefd9d8a643a69a7a5c2b7` | **MATCH** |
| `probe_debug_v5.sh` | `75b21130…459f` | `75b2113086c7e05d47da2a07e699ba3df50f4424490cdec678dc0e35bdf2459f` | **MATCH** |
| `test_probe_load_telemetry_v5.py` | `aebecad2…5cf9` | `aebecad2c58e86aee21b301bb2e1cc58435bcb1038d05d8916b561d803745cf9` | **MATCH** |

---

## C. Grafo completo delle dipendenze

```
probe_debug_v5_1.sh
├── python3 (PATH) — locale
├── mongosh (PATH) — solo futura run: --version | --nodb --quiet --file | --nodb load()
├── META_IO = .tmp-v4-build/g2b_mongo_ro_meta_io_v5_1.py
│     └── stdlib only (os, errno, stat, sys) — mkdir/open/append/stage sotto /tmp/g2b-mongo-v5
├── TELEMETRY_PY = .tmp-v4-build/g2b_mongo_ro_load_telemetry_v5_1.py
│     └── stdlib + importlib load di scrub_text dal path staged
├── PROBE_JS_SRC = /tmp/g2b_mongo_ro_stdin_probe_v4.js     [READ only → stage]
├── SCRUB_PY_SRC = /tmp/g2b_mongo_ro_scrub_v4.py           [READ only → stage]
└── dopo stage (WRITE only under /tmp/g2b-mongo-v5):
      stdin_probe_staged.js | scrub_staged.py | meta_io_staged.py
      probe_debug_meta.txt | load_stdout.scrub | load_stderr.scrub
      mktemp ×4 (cleanup trap ONLY questi)
```

| Dipendenza | Percorso | Hash (questo ciclo) | Invocazione | FS | Subprocess/rete/DB | Necessaria install futura |
|------------|----------|---------------------|-------------|-----|--------------------|---------------------------|
| meta_io V5.1 | staging `.tmp-v4-build/…_v5_1.py` | `a2288d9e…` | `python3 META_IO …` | write **solo** `/tmp/g2b-mongo-v5` | no | sì (o restare su staging path) |
| telemetry V5.1 | staging | `db6b8333…` | `python3 TELEMETRY evaluate` | write scrubbed/meta sotto v5 | no | sì (idem) |
| wrapper V5.1 | staging | `afac079c…` | bash | crea OUT_DIR via meta_io; mktemp | mongosh solo a run | sì come entrypoint |
| JS probe | `/tmp/g2b_mongo_ro_stdin_probe_v4.js` | `2fc7023d…ec13d` | letto + staged; mongosh `--file`/`load` | read src; write staged v5 | no URI nel JS (`print("G2B_STDIN_PROBE_OK");`) | già in `/tmp`; verificare hash pre-run |
| scrubber | `/tmp/g2b_mongo_ro_scrub_v4.py` | `b340a1f9…9fd7f` | python sanitize stdin→stdout | read src; write staged v5; scrub su mktemp | no subprocess/socket/uri (scan) | già in `/tmp`; verificare hash pre-run |
| mongosh | PATH | n/d (binario) | `--nodb` only | — | DB reale: **non** via flag/URI nello script; trust binario locale | PATH |
| meta_io V4 / telemetry V5 / probe V5 | — | — | **non richiamati** dal wrapper V5.1 | — | — | no |

**Dipendenze “V4 di nome”:** solo helper JS/scrub installati come file `/tmp/g2b_mongo_ro_*` (non OUT_DIR `g2b-mongo-v4`). Contenuto verificato: JS = solo marker; scrub senza rete. Non sono un fallback di scrittura su `/tmp/g2b-mongo-v4`.

---

## D. Matrice delle scritture (isolamento)

| Funzione / sito | Apre/crea/append/cancella | Destinazione effettiva | Può raggiungere V4? |
|-----------------|---------------------------|------------------------|---------------------|
| `meta.cmd_init_dir` | mkdir 0700 | solo se path == `/tmp/g2b-mongo-v5` | **NO** (`V4_PATH_REJECT` / `META_DIR_REJECT`) |
| `meta.cmd_init_meta` | O_EXCL create | solo `…/v5/probe_debug_meta.txt` | **NO** |
| `meta.cmd_append` | O_APPEND | solo meta v5 | **NO** |
| `meta.cmd_stage_dep` | O_EXCL write | solo `v5/{stdin_probe,scrub,meta_io}_staged.*` | **NO** |
| `tel.persist_scrubbed_file` | O_EXCL | solo `v5/load_*.scrub` | **NO** |
| `tel.append_meta_line` | O_APPEND | meta allowlist v5 | **NO** |
| wrapper `sanitize_file` | redirect mktemp | mktemp only | **NO** |
| wrapper mongosh redirect | stdout/stderr | mktemp only | **NO** |
| wrapper `cleanup` | `rm -f` | **solo** 4 variabili mktemp | **NO** (non `rm` OUT_DIR/V4/preserved) |
| ENV `G2B_OUT_DIR` ecc. | — | wrapper+python → `ENV_OVERRIDE_REJECT` | **NO** |

Stringhe `g2b-mongo-v4` presenti **solo** come denylist / case reject — non come destinazione operativa.

---

## E. Gate telemetria — punto decisionale

Marker richiesto: `G2B_STDIN_PROBE_OK` (`MARKER` in `g2b_mongo_ro_load_telemetry_v5_1.py`).

**Decisione verdetto** — `evaluate_load_streams` L402–407:

```text
if rc != 0:          → FAIL_LOAD_RC
elif m_out:          → PASS_GATE   # m_out = marker in scrubbed stdout
else:                → FAIL_LOAD_MARKER
```

| Regola | Evidenza codice | Verdetto preflight |
|--------|-----------------|-------------------|
| PASS ⇒ marker stdout **dopo scrub** | `m_out = marker_present(scrubbed_out)` poi `PASS_GATE` | **PASS** |
| stderr-only ⇒ FAIL | `classify` → C; `m_out` false → FAIL_LOAD_MARKER | **PASS** |
| rc=0 senza marker ⇒ FAIL | ramo else | **PASS** |
| scrub/acquire/meta error ⇒ STOP | `TelemetryError` → `STOP:code` exit 1 | **PASS** |
| raw non persistiti | solo byte/boolean + file scrubbed | **PASS** |
| dati mancanti ⇒ UNVERIFIED/STOP | `STREAM_MISSING_UNVERIFIED` | **PASS** |
| mongosh exit 0 ≠ PASS | rc separato da `m_out` | **PASS** |

Emit: `emit_probe_messages` — exit 0 **solo** per `PASS_GATE`.

---

## F. Piano installazione futura (NON eseguito)

Non riusare `install_lf` V4 senza nuova analisi. Installazione **minima create-only**:

| Ordine | File sorgente | Destinazione proposta | Hash atteso | Permessi |
|--------|---------------|----------------------|-------------|----------|
| 1 | `g2b_mongo_ro_meta_io_v5_1.py` | `/tmp/g2b_mongo_ro_meta_io_v5_1.py` | `a2288d9e…` | `0600`, regular, no symlink |
| 2 | `g2b_mongo_ro_load_telemetry_v5_1.py` | `/tmp/g2b_mongo_ro_load_telemetry_v5_1.py` | `db6b8333…` | `0600` |
| 3 | `probe_debug_v5_1.sh` | vedi nota path sotto | `afac079c…` **se byte-identico** | `0700` |

**Nota path wrapper:** l’hash `afac079c…` incorpora `META_IO`/`TELEMETRY_PY` verso `.tmp-v4-build/…`.  
Due modalità ammesse in auth successiva (sceglierne **una**):

1. **Staging-bound (consigliata per prima run):** non riscrivere il wrapper; eseguire `bash` sul file staging (o copia byte-identica in `/tmp` che punta ancora allo staging). Hash post-install = atteso.  
2. **Fully-/tmp:** riscrivere i due path a `/tmp/g2b_mongo_ro_*_v5_1.py`, poi **nuovo** SHA-256 documentato e verificato post-install (file ≠ baseline staging).

Controlli obbligatori pre/post:

- destinazione assente → create O_EXCL / `cp` senza overwrite; collisione → **STOP** (non cancellare);  
- rifiuto symlink;  
- sha256sum post-write = atteso (o nuovo atteso se modalità 2);  
- **non** creare `/tmp/g2b-mongo-v5` in fase install (lo crea la probe via `init-dir`);  
- verificare pre-run: `/tmp/g2b-mongo-v5` **assente**; scrub/JS hash ancora MATCH; preserved non toccato;  
- STOP se qualsiasi check fallisce.

---

## G. Matrice finale

| Area | Evidenza | Verdetto |
|------|----------|----------|
| Hash V5.1 | 4/4 MATCH | **PASS** |
| Hash V5 originali | 3/3 MATCH invariati | **PASS** |
| Dipendenze | grafo completo; JS/scrub hash + no-net; mongosh solo futura | **PASS** |
| Path-lock | analisi scritture; denylist V4; no env override | **PASS** |
| Meta I/O | O_EXCL/NOFOLLOW; allowlist v5 | **PASS** |
| Gate telemetria | L402–407 + emit | **PASS** |
| Isolamento V4 | nessuna write API accetta v4 | **PASS** |
| Archivio preservato | 12 file presenti (ls); nessuna scrittura questo ciclo; hash 12/12 completi = **evidenza riportata** inventari precedenti, non ri-enumerati integralmente qui | **PASS** con limite residuo |
| Piano installazione | create-only verificabile; no install_lf cieco | **PASS** |
| Perimetro | nessuna operazione vietata eseguita | **PASS** |

---

## H. Limiti residui

1. Esecuzione probe / mongosh / creazione OUT_DIR v5: **non fatte**.  
2. Binario `mongosh` non hashed (trust ambiente locale).  
3. Re-hash integrale 12/12 preserved: non ripetuto per intero in questo ciclo (conteggio 12 sì).  
4. Scelta staging-bound vs rewrite-/tmp del wrapper da fissare nell’auth install.  
5. Pre-run operativo dovrà ancora verificare assenza di `/tmp/g2b-mongo-v5` e hash helper JS/scrub.

---

## I. Stato autorizzativo

- Installazione: **non eseguita**  
- Probe / mongosh / runner / suite: **non eseguiti**  
- Rete / Railway / Mongo dati / `.env` / Git: **nessun accesso**  
- `/tmp/g2b-mongo-v4` e preserved: **non modificati**  
- `/tmp/g2b-mongo-v5`: **non creato**

---

### V5.1 PREFLIGHT PASS — READY FOR SEPARATE INSTALL AND PROBE AUTHORIZATION
