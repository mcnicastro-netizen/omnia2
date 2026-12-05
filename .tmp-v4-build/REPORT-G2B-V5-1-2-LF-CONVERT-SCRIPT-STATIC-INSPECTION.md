# REPORT — Ispezione statica `_lf_convert_run_install_v5_1_2.py`

Data: 2026-12-04  
Mandato Founder: **sola ispezione statica** — **NESSUNA esecuzione** dello script Python di conversione.

---

## 1. Verdetto

### PASS STATICO — IDONEO ALL’ESECUZIONE CONTROLLATA DELLA SOLA CONVERSIONE LF

Lo script, letto integralmente e analizzato senza essere eseguito, risulta circoscritto a: preserve originale, copia LF, `bash -n` sulla copia, report.  
**Non** installa, **non** esegue runner shell, **non** esegue `_install_v5_1_2_exclusive.py`, **non** avvia probe/mongosh.

Questo ciclo **non** ha eseguito `_lf_convert_run_install_v5_1_2.py` e quindi **non** ha ancora prodotto la copia LF né dimostrato runtime `bash -n`.

---

## 2. Identità file

| Campo | Valore | Esito |
|-------|--------|-------|
| Percorso | `.tmp-v4-build/_lf_convert_run_install_v5_1_2.py` | — |
| Regolare / non symlink | `NOT_SYMLINK`, file regolare | **PASS** |
| Bytes | 13845 | — |
| SHA-256 | `5542efce09f95b8215d0a708ec25349fa3861d7d8470e13626d718cd76f0a3d3` | registrato |
| `file` | Python script, UTF-8, **with CRLF line terminators** | nota |
| Eseguito in questo ciclo | **No** | **PASS** |

Nota: la presenza di CRLF nello script Python non ne impedisce l’interpretazione da `python3` (a differenza di Bash `pipefail\\r`); resta un’anomalia di formato del file helper, non del runner shell originale.

---

## 3. Lettura integrale — ricostruzione operazioni

Sorgente letto per intero (L1–L378). Flusso `main()`:

### FASE 1 — Preservazione

| Passo | Codice | Effetto se eseguito |
|-------|--------|---------------------|
| Check EXISTS / not symlink / is file | L38–43 | STOP se fallisce |
| `ORIG.read_bytes()` + SHA-256 | L44–52 | Sola lettura; STOP se ≠ `de4a68b8…dc7d1` |
| Se `PRESERVE` manca: `os.open(..., O_EXCL\|O_NOFOLLOW)` + write | L60–70 | Crea `.ORIGINAL-CRLF-PRESERVED` |
| Se `PRESERVE` esiste: confronta hash | L55–59 | STOP se diverso |
| Rilegge ORIG | L72–75 | STOP se mutato |

### FASE 2 — Conversione in memoria + copia LF

| Passo | Codice | Effetto se eseguito |
|-------|--------|---------------------|
| `replace(\\r\\n→\\n).replace(\\r→\\n)` | L78 | Solo buffer |
| Assert no CR residui; `stripped==lf_data` | L79–96 | Prova differenza = solo rimozione CR |
| `os.open(LF_COPY, O_EXCL\|…)` + write | L104–118 | Crea `_run_install_v5_1_2.LF.sh` |
| Verifica ORIG ancora = hash atteso | L129–134 | Originale intatto |
| Legge installer, salva bytes | L136–141 | **Nessuna scrittura** installer |

### FASE 3 — Sintassi

| Passo | Codice | Effetto se eseguito |
|-------|--------|---------------------|
| `subprocess.run(["bash", "-n", str(LF_COPY)], …)` | L144 | **Solo** syntax check |
| Log rc/stdout/stderr | L145–148 | — |

### FASE 4 — Ispezione testuale + report

| Passo | Codice | Effetto se eseguito |
|-------|--------|---------------------|
| Read testo LF copy + installer | L151–157 | Read-only; STOP se installer mutato |
| Inventario stringhe | L159–193 | Nessuna scrittura |
| `os.path.lexists` su dest `/tmp` | L195–197 | Solo check |
| `REPORT.write_bytes(...)` | L367–371 | Scrive report markdown di conversione |

---

## 4. Import e chiamate indirette

| Elemento | Presente | Uso |
|----------|----------|-----|
| `hashlib` | Sì | hash |
| `os` | Sì | open/write/lexists/fsync |
| `re` | Sì | analisi testo runner |
| `subprocess` | Sì | **unico** uso: `bash -n` |
| `sys` | Sì | exit |
| `pathlib` | Sì | path |
| `socket` / `requests` / URI | **No** | — |
| `mongosh` | **No** | — |

