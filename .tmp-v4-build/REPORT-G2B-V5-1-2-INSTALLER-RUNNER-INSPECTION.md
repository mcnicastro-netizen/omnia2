# REPORT — Ispezione runner `_run_install_v5_1_2.sh` (FASE 2)

Data: 2026-12-04  
Mandato Founder: **sola ispezione** — nessun `sed -i`, nessuna esecuzione, nessuna installazione, nessun probe.

---

## 1. Verdetto ispezione

### ANOMALIA — STOP PRIMA DELL'ESECUZIONE

| Controllo | Esito |
|-----------|-------|
| File esiste | **PASS** |
| File regolare / non symlink | **PASS** |
| SHA-256 calcolato | **PASS** (vedi sotto) |
| Formato LF-only (senza conversione) | **FAIL — CRLF/CR presenti** |
| `bash -n` (solo sintassi) | **FAIL** (exit 2) |
| Inventario comandi prodotto | **PASS** |
| Perimetro V5.1.2 | vedi analisi |
| Pronto all'esecuzione | **NO** — richiedere decisione Founder su conversione LF |

---

## 2. Identità file

| Campo | Valore |
|-------|--------|
| Percorso | `/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_run_install_v5_1_2.sh` |
| Tipo | regolare=True, symlink=False |
| Bytes | 1484 |
| SHA-256 | `de4a68b8da9616e3a338849617d2b8c00309ea5fed79447918f23ece603dc7d1` |
| CR (`0x0d`) count | **47** |
| LF (`0x0a`) count | 47 |
| Sequenze CRLF | **47** |
| `file`-equivalente | shell script con terminatori CRLF |

### Anomalia CRLF

Lo script runner contiene byte CR. **Non è stato convertito** in questo ciclo.  
Eseguire uno shell script CRLF con `set -Eeuo pipefail` rischia lo stesso fallimento storico V5.1 (`pipefail\r`).  
Qualsiasi conversione LF richiede **decisione Founder separata**, poi ricalcolo hash e nuova ispezione.

---

## 3. `bash -n`

