# REPORT — G2-B Diagnosi `PROBE_LOAD_MARKER` (documentazione + root cause)

Data locale: 2026-12-03  
Mandato: diagnosi forense / documentale — **nessuna nuova esecuzione** di probe, mongosh, load, `--file`, JS, scrub, helper, runner, suite  
Script analizzato (eseguito nella run STOP): `/tmp/probe_debug.sh` SHA-256 `16ecbb13e4dc149d4f70d80979acbafd415a6cce5ad2ff2ddb85ed952e782de6`  
Nota: `.tmp-v4-build/probe_debug.sh` ha hash **diverso** (`42424fc2…`) e **non** è lo script della run; non usarlo come SoT.

---

## Verdetto

### ROOT CAUSE PARTIALLY CONFIRMED

**Dimostrato:** il FAIL avviene perché, dopo `load_rc=0`, lo **stdout scrubbed** non contiene il marker; non perché l’exit code di mongosh sia fallito, non perché il marker atteso nel JS sia sbagliato, e non perché lo scrubber elimini una linea esatta `G2B_STDIN_PROBE_OK` (il ramo `--file` nella stessa run lo prova).

**Non dimostrabile con le sole evidenze residue:** se lo stdout grezzo del ramo load era vuoto, conteneva framing poi redatto in `[REDACTED_LINE]`, oppure il marker era solo su stderr. I mktemp sono stati rimossi dal `trap cleanup`; meta non registra byte/flag stderr del load.

Remediation minima **definita** (osservabilità fail-closed + albero decisionale + test isolati a fixture). **Non** si sostituisce `load()` con `--file` in questo ciclo.

---

## 1. Fonti documentali ufficiali

| Fonte | URL | Cosa documenta | Classificazione |
|-------|-----|----------------|-----------------|
| Write Scripts | https://www.mongodb.com/docs/mongodb-shell/write-scripts/ | `load()` esegue un `.js` **dall’interno** della shell; `--file`/`-f` esegue uno script **dalla CLI** senza console; tip: usare `printjson()` per rendere l’output visibile | **Documentato** |
| Options | https://www.mongodb.com/docs/mongodb-shell/reference/options/ | `--file`; `--nodb` (nessuna connessione DB all’avvio); `--quiet` salta messaggi di startup; per sessioni non interattive `--quiet` è default; `--no-quiet` lo disattiva; `--eval` stampa risultati dell’espressione | **Documentato** |
| Methods | https://www.mongodb.com/docs/mongodb-shell/reference/methods/ | `load()` carica ed esegue JS; `print()` / `printjson()` sono alias di `console.log()` | **Documentato** |
| require vs load | https://www.mongodb.com/docs/mongodb-shell/write-scripts/require-load-differences/ | `load()` opera in contesto *mongosh script* (path assoluti/relativi a CWD della shell) | **Documentato** |
| Changelog v2.2.0 (MONGOSH-1720 / 1721) | https://www.mongodb.com/docs/mongodb-shell/changelog/ | In modalità non interattiva: `--quiet` di default; **meccanismo di evaluation sostituito** (performance) | **Dipendente da versione** |

**Non documentato / non dimostrato dalle fonti ufficiali sopra:**

- che `printf 'load("…")\n' \| mongosh` garantisca lo stesso stdout di `mongosh --file` per lo stesso `print()`;
- che exit code `0` implichi presenza del testo di `print()` sullo stdout catturato;
- la ripartizione precisa stdout vs stderr di `print()`/`console.log()` sotto pipe + `--nodb` + `--quiet`;
- il contenuto esatto dello stream dopo MONGOSH-1720 per input da stdin.

Quindi: **successo di `load()` ≠ marker nello stream acquisito** (principio rispettato da questa diagnosi).

---

## 2. Inventario e hash dei quattro output (run STOP)

Percorso: `/tmp/g2b-mongo-v4` (non modificato in questa diagnosi).

