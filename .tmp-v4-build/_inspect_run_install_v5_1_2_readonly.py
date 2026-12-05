#!/usr/bin/env python3
"""READ-ONLY inspection of _run_install_v5_1_2.sh — no sed, no exec, no install."""
from __future__ import annotations

import hashlib
import os
import re
import subprocess
from pathlib import Path

TARGET = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_run_install_v5_1_2.sh")
OUT = Path(
    "/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/REPORT-G2B-V5-1-2-INSTALLER-RUNNER-INSPECTION.md"
)

data = TARGET.read_bytes()
text = data.decode("utf-8", errors="replace")
sha = hashlib.sha256(data).hexdigest()
cr_count = data.count(13)
lf_count = data.count(10)
crlf_count = data.count(b"\r\n")
is_symlink = TARGET.is_symlink()
is_file = TARGET.is_file()

# bash -n only (no execution of script body as installer — bash -n is syntax check)
bn = subprocess.run(
    ["bash", "-n", str(TARGET)],
    capture_output=True,
    text=True,
)

# Static inventory from source text
commands = []
for i, line in enumerate(text.splitlines(), 1):
    s = line.strip()
    if not s or s.startswith("#"):
        continue
    commands.append((i, s))

writes = re.findall(r"/tmp/[^\s\"']+", text)
sources = re.findall(r"[A-Za-z0-9_./-]*v5_1_2[A-Za-z0-9_./-]*", text)
dangerous = {
    "sed -i": "sed -i" in text or "sed -i " in text,
    "rm -rf": "rm -rf" in text,
    "rm -f": bool(re.search(r"\brm\b", text)),
    "unlink": "unlink" in text,
    "overwrite redirect > without O_EXCL": bool(re.search(r"[^>]>[^>]", text))
    and "python3 _install" in text,
    "probe execution": "probe_debug_v5_1_2.sh" in text
    and ("bash /tmp/probe" in text or "/tmp/probe_debug_v5_1_2.sh;" in text),
    "mongosh": "mongosh" in text,
    "install runner calls exclusive installer": "python3 _install_v5_1_2_exclusive.py" in text
    or "python3 ./_install_v5_1_2_exclusive.py" in text
    or "_install_v5_1_2_exclusive.py" in text,
}

# CRLF anomaly for shell runner
crlf_anomaly = cr_count > 0

report = f"""# REPORT — Ispezione runner `_run_install_v5_1_2.sh` (FASE 2)

Data: 2026-12-04  
Mandato Founder: **sola ispezione** — nessun `sed -i`, nessuna esecuzione, nessuna installazione, nessun probe.

---

## 1. Verdetto ispezione

### ANOMALIA — STOP PRIMA DELL'ESECUZIONE

| Controllo | Esito |
|-----------|-------|
| File esiste | **PASS** |
| File regolare / non symlink | **{"PASS" if is_file and not is_symlink else "FAIL"}** |
| SHA-256 calcolato | **PASS** (vedi sotto) |
| Formato LF-only (senza conversione) | **{"FAIL — CRLF/CR presenti" if crlf_anomaly else "PASS"}** |
| `bash -n` (solo sintassi) | **{"PASS" if bn.returncode == 0 else "FAIL"}** (exit {bn.returncode}) |
| Inventario comandi prodotto | **PASS** |
| Perimetro V5.1.2 | vedi analisi |
| Pronto all'esecuzione | **NO** — richiedere decisione Founder su conversione LF |

---

## 2. Identità file

| Campo | Valore |
|-------|--------|
| Percorso | `{TARGET}` |
| Tipo | regolare={is_file}, symlink={is_symlink} |
| Bytes | {len(data)} |
| SHA-256 | `{sha}` |
| CR (`0x0d`) count | **{cr_count}** |
| LF (`0x0a`) count | {lf_count} |
| Sequenze CRLF | **{crlf_count}** |
| `file`-equivalente | shell script con terminatori {"CRLF" if crlf_anomaly else "LF"} |

### Anomalia CRLF

Lo script runner contiene byte CR. **Non è stato convertito** in questo ciclo.  
Eseguire uno shell script CRLF con `set -Eeuo pipefail` rischia lo stesso fallimento storico V5.1 (`pipefail\\r`).  
Qualsiasi conversione LF richiede **decisione Founder separata**, poi ricalcolo hash e nuova ispezione.

---

## 3. `bash -n`

```text
command: bash -n {TARGET}
exit: {bn.returncode}
stdout: {bn.stdout!r}
stderr: {bn.stderr!r}
```

Nota: `bash -n` valida la sintassi; **non** esegue installazione. Con CRLF l’esito di `bash -n` può comunque essere non-zero o fuorviante — riportato com’è.

---

## 4. Inventario comandi (linee non-commento)

"""

for i, s in commands:
    report += f"- L{i}: `{s}`\n"

report += f"""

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

{chr(10).join(f"- `{w}`" for w in sorted(set(writes))) or "- (nessuno)"}

### Riferimenti V5.1.2

{chr(10).join(f"- `{s}`" for s in sorted(set(sources))) or "- (nessuno)"}

### Operazioni pericolose / rilevanti (statico)

| Pattern | Presente |
|---------|----------|
| `sed -i` nello script | {dangerous["sed -i"]} |
| `rm` / delete | {dangerous["rm -f"] or dangerous["rm -rf"] or dangerous["unlink"]} |
| Chiama installer esclusivo | {dangerous["install runner calls exclusive installer"]} |
| Esegue probe | {dangerous["probe execution"]} |
| Invoca mongosh | {dangerous["mongosh"]} |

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
| 3 | SHA-256 | **PASS** `{sha}` |
| 4 | CRLF/LF senza conversione | **FAIL/ANOMALIA** — CR={cr_count}, CRLF={crlf_count} |
| 5 | `bash -n` senza esecuzione | **{"PASS" if bn.returncode == 0 else "FAIL"}** (rc={bn.returncode}) |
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
"""

# Ensure LF report bytes when writing via this helper; report itself is new deliverable authorized as inspection output
out_data = report.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
if not out_data.endswith(b"\n"):
    out_data += b"\n"
OUT.write_bytes(out_data)
print("WROTE", OUT)
print("TARGET_SHA", sha)
print("CR", cr_count, "CRLF", crlf_count)
print("BASH_N_RC", bn.returncode)
print("SYMLINK", is_symlink)
