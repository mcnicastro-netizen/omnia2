# REPORT — V5.1.2 Pre-Install Static Conclusion

Data: 2026-12-04  
Mandato Founder: verifica statica conclusiva pre-install — **nessun runner, nessuna installazione, nessun probe**

---

## 1. Verdetto complessivo

### STOP SUL RUNNER LF — INSTALLAZIONE DIRETTA DELL’EXCLUSIVE INSTALLER VALUTABILE COME SICURA

| Domanda | Risposta |
|---------|----------|
| L’installazione tramite `_run_install_v5_1_2.LF.sh` è eseguibile in sicurezza? | **NO** — richiede correzione (rimozione del rewrite dell’installer) |
| L’installazione tramite sola esecuzione di `_install_v5_1_2_exclusive.py` è staticamente sicura? | **SÌ** — create-only O_EXCL, hash fissi, perimetro V5.1.2, già LF |
| Serve correzione ulteriore prima di *qualsiasi* install? | **Sì se si insiste sul runner**; **No se si autorizza solo l’exclusive Python** |

Questo ciclo **non** ha eseguito runner, install o probe.

---

## 2. Hash e integrità

### Quattro artefatti V5.1.2 (staging)

| Artefatto | Atteso | Riscontrato | CR | Symlink | Match |
|-----------|--------|-------------|----|---------|-------|
| `g2b_mongo_ro_meta_io_v5_1_2.py` | `a3553aa5…49c049` | idem | 0 | no | **YES** |
| `g2b_mongo_ro_load_telemetry_v5_1_2.py` | `6f652c92…17fdad` | idem | 0 | no | **YES** |
| `probe_debug_v5_1_2.sh` | `8eeaf556…4d504e` | idem | 0 | no | **YES** |
| `test_probe_load_telemetry_v5_1_2.py` | `8f953392…eb35206` | idem | 0 | no | **YES** |

### Helper install

| File | SHA-256 | CR | Note |
|------|---------|----|------|
| `_run_install_v5_1_2.LF.sh` | `f0bf5616ffb0b0817bdf7b0b57ccbe5f0318c52bdb38ee0213a0538811bd174f` | 0 | `bash -n` exit **0** |
| `_run_install_v5_1_2.sh` (orig) | `de4a68b8…dc7d1` | 47 | invariato |
| `.ORIGINAL-CRLF-PRESERVED` | `de4a68b8…dc7d1` | 47 | byte-identico |
| `_install_v5_1_2_exclusive.py` | `40e19b171b353b1050665f6e6de01b69e80013b443fc9308ed0157403a27e6e7` | **0** | già LF |

`/tmp` destinazioni e OUT_DIR: **tutte assenti**.

---

## 3. Ispezione integrale `_run_install_v5_1_2.LF.sh`

Lettura completa (47 righe). Sequenza se eseguito:

1. **L6–L13 — ANOMALIA / SIDE-EFFECT**  
   ```python
   p = Path(".../_install_v5_1_2_exclusive.py")
   d = p.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
   p.write_bytes(d)   # RISCRITTURA INCONDIZIONATA
   ```
   - Non è un no-op procedurale: **scrive sempre** il file installer.
   - Oggi `INSTALLER_CR=0` e `INSTALLER_AFTER_STRIP_SAME=True` → i **byte** resterebbero identici (`sha` invariato `40e19b17…`).
   - Restano effetti collaterali: mtime/metadati, e violazione del principio “non modificare l’artefatto approvato prima dell’esecuzione”.
   - Se in futuro l’installer riacquisisse CR, la rewrite **cambierebbe** l’hash rispetto a una baseline firmata senza nuovo gate.

2. L16 — `python3 _precheck_v5_1_2_ops.py` (read-oriented).

3. L25 — `python3 _install_v5_1_2_exclusive.py` → installazione effettiva.

4. L28–47 — verifiche post + hash read-only su precedenti.

**Nessun** probe, **nessun** mongosh, **nessuna** cancellazione, **nessuna** creazione OUT_DIR nel runner.

`bash -n` copia LF: **PASS** (exit 0), riconfermato in questo ciclo.

---

## 4. Modifiche previste all’installer Python (punto Founder)

| Aspetto | Evidenza |
|---------|----------|
| Operazione | `write_bytes` dopo strip CR su `_install_v5_1_2_exclusive.py` |
| Condizionale? | **No** — sempre |
| CR presenti oggi? | **No** (`INSTALLER_CR=0`) |
| Hash dopo strip teorico | **identico** `40e19b17…e6e7` |
| Accettabile come “innocuo”? | **No** — modifica file approvato / side-effect non necessario |
| Correzione richiesta | Rimuovere il blocco L6–L13 dal runner, **oppure** non usare il runner |

---

## 5. Ispezione integrale `_install_v5_1_2_exclusive.py`

Lettura completa (113 righe). Comportamento:

| Controllo | Esito |
|-----------|-------|
| Solo 3 dest `/tmp/*_v5_1_2*` | **PASS** |
| `O_EXCL` + `DEST_EXISTS` → STOP | **PASS** |
| `O_NOFOLLOW`, no symlink dst | **PASS** |
| Hash src pre + hash dst post | **PASS** |
| Rifiuto CRLF su `.sh` sorgente | **PASS** |
| Forbidden V4/V5/V5.1/V5.1.1 paths | **PASS** |
| STOP se OUT_DIR esiste | **PASS** (non la crea) |
| No unlink/remove/rmtree | **PASS** |
| No rete/Mongo/mongosh/path rewrite | **PASS** |
| Non modifica staging sources | **PASS** (solo legge) |

### File effettivamente scritti in `/tmp` (se eseguito l’exclusive)

1. `/tmp/g2b_mongo_ro_meta_io_v5_1_2.py` mode `0600`  
2. `/tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py` mode `0600`  
3. `/tmp/probe_debug_v5_1_2.sh` mode `0700`  

Nient’altro. Probe staging-bound resta sui path `.tmp-v4-build` interni allo script probe.

---

## 6. Matrice requisito / evidenza / verdetto

| Requisito | Evidenza | Verdetto |
|-----------|----------|----------|
| Artefatti V5.1.2 hash match | 4/4 | **PASS** |
| Runner LF integro / `bash -n` | sha + rc0 | **PASS** |
| Exclusive installer integro / LF | sha + CR=0 | **PASS** |
| Inventario `/tmp` writes | 3 path O_EXCL | **PASS** |
| Anti-overwrite / anti-symlink | codice | **PASS** |
| Runner non riscrive installer | L6–13 `write_bytes` | **FAIL** (blocker runner) |
| Nessun effetto collaterale runner | rewrite installer | **FAIL** per uso runner |
| Exclusive senza side-effect staging | non scrive staging | **PASS** |
| Nessuna install/probe in questo ciclo | tmp assente | **PASS** |

---

## 7. Conclusione operativa per Founder

1. **Non autorizzare** l’esecuzione di `_run_install_v5_1_2.LF.sh` così com’è.  
2. **Opzione A (consigliata):** nuova auth a eseguire **solo**  
   `python3 .tmp-v4-build/_install_v5_1_2_exclusive.py`  
   (già ispezionato, già LF, senza rewrite).  
3. **Opzione B:** micro-correzione del runner (eliminare L6–L13), nuova verifica hash runner, poi eventuale uso del runner.  
4. Probe e install restano **non eseguiti** finché non arriva auth esplicita sul percorso scelto.

---

## 8. Attività non eseguite

- nessun runner
- nessuna installazione
- nessun probe / mongosh
- nessuna modifica agli artefatti
- suite 29/29 non ripetuta

STOP.
