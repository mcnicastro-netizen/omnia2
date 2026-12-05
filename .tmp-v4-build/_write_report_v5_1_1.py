#!/usr/bin/env python3
from pathlib import Path

report = r'''# REPORT — G2-B V5.1.1 Remediation and Operational Preflight

Data locale: 2026-12-03  
Ambiente: Ubuntu WSL (`Linux`, Python 3.10.6), workspace `C:\OMNIA-LOCAL\omnia2` via `/mnt/c/...`  
Mandato: ripresa e completamento locale V5.1.1 — **nessuna installazione `/tmp`, nessun probe, nessun mongosh, nessuna rete**

---

## 1. Executive verdict

**V5.1.1 IMPLEMENTATION + ISOLATED TESTS + OPERATIONAL PREFLIGHT PASS — READY FOR NEW FOUNDER AUTHORIZATION**

| Voce | Stato |
|------|-------|
| Artefatti V5.1.1 LF-only | **PASS verificato** |
| `bash -n probe_debug_v5_1_1.sh` | **PASS verificato** (exit 0) |
| Suite isolata | **PASS verificato** — Ran 55 tests, OK, exit 0 |
| Path-lock `/tmp/g2b-mongo-v5-1-1` | **PASS statico** |
| Immutabilità V4/V5/V5.1 | **PASS verificato** |
| OUT_DIR creata | **No** (`lexists=False`) |
| Probe eseguito | **No** |
| mongosh / rete / `.env` | **No** |
| Runtime probe / G2-B / Mongo RO Aggregation | **NON VERIFICATO** (fuori perimetro) |

Questo ciclo **non** dichiara probe PASS, G2-B PASS, Production integrity PASS, DR PASS o GTM readiness.

---

## 2. Stato iniziale e recupero del checkpoint

Ripresa dal lavoro già presente in `.tmp-v4-build/` senza rigenerare da zero i core già creati.

| Artefatto/attività | Stato al ripresa | Stato a chiusura |
|--------------------|------------------|------------------|
| `g2b_mongo_ro_meta_io_v5_1_1.py` | Creato | Creato + fix pre-open lstat |
| `g2b_mongo_ro_load_telemetry_v5_1_1.py` | Creato | Invariato rispetto a generazione |
| `probe_debug_v5_1_1.sh` | Creato, LF, `bash -n` PASS | Invariato |
| `test_probe_load_telemetry_v5_1_1.py` | Generato | Patch applicata |
| `_patch_test_v5_1_1.py` | Scritto, non applicato | Ispezionato e applicato |
| Suite isolata | Da eseguire | 55/55 PASS, exit 0 |
| Verifica indipendente | Da completare | VERIFY_PASS |
| Report finale | Da produrre | Questo documento |

Report diagnostico di riferimento: `REPORT-G2B-V5-1-POST-STOP-DIAGNOSIS.md`.

---

## 3. Causa dimostrata del difetto V5.1

Dal report diagnostico post-STOP:

- Bash 5.1.16 supporta `pipefail`.
- Lo script installato `/tmp/probe_debug_v5_1.sh` conteneva terminazioni **CRLF**.
- La riga effettiva era `set -Eeuo pipefail\r`.
- Bash interpreta `pipefail\r` come opzione non valida → exit **2**.
- SHA-256 installato = artefatto V5.1 approvato (`afac079c…b06a`): difetto **originario**, non corruzione post-install.
- `/tmp/g2b-mongo-v5` non creato: il probe non ha raggiunto le fasi successive.

Remediation: nuova generazione **V5.1.1** LF-only, path-lock su `/tmp/g2b-mongo-v5-1-1`, senza riuso dell’autorizzazione V5.1 per install/probe.

---

## 4. Ispezione e applicazione della patch

### 4.1 Precheck `_patch_test_v5_1_1.py`

| Controllo | Evidenza | Esito |
|-----------|----------|-------|
| File regolare / non symlink | `file` → Python script; `test ! -L` | **PASS verificato** |
| Sintassi | `python3 -m py_compile` → SYNTAX_OK | **PASS verificato** |
| SHA-256 (pre-apply) | `24e3ad7e26559f86d2ca078dd77d75f6c878e6e469e6206820eb13deecab6b1c` | registrato |
| Target unico di scrittura | solo `test_probe_load_telemetry_v5_1_1.py` (`p.write_bytes`) | **PASS statico** |
| Letture collaterali | solo hash read-only degli artefatti V5.1 per I04 | **PASS statico** |
| Probe / mongosh / rete / subprocess | assenti nel codice patch | **PASS statico** |

### 4.2 Operazioni della patch

1. Sostituisce asserzioni substring ingenue (`assertNotIn("…v5_1.py")`) con regex negative lookahead, evitando falsi positivi su `v5_1_1`.
2. Riscrive `test_I04_previous_generation_hashes_unchanged` con hash SHA-256 completi della baseline V5.1/V5 sul disco.
3. Normalizza LF e newline finale sulla sola suite.

### 4.3 Applicazione

Comando: `python3 _patch_test_v5_1_1.py` (cwd `.tmp-v4-build` in Ubuntu WSL)

| Momento | SHA-256 suite |
|---------|---------------|
| Prima | `18ecce17534ac7b8ac58e5b1f591063cb35f752504c9bd4cc98612421763e525` |
| Dopo | `23f6d9dfa3582deb9bf80c6b85b53bd936929bc8df950e6b19c4eb5777aa8ca3` |

Output patch: `PATCHED 23948 23f6d9dfa3582deb9bf80c6b85b53bd936929bc8df950e6b19c4eb5777aa8ca3`

---

## 5. Artefatti V5.1.1 finali

| Percorso | Ruolo | bytes | CR | SHA-256 |
|----------|-------|------:|----|---------|
| `.tmp-v4-build/g2b_mongo_ro_meta_io_v5_1_1.py` | I/O esclusivo / path-lock | 9195 | 0 | `7986013282706c661ed10bcf9ca1c9afcec44c7544c97a01b20605f1ab49c049` |
| `.tmp-v4-build/g2b_mongo_ro_load_telemetry_v5_1_1.py` | Gate telemetria load | 17729 | 0 | `8f49c38deb43915853ec8cf21c1a6f55d4b147c86178eef78bc3e8a973986c9a` |
| `.tmp-v4-build/probe_debug_v5_1_1.sh` | Wrapper probe (non eseguito) | 4671 | 0 | `5cd559cd54ec9d30f0eabb94a1bb7d4acebc23f50f0a4517850db8a06526757d` |
| `.tmp-v4-build/test_probe_load_telemetry_v5_1_1.py` | Suite isolata | 23948 | 0 | `23f6d9dfa3582deb9bf80c6b85b53bd936929bc8df950e6b19c4eb5777aa8ca3` |

### Modifica post-generazione autorizzata su meta_io

Durante la prima corsa della suite, `test_M10_special_file_rejected` (FIFO) andava in **hang** perché `cmd_append` apriva il path con `os.open` **prima** del check `S_ISREG` (open su FIFO senza reader blocca).

Fix V5.1.1 (solo nuova generazione):

- `lstat` pre-open → rifiuto immediato di symlink / non-regular (`META_SYMLINK` / `META_NOT_REGULAR`)
- dopo open, verifica identità `(st_dev, st_ino)` vs lstat (`META_IDENTITY_CHANGED`)

Evidenza runtime successiva: `STOP:META_NOT_REGULAR` + test ok, senza hang.

---

## 6. Grafo delle dipendenze

```text
probe_debug_v5_1_1.sh
  ├─ g2b_mongo_ro_meta_io_v5_1_1.py     (META_IO / stage-dep / append)
  ├─ g2b_mongo_ro_load_telemetry_v5_1_1.py  (evaluate load gate)
  ├─ /tmp/g2b_mongo_ro_stdin_probe_v4.js    (dep esterna staging — non eseguita qui)
  └─ /tmp/g2b_mongo_ro_scrub_v4.py         (dep esterna staging — non eseguita qui)

OUT_DIR hard-lock = /tmp/g2b-mongo-v5-1-1
OUT_META         = /tmp/g2b-mongo-v5-1-1/probe_debug_meta.txt
Reject espliciti = /tmp/g2b-mongo-v4(+preserved), /tmp/g2b-mongo-v5
Env override     = STOP (G2B_OUT_DIR / G2B_META / …)
```

Nessun import operativo di moduli `*_v5_1.py` / `*_v5.py` come destinazione della catena V5.1.1.

---

## 7. Matrice test / evidenza / verdetto

| Area | Controllo | Evidenza | Esito |
|------|-----------|----------|-------|
| Formato | LF-only / no CR / newline finale | suite F01 + verifier | **PASS verificato** |
| Shell | `bash -n` | exit 0 | **PASS verificato** |
| Shell | `set -Eeuo pipefail` interprete innocuo | `PIPEFAIL_OK` | **PASS verificato** |
| Formato | Fixture CRLF fallisce | F04 | **PASS verificato** |
| Formato | Detect missing NL / alter hash | F05/F06 | **PASS verificato** |
| Path | Lock `/tmp/g2b-mongo-v5-1-1` | P01 | **PASS verificato** |
| Path | Reject V4/V5/env/symlink/traversal | P02–P13 | **PASS verificato** |
| Path | No fallback moduli V5.1 | P15 | **PASS verificato** |
| FS | Exclusive create / no overwrite / stage | M01–M09 | **PASS verificato** |
| FS | Special file FIFO | M10 → META_NOT_REGULAR | **PASS verificato** |
| Telemetria | marker stdout+rc0 → PASS | T01 | **PASS verificato** |
| Telemetria | marker solo stderr → FAIL class C | T02 | **PASS verificato** |
| Telemetria | scrub rimuove marker → class B | T03 | **PASS verificato** |
| Telemetria | assente / empty / rc≠0 → FAIL | T04/T05/T10/T11 | **PASS verificato** |
| Telemetria | scrub/meta/stream errori → STOP | T06–T08 | **PASS verificato** |
| Telemetria | no raw persist (URI) | T09 | **PASS verificato** |
| Isolamento | no mongosh/subprocess in helper | I01 | **PASS verificato** |
| Isolamento | hash V4/V5/V5.1 immutati | I04 | **PASS verificato** |
| Isolamento | OUT_DIR assente | I05/I06 + post-suite | **PASS verificato** |
| Runtime probe | esecuzione reale mongosh load | non autorizzata | **NON VERIFICATO** |

---

## 8. Conteggio test e veri exit code

Comando esatto:
```bash
cd /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build
python3 test_probe_load_telemetry_v5_1_1.py
```

| Voce | Valore |
|------|--------|
| Python | 3.10.6 (`which python3` in Ubuntu WSL) |
| Tests | **Ran 55 tests in 0.880s** |
| Risultato unittest | **OK** |
| `SUITE_EXIT_CODE` | **0** |
| Log | `.tmp-v4-build/_v5_1_1_suite_output.txt` |

Nota: la prima esecuzione è stata interrotta per hang FIFO su M10; dopo il fix meta_io la suite è stata rieseguita integralmente con successo. I `STOP:*` stampati durante i test sono **attesi** (path reject / fail-closed), non fallimenti della suite.

---

## 9. Hash SHA-256 completi

### V5.1.1 (finali)

```text
7986013282706c661ed10bcf9ca1c9afcec44c7544c97a01b20605f1ab49c049  g2b_mongo_ro_meta_io_v5_1_1.py
8f49c38deb43915853ec8cf21c1a6f55d4b147c86178eef78bc3e8a973986c9a  g2b_mongo_ro_load_telemetry_v5_1_1.py
5cd559cd54ec9d30f0eabb94a1bb7d4acebc23f50f0a4517850db8a06526757d  probe_debug_v5_1_1.sh
23f6d9dfa3582deb9bf80c6b85b53bd936929bc8df950e6b19c4eb5777aa8ca3  test_probe_load_telemetry_v5_1_1.py
```

Rilettura verifier: hash coincidono; `VERIFY_PASS`.

### Baseline precedenti (immutabili, match=True)

```text
a2288d9e248dae4f74e0c15fff929b6c8a132e45884fcd4ad7c84bb374bfb8c9  g2b_mongo_ro_meta_io_v5_1.py
db6b833334dff3bcca9cedcdf934deb1dc112682d21906e2d17fc6f4885ee4bc  g2b_mongo_ro_load_telemetry_v5_1.py
afac079cc17b645d81232b4efd1b58f593306ebdd846c4daa4e38a8b96d5b06a  probe_debug_v5_1.sh
f2bb5dbb9c53ef9c0ceda36c31e1ec90a7a42f8d5883b9d3b1f73c0066f7a901  test_probe_load_telemetry_v5_1.py
31a3a914100895b160eb2c1ae0db0ace2c2d30abd2fefd9d8a643a69a7a5c2b7  g2b_mongo_ro_load_telemetry_v5.py
75b2113086c7e05d47da2a07e699ba3df50f4424490cdec678dc0e35bdf2459f  probe_debug_v5.sh
aebecad2c58e86aee21b301bb2e1cc58435bcb1038d05d8916b561d803745cf9  test_probe_load_telemetry_v5.py
```

---

## 10. Verifica LF-only e `bash -n`

| Controllo | Evidenza | Esito |
|-----------|----------|-------|
| CR count = 0 su tutti i V5.1.1 | verifier | **PASS verificato** |
| Newline finale | verifier | **PASS verificato** |
| `file probe_debug_v5_1_1.sh` | Bourne-Again shell script, UTF-8, **senza** “CRLF line terminators” | **PASS verificato** |
| `set -Eeuo pipefail\n` presente, non `\r` | F07 | **PASS verificato** |
| `bash -n` | `bash_n_rc=0` | **PASS verificato** |
| Interprete `pipefail` | `PIPEFAIL_OK` | **PASS verificato** |

---

## 11. Verifica filesystem e sicurezza

| Controllo | Evidenza | Esito |
|-----------|----------|-------|
| Creazione esclusiva O_EXCL | M01/M09 | **PASS verificato** |
| No overwrite meta/diag | M05/P14 | **PASS verificato** |
| Symlink reject | M04/P10 | **PASS verificato** |
| Special/FIFO pre-open | M10 + codice lstat | **PASS verificato** |
| Path traversal / trailing slash | P08/P09 | **PASS verificato** |
| Env override reject | P12/P13 | **PASS verificato** |
| Stage fuori OUT_DIR | M06 | **PASS verificato** |
| Cleanup solo mktemp | C02/I02 statico | **PASS statico** |
| Partial write policy | documentata in meta_io (`write_all` fail-closed) | **PASS statico** |
| Identity check append | `META_IDENTITY_CHANGED` | **PASS statico** (codice presente; esercitato indirettamente via M10 path) |

---

## 12. Test avversari e regressioni

Coperti dalla suite 55 test: CRLF, LF, bash -n, marker stdout/stderr, rc zero/nonzero, stream vuoti/redatti, scrub/meta errori, collisioni, symlink, FIFO, path override, reject V4/V5, dipendenze V5.1.1-only, cleanup non ricorsivo, no raw URI persist, hash baseline precedenti.

---

## 13. Immutabilità V4/V5/V5.1

Tutti gli hash baseline confrontati nel verifier e in I04: **match=True**. Nessuna modifica/cancellazione effettuata su quelle generazioni.

---

## 14. Assenza accessi remoti e segreti

| Controllo | Esito |
|-----------|-------|
| Nessun `subprocess`/`socket`/`requests` nei helper Python V5.1.1 | **PASS statico** |
| Nessuna lettura `.env` / URI / credenziali in questo ciclo | **PASS** (non eseguita) |
| Nessuna connessione Mongo/Railway | **PASS** (non eseguita) |
| Suite senza mongosh | **PASS verificato** (I01 + assenza spawn) |

---

## 15. Conferma: probe non eseguito

- Nessuna invocazione di `probe_debug_v5_1_1.sh` come entrypoint operativo.
- Solo `bash -n` (syntax check) e `bash -c 'set -Eeuo pipefail; echo …'` (interprete).
- I05/I06 e post-check: OUT_DIR assente.

**Esito: PASS verificato (assenza di esecuzione).**

---

## 16. Conferma: OUT_DIR non creata

```text
lexists(/tmp/g2b-mongo-v5-1-1) = False
OUT_DIR_ABSENT_OK
```

**Esito: PASS verificato.**

---

## 17. Limiti residui e rischi non verificati

| Limite | Stato |
|--------|-------|
| Installazione esclusiva in `/tmp` | **NON VERIFICATO** (non autorizzata) |
| Esecuzione probe end-to-end | **NON VERIFICATO** |
| Compatibilità reale `mongosh --nodb` + `load()` | **NON VERIFICATO** |
| Presenza/integrità deps `/tmp/g2b_mongo_ro_stdin_probe_v4.js` e scrub | **NON VERIFICATO** in questo ciclo |
| Comportamento su host non-WSL | **NON VERIFICATO** |
| Produzione / DR / GTM | fuori scope |

Rischio residuo noto della famiglia precedente: generazione shell su Windows senza enforcement LF → CRLF. Mitigato in V5.1.1 da scrittura/verifica byte-level e test F01/F04/F07; resta necessario che **ogni futura install** verifichi hash + `file` + assenza CR **dopo** la copia.

---

## 18. Piano di installazione futura (NON ESEGUITO)

Richiede **nuova autorizzazione Founder** dedicata a V5.1.1. La vecchia auth V5.1 **non** è valida.

### Sorgenti e hash attesi

| Sorgente staging | Destinazione proposta | Hash atteso | Mode |
|------------------|----------------------|-------------|------|
| `g2b_mongo_ro_meta_io_v5_1_1.py` | `/tmp/g2b_mongo_ro_meta_io_v5_1_1.py` (o path staging-bound documentato) | `7986013282706c661ed10bcf9ca1c9afcec44c7544c97a01b20605f1ab49c049` | `600`/`700` |
| `g2b_mongo_ro_load_telemetry_v5_1_1.py` | analogo | `8f49c38deb43915853ec8cf21c1a6f55d4b147c86178eef78bc3e8a973986c9a` | `600`/`700` |
| `probe_debug_v5_1_1.sh` | `/tmp/probe_debug_v5_1_1.sh` | `5cd559cd54ec9d30f0eabb94a1bb7d4acebc23f50f0a4517850db8a06526757d` | `700` |

### Modalità

1. Creazione **esclusiva** (O_EXCL / no overwrite); rifiuto se destinazione esiste.
2. Nessuna conversione “in place” di V5.1.
3. Verifica pre: destinazioni assenti; OUT_DIR `/tmp/g2b-mongo-v5-1-1` assente; no symlink.
4. Copia atomica da staging → dest; `sha256sum` post-install = atteso; `file` senza CRLF; `bash -n` exit 0; `grep -a $'\r'` assente.
5. Path-lock: wrapper deve puntare ai moduli V5.1.1 e `OUT_DIR=/tmp/g2b-mongo-v5-1-1`.
6. Dipendenze probe JS/scrub: verificare presenza e hash dichiarati nell’auth futura.
7. STOP se collisione, hash mismatch, CR rilevato, symlink, env override.

### Post-install checks (prima del probe)

- hash match
- LF-only
- `bash -n`
- OUT_DIR ancora assente fino all’avvio autorizzato del probe

---

## 19. Gate per nuova autorizzazione Founder

### Comando unico previsto per futura esecuzione autorizzata

```bash
/bin/bash /tmp/probe_debug_v5_1_1.sh; echo PROBE_EXIT:$?
```

Acquisizione affidabile del codice di uscita: usare lo status di bash dopo l’entrypoint (`PROBE_EXIT:$?`), non affidarsi solo a grepping dello stdout.

### Condizioni di GO per l’auth futura

- [ ] Auth Founder esplicita per **install V5.1.1** + **singolo probe**
- [ ] Hash staging invariati rispetto a questa tabella
- [ ] Installer exclusive ispezionato prima dell’uso
- [ ] Post-install: hash + LF + `bash -n` PASS
- [ ] Nessun riuso auth V5.1
- [ ] Scope: un solo run; no rete commerciale; no Production Mongo oltre il perimetro già deciso per G2-B locale

### Verdetto di questo ciclo

**V5.1.1 IMPLEMENTATION + ISOLATED TESTS + OPERATIONAL PREFLIGHT PASS — READY FOR NEW FOUNDER AUTHORIZATION**

---

## Appendice — evidenze operative

- Suite log: `_v5_1_1_suite_output.txt`
- Verifier log: `_v5_1_1_verify_output.txt`
- Diagnosi V5.1: `REPORT-G2B-V5-1-POST-STOP-DIAGNOSIS.md`
'''

out = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/REPORT-G2B-V5-1-1-REMEDIATION-AND-PREFLIGHT.md")
data = report.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
if not data.endswith(b"\n"):
    data += b"\n"
assert b"\r" not in data
out.write_bytes(data)
import hashlib
print("REPORT", len(data), hashlib.sha256(data).hexdigest())