| File | Tipo | Size | SHA-256 | Contenuto diagnostico (redatto) |
|------|------|------|---------|----------------------------------|
| `probe_debug_meta.txt` | ASCII text, mode `0600` | 68 | `b106fb062ab670feee9f438744c6afba051ba22a62a3a2bce15267ddc751f9af` | solo status: `mongosh_version=ok`, `file_rc=0`, `file_stderr_scrubbed_bytes=0`, `load_rc=0` — **nessun secret** |
| `stdin_probe_staged.js` | ASCII text | 29 | `2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d` | `print("G2B_STDIN_PROBE_OK");` + `\n` (byte `0a`) |
| `scrub_staged.py` | Python UTF-8 | 3107 | `b340a1f9c97a6dbda9b5d69897c63ee5ac7a39e7088da00b43ff51bd1819fd7f` | scrubber V4 (uguale all’helper installato) |
| `meta_io_staged.py` | Python ASCII | 6297 | `b702c05f2cd6842cf0b114faba32a6e9352dcce1ce1365d9b03fbc080e112e83` | I/O meta fail-closed |

Nessun URI / credential / token / valore `.env` osservato in questi quattro file.

Assenti (distrutti dal `cleanup` su EXIT): `stdout_tmp`, `stderr_tmp`, `scrub_out_tmp`, `scrub_err_tmp` del ramo load.

---

## 3. Ricostruzione del flusso effettivo

### 3.1 Preparazione

| Passo | File / funzione | Variabili | Stream | Exit / STOP |
|-------|-----------------|-----------|--------|-------------|
| init-dir / init-meta / stage-dep ×3 | `meta_io()` → `g2b_mongo_ro_meta_io_v4.py` poi staged | `OUT_DIR`, `OUT_META`, `PROBE_JS`, `SCRUB_PY`, `META_IO` | N/A | STOP se helper ≠ OK |
| emit start | `emit` | — | stdout allowlist | `PROBE_DEBUG_START` |
| version | `mongosh --version` | — | scartato | meta `mongosh_version=ok` |

### 3.2 Ramo A — `--file` (PASS osservato)

```
mongosh --nodb --quiet --file "$PROBE_JS" >"$stdout_tmp" 2>"$stderr_tmp"
```

| Passo | Dettaglio |
|-------|-----------|
| Produzione marker | JS staged: `print("G2B_STDIN_PROBE_OK");` → docs: alias `console.log()` |
| Acquisizione | stdout → `stdout_tmp`; stderr → `stderr_tmp` |
| Scrub | `sanitize_file` → `G2B_SCRUB_MODE=sanitize` su staged scrub; out → `scrub_out_tmp` / `scrub_err_tmp` |
| Exit code | `file_rc=0` (meta) |
| Marker check | `marker_present "$scrub_out_tmp"` → **PASS** (`PROBE_FILE_OK`) |
| Stderr scrubbed | `file_stderr_scrubbed_bytes=0` |

**Conclusione ramo A:** con lo stesso JS e lo stesso scrubber, una linea esatta `G2B_STDIN_PROBE_OK` **sopravvive** allo scrub e passa `grep -q`.

### 3.3 Ramo B — stdin `load()` (STOP osservato)

```
printf 'load("%s")\n' "$PROBE_JS" | mongosh --nodb --quiet >"$stdout_tmp" 2>"$stderr_tmp"
```

| Passo | File / funzione | Stream | Trasformazione | Esito run |
|-------|-----------------|--------|----------------|-----------|
| Preparazione comando | `probe_debug.sh` L147–148 | stdin mongosh = `load("/tmp/g2b-mongo-v4/stdin_probe_staged.js")\n` | path assoluto staged | — |
| Esecuzione JS | `load()` → esegue staged JS (docs) | interno mongosh | — | processo termina |
| Exit code | `rc_load` | — | `set +e` + `pipefail` → status ultimo elemento pipe | **`load_rc=0`** |
| Acquisizione | redirect shell | stdout→`stdout_tmp`, stderr→`stderr_tmp` | grezzi mai stampati | **non persistiti** (trap) |
| Scrub | `sanitize_file` L151–152 | grezzo→scrubbed | allowlist / redact | exit scrub 0 (altrimenti `SCRUB_FAILURE`) |
| Marker | `marker_present` L83–85, L158–160 | **solo** `scrub_out_tmp` (stdout) | `grep -q 'G2B_STDIN_PROBE_OK'` | **FAIL** |
| Decisione | `emit` + `die` | stdout probe | — | `FAIL:PROBE_LOAD_MARKER` / `STOP:PROBE_LOAD_FAIL` |
| Meta post-marker | L162 `load_stderr_scrubbed_bytes=…` | — | — | **non eseguita** (die prima) |