**Nessun** `subprocess` verso `_install_v5_1_2_exclusive.py` o esecuzione di `_run_install_v5_1_2.sh` / `.LF.sh` senza `-n`.  
**Nessun** `os.system`, `Popen`, `unlink`, `remove`, `rmtree`.

---

## 5. Matrice comando / effetto / evidenza / verdetto

| Operazione | Effetto | Evidenza | Verdetto perimetro conversione |
|------------|---------|----------|--------------------------------|
| Hash ORIG vs atteso | Read / STOP | L44–52 | **PASS** |
| Write PRESERVE O_EXCL | Copia byte-identica | L60–70 | **PASS** |
| Buffer CRLF→LF + proof CR-only | Nessuna write finché LF_COPY | L78–96 | **PASS** |
| Write LF_COPY O_EXCL | Nuova copia `.LF.sh` | L104–118 | **PASS** |
| Non muta ORIG | Re-hash | L129–134 | **PASS** |
| Non muta exclusive installer | Read + compare fine | L136–141, L155–157 | **PASS** |
| `bash -n` LF_COPY | Syntax only | L144 | **PASS** |
| Write REPORT conversione | Deliverable | L367–371 | **PASS** |
| Esegue exclusive installer | — | assente | **PASS (assenza)** |
| Install in `/tmp` artefatti | — | assente | **PASS (assenza)** |
| Crea OUT_DIR | — | assente (`lexists` only) | **PASS (assenza)** |
| Probe / mongosh | — | assente | **PASS (assenza)** |

### Destinazioni di scrittura se lo script venisse eseguito

1. `.tmp-v4-build/_run_install_v5_1_2.sh.ORIGINAL-CRLF-PRESERVED`
2. `.tmp-v4-build/_run_install_v5_1_2.LF.sh`
3. `.tmp-v4-build/REPORT-G2B-V5-1-2-INSTALLER-LF-REVERIFICATION.md`

Nessuna scrittura verso `/tmp/probe_debug_v5_1_2.sh` o meta/telemetry installati.

---

## 6. Prova “solo CRLF → LF” (statica)

Il codice richiede, prima di scrivere la copia:

- `lf_data = orig.replace(\\r\\n, \\n).replace(\\r, \\n)`
- `orig.replace(\\r, b"") == lf_data` → altrimenti `DIFF_NOT_ONLY_CR_REMOVAL`
- nessun altro transform di contenuto

Quindi, **per costruzione del programma**, la copia LF non altera istruzioni/percorsi/argomenti oltre alla rimozione dei byte CR.  
La prova runtime (hash LF, conteggi) richiede l’esecuzione autorizzata successiva.

---

## 7. Stato filesystem osservato (senza eseguire lo script)

| Path | Stato al momento dell’ispezione |
|------|----------------------------------|
| `_run_install_v5_1_2.sh` (originale) | Presente; hash ispezione precedente atteso `de4a68b8…` (non ricalcolato in questo comando fallito sul python -c; confermato da ciclo ispezione runner) |
| `_run_install_v5_1_2.LF.sh` | **Non creato** da questo ciclo (script non eseguito) |
| `.ORIGINAL-CRLF-PRESERVED` | **Non creato** da questo ciclo |
| `/tmp/probe_debug_v5_1_2.sh` | Non installato (check precedente) |

---

## 8. Limitazioni di questa ispezione

- Analisi **statica**: non sostituisce l’esecuzione controllata della conversione.
- Lo script helper ha CRLF (`file`); non eseguito qui.
- Non sono stati rieseguiti in questo turno tutti gli `sha256sum` dell’originale in un unico comando riuscito al 100% (fallimento quoting `python -c`); l’hash dello **script di conversione** è stato ottenuto con `sha256sum` nativo: `5542efce09f95b8215d0a708ec25349fa3861d7d8470e13626d718cd76f0a3d3`.

---

## 9. Attività non eseguite

- nessuna esecuzione di `_lf_convert_run_install_v5_1_2.py`
- nessuna conversione LF effettuata
- nessuna installazione / OUT_DIR / probe / mongosh
- nessuna modifica agli artefatti V5.1.2 di prodotto

---

## 10. Conclusione / richiesta Founder

**Ispezione statica PASS.**  
Lo script di conversione può essere **eseguito** sotto l’autorizzazione già concessa per “conversione LF controllata + nuova verifica”, in un passo **separato** e senza accodare install/probe.

Dopo quell’esecuzione andrà prodotto/validato `REPORT-G2B-V5-1-2-INSTALLER-LF-REVERIFICATION.md` con hash LF e `bash -n` reali.

STOP — attendo decisione Founder sull’esecuzione dello script già ispezionato.
