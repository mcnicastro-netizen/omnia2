# REPORT — V5.1.2 Installer LF Conversion + Reverification

Data: 2026-12-04  
Autorizzazione: **conversione LF controllata + nuova verifica** — **NESSUNA installazione, NESSUN probe**

---

## 1. Verdetto complessivo

### PASS

| Voce | Esito |
|------|-------|
| Originale preservato / hash match | **PASS** |
| Copia LF distinta creata | **PASS** |
| Differenza solo CR/CRLF rimossi | **PASS** |
| Originale invariato post-conversione | **PASS** |
| Installer Python non modificato | **PASS** |
| `bash -n` copia LF | **PASS** (exit 0) |
| Installazione eseguita | **No** |
| Probe eseguito | **No** |
| Idoneo a sottoporre a verifica per installazione | **SÌ, con limitazioni documentate** (runner non eseguito; side-effect strip se eseguito) |

---

## 2. Hash e conteggi

| Oggetto | SHA-256 | Note |
|---------|---------|------|
| Originale `_run_install_v5_1_2.sh` (prima) | `de4a68b8da9616e3a338849617d2b8c00309ea5fed79447918f23ece603dc7d1` | match atteso `de4a68b8da9616e3a338849617d2b8c00309ea5fed79447918f23ece603dc7d1` |
| Originale (dopo) | `de4a68b8da9616e3a338849617d2b8c00309ea5fed79447918f23ece603dc7d1` | invariato |
| Copia preservata `.ORIGINAL-CRLF-PRESERVED` | `de4a68b8da9616e3a338849617d2b8c00309ea5fed79447918f23ece603dc7d1` | byte-identica all'originale |
| Copia LF `_run_install_v5_1_2.LF.sh` | `f0bf5616ffb0b0817bdf7b0b57ccbe5f0318c52bdb38ee0213a0538811bd174f` | nuova |
| `_install_v5_1_2_exclusive.py` | `40e19b171b353b1050665f6e6de01b69e80013b443fc9308ed0157403a27e6e7` | non modificato |

| Metrica | Originale | Copia LF |
|---------|-----------|----------|
| Bytes | 1484 | 1437 |
| CR (0x0d) | 47 | 0 |
| CRLF sequenze | 47 | 0 |
| LF (0x0a) | 47 | 47 |

Prova differenza esclusiva: `originale_senza_byte_CR == copia_LF` → **True** (`DIFF_ONLY_CR_REMOVAL`).

---

## 3. `bash -n` (solo copia LF)

```text
comando: bash -n /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_run_install_v5_1_2.LF.sh
exit code: 0
stdout: ''
stderr: ''
esito: PASS
```

Lo script **non** è stato eseguito.

---

## 4. Ispezione copia LF (`_run_install_v5_1_2.LF.sh`)

### Comandi non-commento

