#!/usr/bin/env python3
from pathlib import Path

text = r'''# REPORT — G2-B V5.1.1 Final Static Verification (pre-autorizzazione)

Data locale: 2026-12-04  
Ambiente: Ubuntu WSL, workspace `/mnt/c/OMNIA-LOCAL/omnia2`  
Mandato: verifica documentale/statica indipendente sul checkpoint V5.1.1  
**Nessuna modifica artefatti · nessuna installazione `/tmp` · nessun probe · nessun mongosh · nessuna suite rieseguita**

Report di riferimento letto integralmente:  
`.tmp-v4-build/REPORT-G2B-V5-1-1-REMEDIATION-AND-PREFLIGHT.md`

---

## 1. Verdetto complessivo

### PASS CON LIMITAZIONI

| Dimensione | Esito |
|------------|-------|
| Integrità hash V5.1.1 vs valori attesi | **PASS** (match byte-identico) |
| Immutabilità V4 / V5 / V5.1 | **PASS** |
| Perimetro path-lock / dipendenze wrapper | **PASS statico** |
| Fix hang FIFO su file speciale *già presente* | **PASS** (lstat pre-open + M10) |
| Chiusura race TOCTOU lstat→open (regular→FIFO) | **LIMITAZIONE** — `O_NONBLOCK` assente |
| Copertura test avversariale della race | **LIMITAZIONE** — solo FIFO preesistente (M10), no test di sostituzione |
| Probe reale / install | **NON VERIFICATO** (fuori perimetro; corretto) |

**Conclusione operativa:** il pacchetto V5.1.1 è integro e coerente con il preflight; il difetto CRLF e l’hang su FIFO *statico* risultano affrontati. Resta una lacuna TOCTOU documentata. Il pacchetto **può essere sottoposto** a nuova autorizzazione Founder per install + singolo probe **solo con accettazione esplicita** del residuo TOCTOU; altrimenti serve un micro-intervento locale (`O_NONBLOCK` + test race) **prima** dell’auth.

Questo verdetto **non** è un PASS del probe reale.

---

## 2. Matrice requisito → evidenza → esito

| Requisito | Evidenza concreta | Esito |
|-----------|-------------------|-------|
| Report preflight letto integralmente | Lettura completa del file (359 righe) | **PASS** |
| Quattro artefatti esistenti, regolari, non symlink | `exists=True`, `symlink=False`, `file`/`Path` | **PASS** |
| SHA-256 = valori attesi Founder | ricalcolo indipendente, 4/4 `match=True` | **PASS** |
| LF-only / CR=0 | `cr=0` su tutti i V5.1.1 | **PASS** |
| `lstat` precede `open` in `cmd_append` | `g2b_mongo_ro_meta_io_v5_1_1.py` L182–195 | **PASS** |
| Apertura con `O_NOFOLLOW` | flags L193: `O_WRONLY\|O_APPEND\|O_NOFOLLOW\|O_CLOEXEC` | **PASS** |
| `O_NONBLOCK` su append | assente in tutto il file (`HAS_O_NONBLOCK=False`) | **LIMITAZIONE** |
| `fstat` + check regular post-open | L203–205 | **PASS** |
| Identity `(st_dev, st_ino)` vs lstat | L206–207 `META_IDENTITY_CHANGED` | **PASS statico** |
| FIFO/symlink/dir/device rifiutati senza hang se presenti *prima* di open | L189–192 + M10 → `STOP:META_NOT_REGULAR` | **PASS** |
| Race regular→FIFO tra lstat e open | finestra aperta; open può bloccare prima di fstat | **LIMITAZIONE** |
| Fail-closed su errori path/env | `die("…")` / `SystemExit(1)` | **PASS statico** |
| Path-lock `/tmp/g2b-mongo-v5-1-1` | meta/tel/probe constants | **PASS** |
| Destinazione già esistente → STOP | `cmd_init_dir` `META_DIR_EXISTS`; stage `DEP_DST_EXISTS` | **PASS statico** (+ test M/P) |
| No overwrite artefatti precedenti | hash PREV match; nessuna scrittura su V4/V5/V5.1 | **PASS** |
| Gate PASS = rc0 + marker scrubbed stdout | telemetry `evaluate_load_streams` L406–410 | **PASS statico** |
| stderr-only / marker assente → FAIL | class C / FAIL_LOAD_MARKER | **PASS statico** (suite già eseguita ieri) |
| No persistenza raw | solo `*.scrub` via `persist_scrubbed_file` O_EXCL | **PASS statico** |
| No rete / no subprocess in helper Python | assenza import | **PASS statico** |
| OUT_DIR non creata in questo ciclo | `OUT_DIR_LEXISTS False` | **PASS** |
| Probe / mongosh non eseguiti | mandati rispettati; nessun entrypoint probe | **PASS** |

---

## 3. SHA-256 attesi e riscontrati

Verifica indipendente 2026-12-04 (ricalcolo, nessuna modifica).

| Artefatto | Atteso | Riscontrato | Match |
|-----------|--------|-------------|-------|
| `g2b_mongo_ro_meta_io_v5_1_1.py` | `7986013282706c661ed10bcf9ca1c9afcec44c7544c97a01b20605f1ab49c049` | idem | **YES** |
| `g2b_mongo_ro_load_telemetry_v5_1_1.py` | `8f49c38deb43915853ec8cf21c1a6f55d4b147c86178eef78bc3e8a973986c9a` | idem | **YES** |
| `probe_debug_v5_1_1.sh` | `5cd559cd54ec9d30f0eabb94a1bb7d4acebc23f50f0a4517850db8a06526757d` | idem | **YES** |
| `test_probe_load_telemetry_v5_1_1.py` | `23f6d9dfa3582deb9bf80c6b85b53bd936929bc8df950e6b19c4eb5777aa8ca3` | idem | **YES** |

Baseline precedenti (controllo immutabilità, non modificati):

| Artefatto | Match baseline report |
|-----------|------------------------|
| `g2b_mongo_ro_meta_io_v5_1.py` | YES `a2288d9e…b8c9` |
| `g2b_mongo_ro_load_telemetry_v5_1.py` | YES `db6b8333…e4bc` |
| `probe_debug_v5_1.sh` | YES `afac079c…b06a` |
| `test_probe_load_telemetry_v5_1.py` | YES `f2bb5dbb…a901` |
| `g2b_mongo_ro_load_telemetry_v5.py` | YES `31a3a914…c2b7` |
| `probe_debug_v5.sh` | YES `75b21130…459f` |
| `test_probe_load_telemetry_v5.py` | YES `aebecad2…5cf9` |

---

## 4. Analisi tecnica FIFO / TOCTOU

### 4.1 Sequenza effettiva in `cmd_append`

File: `g2b_mongo_ro_meta_io_v5_1_1.py` — funzione `cmd_append` (circa L176–213).

1. Path-lock stringa esatta (`assert_exact_meta_path`) + reject env.
2. **`os.lstat(meta_path)`** *prima* di qualsiasi `open` (L183–188).
3. Se symlink → `META_SYMLINK` (L189–190).
4. Se non regular (FIFO, dir, socket, device, …) → `META_NOT_REGULAR` (L191–192) **senza open** → niente hang sul caso *preesistente*.
5. `os.open(..., O_WRONLY|O_APPEND|O_NOFOLLOW|O_CLOEXEC)` (L193–195) — **senza `O_NONBLOCK`**.
6. `fstat(fd)` + `S_ISREG` (L203–205).
7. Confronto identità `(st_dev, st_ino) == st0` (L206–207) → altrimenti `META_IDENTITY_CHANGED`.
8. Write + fsync fail-closed.

**Punto 1 (controllo tipo prima dell’apertura):** **Sì**, per il path osservato al momento del lstat.

### 4.2 Finestra TOCTOU lstat → open

**Sì, rimane una finestra.**

Scenario:

1. `lstat` vede un file regolare (inode A).
2. Tra L192 e L195 un attore locale sostituisce il path con una **FIFO** (stesso pathname, inode B).
3. `O_NOFOLLOW` non aiuta: l’ultimo componente non è un symlink.
4. `open(O_WRONLY|O_APPEND)` su FIFO **senza reader** e **senza `O_NONBLOCK`** può **bloccare** indefinitamente.
5. In quel caso **non si raggiunge** `fstat` né `META_IDENTITY_CHANGED`.

Quindi:

- `lstat` da solo **non** elimina la race;
- `fstat` + identity chiudono la race **solo se open ritorna**;
- manca `O_NONBLOCK` (e relativa gestione `ENXIO`/`EAGAIN`) come protezione anti-hang sull’open.

### 4.3 Protezioni presenti / assenti

| Protezione | Presente? | Effetto |
|------------|-----------|---------|
| `lstat` pre-open | Sì | Rifiuta special *già presenti* |
| `O_NOFOLLOW` | Sì | Rifiuta sostituzione con symlink (ELOOP) |
| `O_NONBLOCK` | **No** | Non mitiga hang su FIFO post-lstat |
| `fstat` post-open | Sì | Verifica regular sul fd |
| Identity vs lstat | Sì | Rileva cambio inode *dopo* open riuscito |
| `O_EXCL` su create (`init-meta` / `stage-dep`) | Sì | Path di creazione esclusiva separato |

### 4.4 Tipi speciali

| Tipo | Se presente prima di open | Se introdotto tra lstat e open |
|------|---------------------------|--------------------------------|
| FIFO | rifiuto `META_NOT_REGULAR`, no hang | **possibile hang** (no O_NONBLOCK) |
| Symlink | `META_SYMLINK` / ELOOP | tipicamente ELOOP via O_NOFOLLOW |
| Directory / device / socket | `META_NOT_REGULAR` | open fallisce o non-regular post-fstat (non hang tipico come FIFO write) |

### 4.5 Fail-closed

Errori path/env/open/write → `die` / exit 1.  
Eccezione: la race FIFO può produrre **blocco** invece di STOP esplicito — questo è il residuo più rilevante.

### 4.6 Contesto di minaccia per G2-B locale

Nel flusso probe previsto, `OUT_DIR` e meta sono creati in esclusiva dallo stesso processo su path hard-lock. Un attacco TOCTOU richiede un attore locale concorrente sul pathname tra append. Rischio pratico più basso del bug originale di hang su fixture, ma **non zero** e **non chiuso dal codice**.

---

## 5. Copertura test avversariali

| Scenario | Copertura | Note |
|----------|-----------|------|
| FIFO già presente al path meta | **Sì** — `test_M10_special_file_rejected` | Atteso `SystemExit` / `META_NOT_REGULAR` |
| Symlink meta | **Sì** — M04 | |
| Collisione / no overwrite | **Sì** — M05, P14, M09 | |
| Path V4/V5 / env override | **Sì** — P* | |
| Telemetria marker/rc/scrub | **Sì** — T* | |
| Sostituzione regular→FIFO tra lstat e open | **No** | Nessun test TOCTOU/race in suite |
| Assert su `O_NONBLOCK` | **No** | Flag assente |

La suite isolata di ieri (55/55) **non** è stata rieseguita in questo ciclo (come da mandato). La copertura race resta una lacuna **statica** rispetto al codice attuale.

---

## 6. Dependency graph e perimetro di scrittura

### Wrapper `probe_debug_v5_1_1.sh` (statico)

```text
META_IO     = .../g2b_mongo_ro_meta_io_v5_1_1.py
TELEMETRY   = .../g2b_mongo_ro_load_telemetry_v5_1_1.py
PROBE_JS_SRC= /tmp/g2b_mongo_ro_stdin_probe_v4.js          # dipendenza esterna
SCRUB_PY_SRC= /tmp/g2b_mongo_ro_scrub_v4.py                 # dipendenza esterna
OUT_DIR     = /tmp/g2b-mongo-v5-1-1                         # unica OUT
OUT_META    = /tmp/g2b-mongo-v5-1-1/probe_debug_meta.txt
stage dst   = stdin_probe_staged.js / scrub_staged.py / meta_io_staged.py sotto OUT_DIR
cleanup     = solo mktemp del processo (stdout/stderr/scrub tmp)
```

Hard-lock: `OUT_DIR` / `OUT_META` confrontati letteralmente; reject V4 e V5; env override → STOP.

### Scritture previste (solo a runtime probe, non eseguite qui)

- Creazione esclusiva `/tmp/g2b-mongo-v5-1-1`
- Creazione esclusiva meta + stage-dep
- Append linee allowlist su meta
- Persistenza telemetria: solo `load_stdout.scrub` / `load_stderr.scrub` (scrubbed, O_EXCL)
- Nessuna scrittura su alberi V4/V5/V5.1

### Gate successo (statico)

PASS telemetria solo se `rc==0` **e** marker su stdout **scrubbed**; altrimenti FAIL_LOAD_*; errori scrub/meta/stream → STOP. Marker solo stderr → non PASS.

### Residuo preflight già dichiarato

Integrità runtime di `/tmp/g2b_mongo_ro_stdin_probe_v4.js` e scrub: **NON VERIFICATA** in V5.1.1 isolato — da includere nei check post-install dell’auth futura.

---

## 7. Attività non eseguite (conferma esplicita)

In questo ciclo **non** sono stati eseguiti:

- installazione in `/tmp`
- creazione di `/tmp/g2b-mongo-v5-1-1`
- esecuzione di `probe_debug_v5_1_1.sh`
- `mongosh` (anche `--nodb`)
- runner / suite operativa G2-B
- riesecuzione della suite isolata V5.1.1
- accesso MongoDB / Railway / reti
- lettura credenziali / `.env` / Auth B / Toshiba
- commit / push / merge / deploy
- modifica di qualsiasi artefatto V5.1.1 o precedente

`OUT_DIR` al termine: **assente** (`lexists=False`).

---

## 8. Blocker residui

| ID | Gravità | Descrizione | Impatto su auth Founder |
|----|---------|-------------|-------------------------|
| B1 | Medio (tecnico) | `cmd_append` senza `O_NONBLOCK`: TOCTOU lstat→open può ancora hangare su FIFO | Blocca la dichiarazione “race-closed”; **non** invalida hash/LF/path-lock |
| B2 | Basso (copertura) | Nessun test avversariale della race di sostituzione | Lacuna evidenza, non regressione hash |
| B3 | Operativo (già noto) | Deps `/tmp/*_v4.js` / scrub non verificate in questo ciclo | Da gate post-install |
| B4 | Fuori scope | Probe reale non eseguito | Atteso; non è PASS G2-B |

Nessun blocker di **integrità artefatto** (hash mismatch / CRLF / path-lock errato) emerso.

---

## 9. Conclusione netta

1. Il report di ieri è **coerente** con gli artefatti sul disco: SHA-256 riscontrati = attesi; precedenti immutati.
2. Il fix FIFO **risolve** l’hang su special file *preesistente* (causa della prima suite interrotta).
3. Il fix **non** chiude da solo la race TOCTOU: manca `O_NONBLOCK` (e relativa gestione errori) sull’open di `cmd_append`; `fstat`/identity non sono raggiungibili se open blocca.
4. Perimetro preflight (path-lock V5.1.1, no fallback, fail-closed telemetria, no raw persist, no rete nei helper) risulta **solido staticamente**.

### Raccomandazione al Founder

- **Opzione A — Auth con limitazione accettata:** autorizzare install V5.1.1 + **una** esecuzione probe, documentando B1 come rischio residuo accettato per il threat model locale single-process.
- **Opzione B — Intervento locale prima dell’auth:** micro-fix V5.1.1 su `cmd_append` (`O_NONBLOCK` + fail-closed su open non-blocking / identity) + test race; poi nuova verifica statica; poi auth.

**Non raccomandato:** dichiarare “FIFO/TOCTOU chiuso” o “probe PASS” sullo stato attuale.

---

## Appendice — riferimenti codice

```176:213:.tmp-v4-build/g2b_mongo_ro_meta_io_v5_1_1.py
def cmd_append(meta_path: str, line: str) -> None:
    ...
    # Pre-open lstat: refuse FIFO/special without blocking on open().
    try:
        st0 = os.lstat(meta_path)
    ...
    if not stat.S_ISREG(st0.st_mode):
        die("META_NOT_REGULAR")
    flags = os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW | os.O_CLOEXEC
    # <-- O_NONBLOCK assente
    fd = os.open(meta_path, flags)
    ...
    if (st.st_dev, st.st_ino) != (st0.st_dev, st0.st_ino):
        die("META_IDENTITY_CHANGED")
```

Helper di questa verifica (sola lettura hash/flag): `_static_verify_v5_1_1_hashes.py`  
STOP — fine verifica. Nessuna installazione / esecuzione operativa.
'''

out = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/REPORT-G2B-V5-1-1-FINAL-STATIC-VERIFICATION.md")
data = text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
if not data.endswith(b"\n"):
    data += b"\n"
assert b"\r" not in data
out.write_bytes(data)
import hashlib
print("WROTE", out.name, len(data), hashlib.sha256(data).hexdigest())