```text
command: bash -n /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_run_install_v5_1_2.sh
exit: 2
stdout: ''
stderr: "/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_run_install_v5_1_2.sh: line 28: syntax error near unexpected token `$'do\\r''\n/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_run_install_v5_1_2.sh: line 28: `for f in /tmp/g2b_mongo_ro_meta_io_v5_1_2.py /tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py /tmp/probe_debug_v5_1_2.sh; do\n'\n"
```

Nota: `bash -n` valida la sintassi; **non** esegue installazione. Con CRLF l’esito di `bash -n` può comunque essere non-zero o fuorviante — riportato com’è.

---

## 4. Inventario comandi (linee non-commento)

- L2: `set -Eeuo pipefail`
- L3: `BASE=/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build`
- L4: `cd "$BASE"`
- L6: `python3 - <<'PY'`
- L7: `from pathlib import Path`
- L8: `import hashlib`
- L9: `p = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_install_v5_1_2_exclusive.py")`
- L10: `d = p.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")`
- L11: `p.write_bytes(d)`
- L12: `print("installer_cr", d.count(13), "sha", hashlib.sha256(d).hexdigest())`
- L13: `PY`
- L15: `echo "=== PRE-INSTALL HASH RECHECK ==="`
- L16: `python3 _precheck_v5_1_2_ops.py`
- L18: `echo "=== INSTALL INVENTORY ==="`
- L19: `echo "WRITE /tmp/g2b_mongo_ro_meta_io_v5_1_2.py mode 0600 O_EXCL"`
- L20: `echo "WRITE /tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py mode 0600 O_EXCL"`
- L21: `echo "WRITE /tmp/probe_debug_v5_1_2.sh mode 0700 O_EXCL"`
- L22: `echo "NO OUT_DIR create; NO overwrite; NO path rewrite"`
- L24: `echo "=== INSTALL ONCE ==="`
- L25: `python3 _install_v5_1_2_exclusive.py`
- L27: `echo "=== POST-INSTALL ==="`
- L28: `for f in /tmp/g2b_mongo_ro_meta_io_v5_1_2.py /tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py /tmp/probe_debug_v5_1_2.sh; do`
- L29: `ls -la "$f"`
- L30: `file "$f"`
- L31: `if [ -L "$f" ]; then echo SYMLINK_FAIL; exit 1; fi`
- L32: `echo NOT_SYMLINK`
- L33: `sha256sum "$f"`
- L34: `done`
- L35: `bash -n /tmp/probe_debug_v5_1_2.sh`
- L36: `echo INSTALLED_BASH_N_OK`
- L37: `if [ -e /tmp/g2b-mongo-v5-1-2 ] || [ -L /tmp/g2b-mongo-v5-1-2 ]; then`
- L38: `echo OUT_DIR_UNEXPECTED; exit 1`
- L39: `fi`
- L40: `echo OUT_DIR_STILL_ABSENT`
- L42: `echo "=== PREV IMMUTABLE ==="`
- L43: `sha256sum \`
- L44: `g2b_mongo_ro_meta_io_v5_1_1.py \`
- L45: `probe_debug_v5_1_1.sh \`
- L46: `probe_debug_v5_1.sh \`
- L47: `g2b_mongo_ro_meta_io_v5_1.py`


---

## 5. Inventario effetti

### Scritture / installazione potenziali (se lo script venisse eseguito)

Lo script, **se eseguito**, farebbe in sequenza:

1. **Modifica** `_install_v5_1_2_exclusive.py` (strip CR via Python rewrite) — effetto collaterale sul filesystem staging.
2. Esegue `_precheck_v5_1_2_ops.py` (sola lettura hash/deps — ok se isolato).
3. Stampa inventario testuale.
4. **Esegue** `python3 _install_v5_1_2_exclusive.py` → crea in esclusiva:
   - `/tmp/g2b_mongo_ro_meta_io_v5_1_2.py`
   - `/tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py`
   - `/tmp/probe_debug_v5_1_2.sh`
5. Verifiche post-install (`ls`, `file`, `sha256sum`, `bash -n` sul probe installato).
6. Controlla assenza OUT_DIR `/tmp/g2b-mongo-v5-1-2`.
7. `sha256sum` su artefatti precedenti (sola lettura).

### Percorsi /tmp rilevati nel testo

- `/tmp/g2b-mongo-v5-1-2`
- `/tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py`
- `/tmp/g2b_mongo_ro_meta_io_v5_1_2.py`
- `/tmp/probe_debug_v5_1_2.sh`
- `/tmp/probe_debug_v5_1_2.sh;`

### Riferimenti V5.1.2

- `/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_install_v5_1_2_exclusive.py`
- `/tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py`
- `/tmp/g2b_mongo_ro_meta_io_v5_1_2.py`
- `/tmp/probe_debug_v5_1_2.sh`
- `_install_v5_1_2_exclusive.py`
- `_precheck_v5_1_2_ops.py`

### Operazioni pericolose / rilevanti (statico)

| Pattern | Presente |
|---------|----------|
| `sed -i` nello script | False |
| `rm` / delete | False |
| Chiama installer esclusivo | True |
| Esegue probe | True |
| Invoca mongosh | False |

### Cancellazioni

Nessun `rm -rf` / `unlink` dichiarato nel runner.  
L’installer chiamato è create-only O_EXCL (ispezionato separatamente in precedenza).

### Overwrite

Il runner non fa overwrite diretto; delega a installer O_EXCL.  
**Però** il runner **riscriverebbe** `_install_v5_1_2_exclusive.py` (strip CR) prima dell’install — modifica staging non equivalente a “sola installazione”.

### Perimetro versioni precedenti

Non tocca path V4/V5/V5.1/V5.1.1 come destinazioni di scrittura (oltre lettura hash post-check).  
Destinazioni `/tmp/*_v5_1_2*` coerenti con pacchetto V5.1.2.

### Probe

Questo runner **non** esegue il probe. (Il rischio era eseguirlo *dopo* install in un secondo passo.)

---

## 6. Matrice esito controlli Founder

| # | Controllo richiesto | Esito |
|---|---------------------|-------|
| 1 | Lettura integrale senza modifica | **PASS** |
| 2 | Regolare, non symlink | **PASS** |
| 3 | SHA-256 | **PASS** `de4a68b8da9616e3a338849617d2b8c00309ea5fed79447918f23ece603dc7d1` |
| 4 | CRLF/LF senza conversione | **FAIL/ANOMALIA** — CR=47, CRLF=47 |
| 5 | `bash -n` senza esecuzione | **FAIL** (rc=2) |
| 6 | Inventario completo | **PASS** (questo report) |
| 7 | Solo artefatti V5.1.2 + dest autorizzate | **PASS con nota** (più side-effect strip su installer) |
| 8 | Report prodotto | **PASS** |

---

## 7. Conclusione / richiesta decisione Founder

**STOP.** Non eseguire `_run_install_v5_1_2.sh`.

Motivi:

1. **CRLF/CR presenti** nel runner — anomalia analoga alla famiglia di guasti shell già vista.
2. Se eseguito, lo script **convertirebbe** anche l’installer e **lancerebbe l’installazione** nello stesso flusso — proprio l’accoppiata da evitare.
3. Serve decisione Founder su:
   - se autorizzare una **conversione LF controllata** del solo runner (e/o uso diretto dell’installer Python già ispezionato);
   - poi nuova verifica hash;
   - poi **solo** installazione, separata dal probe.

Autorizzazione install+probe **rimane valida nel perimetro**, ma **non** copre il salto dei controlli né l’esecuzione di questo runner CRLF così com’è.

Attendo decisione Founder.