- `L2: set -Eeuo pipefail`
- `L3: BASE=/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build`
- `L4: cd "$BASE"`
- `L6: python3 - <<'PY'`
- `L7: from pathlib import Path`
- `L8: import hashlib`
- `L9: p = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_install_v5_1_2_exclusive.py")`
- `L10: d = p.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")`
- `L11: p.write_bytes(d)`
- `L12: print("installer_cr", d.count(13), "sha", hashlib.sha256(d).hexdigest())`
- `L13: PY`
- `L15: echo "=== PRE-INSTALL HASH RECHECK ==="`
- `L16: python3 _precheck_v5_1_2_ops.py`
- `L18: echo "=== INSTALL INVENTORY ==="`
- `L19: echo "WRITE /tmp/g2b_mongo_ro_meta_io_v5_1_2.py mode 0600 O_EXCL"`
- `L20: echo "WRITE /tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py mode 0600 O_EXCL"`
- `L21: echo "WRITE /tmp/probe_debug_v5_1_2.sh mode 0700 O_EXCL"`
- `L22: echo "NO OUT_DIR create; NO overwrite; NO path rewrite"`
- `L24: echo "=== INSTALL ONCE ==="`
- `L25: python3 _install_v5_1_2_exclusive.py`
- `L27: echo "=== POST-INSTALL ==="`
- `L28: for f in /tmp/g2b_mongo_ro_meta_io_v5_1_2.py /tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py /tmp/probe_debug_v5_1_2.sh; do`
- `L29: ls -la "$f"`
- `L30: file "$f"`
- `L31: if [ -L "$f" ]; then echo SYMLINK_FAIL; exit 1; fi`
- `L32: echo NOT_SYMLINK`
- `L33: sha256sum "$f"`
- `L34: done`
- `L35: bash -n /tmp/probe_debug_v5_1_2.sh`
- `L36: echo INSTALLED_BASH_N_OK`
- `L37: if [ -e /tmp/g2b-mongo-v5-1-2 ] || [ -L /tmp/g2b-mongo-v5-1-2 ]; then`
- `L38: echo OUT_DIR_UNEXPECTED; exit 1`
- `L39: fi`
- `L40: echo OUT_DIR_STILL_ABSENT`
- `L42: echo "=== PREV IMMUTABLE ==="`
- `L43: sha256sum \`
- `L44: g2b_mongo_ro_meta_io_v5_1_1.py \`
- `L45: probe_debug_v5_1_1.sh \`
- `L46: probe_debug_v5_1.sh \`
- `L47: g2b_mongo_ro_meta_io_v5_1.py`

### Effetti se venisse eseguito (NON eseguito)

1. Riscriverebbe `_install_v5_1_2_exclusive.py` (strip CR) — **side-effect staging**.
2. Precheck hash/deps (`_precheck_v5_1_2_ops.py`).
3. Eseguirebbe `python3 _install_v5_1_2_exclusive.py` → 3 create O_EXCL in `/tmp`.
4. Verifiche post-install + immutabilità precedenti (read-only).

| Controllo | Esito |
|-----------|-------|
| `sed -i` | False |
| Esegue probe | True |
| Invoca mongosh | False |
| Chiama installer esclusivo | True |
| Solo artefatti V5.1.2 come dest install | Sì (via installer) |

---

## 5. Ispezione `_install_v5_1_2_exclusive.py` (immutato)

| Controllo | Esito |
|-----------|-------|
| Destinazioni esatte V5.1.2 (3 file) | **PASS** |
| `O_EXCL` / no overwrite | **PASS** |
| `O_NOFOLLOW` | **PASS** |
| Hash pre (src) e post (dst) | **PASS** |
| Nessun unlink/remove/rmtree | **PASS** |
| Forbidden prior gens | **PASS** |
| No rete/Mongo/Railway/mongosh | **PASS** |
| Non crea OUT_DIR (anzi STOP se esiste) | **PASS** (codice `OUT_DIR_EXISTS`) |
| No path rewrite probe | **PASS** (documentato) |

Destinazioni:

- `/tmp/g2b_mongo_ro_meta_io_v5_1_2.py` (0600)
- `/tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py` (0600)
- `/tmp/probe_debug_v5_1_2.sh` (0700)

---

## 6. Matrice requisito / evidenza / verdetto

| Requisito | Evidenza | Verdetto |
|-----------|----------|----------|
| Originale hash atteso | match `de4a68b8da9616e3a338849617d2b8c00309ea5fed79447918f23ece603dc7d1` | **PASS** |
| Copia preservata byte-identica | sha preserve = orig | **PASS** |
| Solo CRLF→LF | CR removal identity | **PASS** |
| Originale non modificato | sha post = atteso | **PASS** |
| Installer non modificato | bytes identity | **PASS** |
| Copia senza CR | CR=0 | **PASS** |
| `bash -n` LF | exit 0 | **PASS** |
| Inventario operazioni | sezioni 4–5 | **PASS** |
| Nessuna install / probe | lexists dest False | **PASS** |

---

## 7. Limitazioni

- Se eseguito, il runner LF riscriverebbe ancora `_install_v5_1_2_exclusive.py` (strip CR) prima dell'install — side-effect staging; non eseguito in questo ciclo.
- Il runner, se eseguito, lancerebbe l'installazione; questa auth non autorizza quell'esecuzione.

---

## 8. Attività non eseguite

- nessuna esecuzione del runner (né CRLF né LF)
- nessuna esecuzione di `_install_v5_1_2_exclusive.py`
- nessuna installazione in `/tmp`
- nessuna creazione OUT_DIR
- nessun probe / mongosh / runner G2-B
- nessun accesso remoto / credenziali
- nessun commit/push
- artefatti V5.1.2 di prodotto **non** modificati (solo nuova copia `.LF.sh` + preserve)

---

## 9. Conclusione per Founder

Conversione LF **riuscita** su copia distinta; originale e preserve intatti; `bash -n` sulla copia LF: **PASS**.

La procedura **può essere sottoposta** a nuova decisione Founder per l'installazione, preferibilmente:

- eseguire **direttamente** `_install_v5_1_2_exclusive.py` (già ispezionato), **oppure**
- autorizzare esplicitamente l'uso di `_run_install_v5_1_2.LF.sh` accettando il side-effect di strip sull'installer, **oppure**
- richiedere un runner LF senza riscrittura dell'installer.

**Questa auth non autorizza installazione né probe.**

STOP.