### 3.4 Dove il marker può essere perso

```
JS print() ──► (canale mongosh non osservato) ──► stdout_tmp e/o stderr_tmp
                      │
                      ├─► scrub_out_tmp ──► marker_present ──► PASS/FAIL   ← UNICO gate
                      └─► scrub_err_tmp ──► (byte count solo se si arriva a L162)
```

Punti di perdita possibili **dopo** la dimostrazione del ramo A:

1. mongosh non emette il marker su stdout nel percorso pipe/`load` (stdout vuoto o solo altro testo);
2. marker solo su stderr → gate stdout fallisce per costruzione;
3. marker su stdout ma in linea non allowlist-esatta → scrub → `[REDACTED_LINE]` → `grep` fallisce.

Il punto 3 **non** spiega una linea nuda `G2B_STDIN_PROBE_OK` (allowlist L17–22 di `scrub_staged.py`); spiegherebbe solo framing.

---

## 4. Matrice evidenza / ipotesi / verdetto

| Ipotesi | Evidenza | Verdetto |
|---------|----------|----------|
| Marker errato nel JS vs grep | JS = `print("G2B_STDIN_PROBE_OK");`; grep = `G2B_STDIN_PROBE_OK`; allowlist include la stessa stringa | **ESCLUSA** |
| `load_rc=0` prova il marker | meta `load_rc=0` + FAIL marker; docs non legano exit a print su stdout | **ESCLUSA come prova di successo semantico** |
| Scrubber elimina sempre il marker | stesso scrub + JS → `PROBE_FILE_OK` nella stessa run | **ESCLUSA** per linea allowlist esatta |
| Controllo sullo stream sbagliato (solo stdout) | codice L158 vs L152; stderr load non ispezionato; byte stderr load non in meta | **POSSIBILE** — non confermata senza contenuti |
| Marker assente già nello stdout grezzo | scrubbed out senza substring (implicito dal FAIL) ma grezzo non persistito | **POSSIBILE / non discriminata** |
| Framing → redazione → perdita substring | scrub: non-allowlist → `[REDACTED_LINE]`; grezzo assente | **POSSIBILE / non discriminata** |
| Differenza `--file` vs `load()`+pipe | docs: entry point diversi; changelog: eval non interattivo cambiato (v2.2+); run: file PASS / load FAIL | **CONFERMATA come divergenza osservata**; meccanismo interno mongosh **non** pin-pointato |
| Effetto `--quiet` che sopprime `print()` | docs: `--quiet` = startup messages; ramo `--file` usa `--quiet` e il print è visibile | **IMPROBABILE come causa unica**; non dimostrabile oltre |
| Pipe / exit code del processo sbagliato | `pipefail` + ultimo comando = mongosh; `load_rc=0` coerente | **NON supportata** come causa del FAIL marker |
| Confronto testuale troppo rigido su scrubbed | `grep -q` substring; allowlist scrub è riga intera | rigido sullo **scrub**, non sul grep; se la riga è esatta, passa |
| Versione mongosh specifica | solo `mongosh_version=ok` in meta — **nessuna stringa versione** | **UNVERIFIED** (gap diagnostico) |

Evidenza collaterale (archivio preservato, sola lettura pregressa, non rieseguita qui): runner V4 storico con `STOP:LOCAL_MONGOSH_NODB_PROBE_FAIL` dopo selftest, con `last_probe_meta` `rc=0 marker=ok` sul solo `--file` — **stesso schema** file OK / load fallisce. Rafforza la divergenza di percorso, non chiude stdout-vs-stderr.

---

## 5. Root cause

### Causa primaria (dimostrata)

Il contratto del ramo load fallisce in **`probe_debug.sh` L158–160**: dopo scrub, **`scrub_out_tmp` non contiene `G2B_STDIN_PROBE_OK`**, nonostante **`load_rc=0`**.

Catena dimostrata:

1. Il marker atteso è coerente (JS / grep / allowlist).
2. Lo scrubber in mode `sanitize` **non** è la causa primaria di distruzione di una linea esatta allowlist (prova: ramo `--file` PASS, stessi artefatti staged).
3. Quindi il percorso `printf \| mongosh --nodb --quiet` + `load(staged.js)` **non ha consegnato** al gate uno stdout scrubbed con marker, a differenza di `mongosh --nodb --quiet --file staged.js`.
4. `load_rc=0` misura solo l’exit del processo mongosh, non il contratto del marker (allineato alla documentazione ufficiale, che non afferma tale equivalenza).

### Causa secondaria / gap (non chiusi)

| ID | Descrizione | Impatto |
|----|-------------|---------|
| S1 | Nessuna persistenza di byte/flag `load_stdout_scrubbed_*` / `load_stderr_scrubbed_*` / `load_marker_on_*` prima del `die` | Impedisce di distinguere vuoto / stderr / framing |
| S2 | `trap cleanup` cancella i mktemp alla EXIT | Grezzi irrecuperabili post-run |
| S3 | Meta senza versione mongosh testuale | Non si ancora il caso a MONGOSH-1720 in modo forte |
| S4 | Gate marker ignora `scrub_err_tmp` | Se il marker fosse solo su stderr, il FAIL attuale è strutturale |

### Cosa **non** è la remediation

- **Non** dichiarare PASS su `load_rc=0`.
- **Non** sostituire automaticamente il ramo load con un secondo `--file` sul probe JS (indebolirebbe proprio il contratto stdin/`load` che il probe intende esercitare; vietato dal mandato decisionale finché non dimostrato).
- **Non** allargare l’allowlist scrub in modo generico per “far passare” framing opachi.

---

## 6. Remediation minima (per il successivo ciclo autorizzato)

### 6.1 Patch obbligatoria — osservabilità fail-closed (`probe_debug.sh`)

**File:** `/tmp/probe_debug.sh` (e la copia SoT di installazione autorizzata, non lo staging hash-divergente).  
**Funzioni:** blocco Invocation 2 (dopo `sanitize_file`, prima di ogni `die` del ramo load).

**Comportamento attuale:** su marker miss → emit + die; meta senza misure load oltre `load_rc`.

**Comportamento corretto (minimo):**

1. Dopo scrub del load, **sempre** (anche in caso di FAIL) append meta **solo** con valori controllati, es.:
   - `load_stdout_scrubbed_bytes=<n>`
   - `load_stderr_scrubbed_bytes=<n>`
   - `load_marker_stdout=yes|no`
   - `load_marker_stderr=yes|no`
2. Opzionale ma raccomandato: persistere sotto `OUT_DIR`, via `meta_io` / create esclusiva, **solo** copie **già scrubbate** (`load_stdout.scrub`, `load_stderr.scrub`) — mai i grezzi.
3. Poi applicare la decisione PASS/STOP come oggi (fail-closed invariato): PASS solo se `load_rc=0` **e** `load_marker_stdout=yes` (stderr da solo → FAIL dedicato, non PASS silenzioso).
4. Append anche `mongosh_version_string=…` redatti/troncati a un allowlist (es. solo match `^[0-9]+(\.[0-9]+){1,3}` da `mongosh --version`) — senza dump libero.

**Stdout/stderr:** invariata la policy “mai stampare raw”; il gate ufficiale resta **stdout scrubbed**, finché un ciclo Founder non autorizza un cambio di contratto.

**Exit code:** invariato — rc≠0 → `FAIL:PROBE_LOAD_RC`; rc=0 senza marker stdout → `FAIL:PROBE_LOAD_MARKER` (eventualmente sotto-codici `…_EMPTY` / `…_ON_STDERR` / `…_REDACTED_ONLY` derivati dai flag, senza leggere grezzi in chiaro nel log allowlist).

**Fail-closed:** non si abbassa; si arricchisce solo la telemetria allowlist.

**Rischio regressione:** basso se gli append usano `meta_io` esistente e stringhe fisse; attenzione a non introdurre `>>` bash su meta.

### 6.2 Albero decisionale — seconda patch (solo dopo evidenza discriminata)

| Esito osservabilità | Remediation successiva (ancora da autorizzare) |
|---------------------|--------------------------------------------------|
| `marker_stdout=yes` | Nessun cambio gate; investigare flakiness se ricompare FAIL |
| `marker_stdout=no`, `marker_stderr=yes` | **Non** promuovere stderr a PASS automatico. Introdurre `FAIL:PROBE_LOAD_MARKER_ON_STDERR` + (se Founder accetta) contratto esplicito “marker deve essere su stdout”; remediation lato invocazione per forzare print su stdout, **mantenendo** `load()` |
| entrambi `no`, bytes stdout=0 | Output vuoto con rc=0: remediation su **forma di invocazione che preservi `load()`** (es. valutare in ciclo dedicato `mongosh --nodb --quiet --eval 'load("…")'` come *host* del load, senza sostituire il probe JS con `--file`). Ogni alternativa richiede prova isolata + auth |
| stdout scrubbed solo `[REDACTED_LINE]`, marker no | Framing: **non** allentare scrub; correggere emissione affinché il marker sia linea allowlist-esatta; test di scrub su fixture framed |

**Esplicito:** `--file` sul probe JS **non** è autorizzato come sostituzione del ramo load in questa remediation.

### 6.3 Effetti su perimetro di sicurezza

| Controllo | Effetto patch 6.1 |
|-----------|-------------------|
| No raw mongosh in log | preservato |
| Scrub allowlist / deny | invariato |
| meta_io O_EXCL / NOFOLLOW | riusato |
| Superficie OUT_DIR | +meta keys; opzionale +2 file scrubbed |
| Fail-closed marker | preservato (anzi più diagnostico) |

---

## 7. Test isolati proposti (da **non** eseguire ora)

Harness: fixture su file temporanei + funzione estratta `marker_present` / eventuale `evaluate_load_streams` — **senza** mongosh, senza probe reale, senza rete.

| # | Caso | Input fixture | Atteso |
|---|------|---------------|--------|
| 1 | Marker nello stream corretto | stdout scrub = `G2B_STDIN_PROBE_OK\n`; stderr vuoto; rc=0 | PASS marker stdout |
| 2 | Marker assente | entrambi vuoti; rc=0 | FAIL `PROBE_LOAD_MARKER` (+ flag empty) |
| 3 | Marker nello stream sbagliato | stdout vuoto; stderr scrub = `G2B_STDIN_PROBE_OK\n`; rc=0 | FAIL dedicato on_stderr — **non** PASS |
| 4 | Output vuoto | bytes=0/0; rc=0 | FAIL empty |
| 5 | Scrubber elimina framing | grezzo `out: G2B_STDIN_PROBE_OK\n` → scrub `[REDACTED_LINE]` | FAIL marker; dimostra redazione framing |
| 6 | rc=0 ma marker assente | come #2 | FAIL marker (non PASS) |
| 7 | rc≠0 | rc=1 anche con marker | FAIL `PROBE_LOAD_RC` precede |
| 8 | Sensibili da redigere | grezzo con `mongodb://user:pass@host` + marker su altra riga | scrub redige URI; marker riga esatta sopravvive; raw mai in meta |

Test scrub unitari aggiuntivi (import `scrub_text` da copia sotto test path, non eseguire lo scrub di produzione come processo “helper operativo” nel senso del mandato probe): linea esatta / CRLF / spazi / ANSI / quoted.

---

## 8. Limiti residui

- Meccanismo interno mongosh (pipe/`load` vs `--file`) **non** chiuso senza telemetria della prossima run autorizzata o senza fixture equivalenti.
- Stringa versione mongosh assente dalla meta attuale.
- Analisi basata sullo script **installato** `/tmp/probe_debug.sh`; lo staging `.tmp-v4-build/probe_debug.sh` è **fuori hash** e non deve essere usato per patch finché non riallineato sotto auth.

---

## 9. Conferme di perimetro (questa diagnosi)

- `probe_debug.sh`: **non** rieseguito  
- mongosh / `load()` / `--file` / JS probe: **non** eseguiti  
- scrubber / helper / runner / suite / checker: **non** eseguiti come run operativa  
- simulazione di caricamento: **non** eseguita  
- Railway / MongoDB dati / rete operativa / SSH / `.env` / Toshiba / VeraCrypt / Git: **nessun accesso**  
- quattro output e archivio preservato: **non** cancellati né modificati  
- unico deliverable creato: questo report

---

### ROOT CAUSE PARTIALLY CONFIRMED
