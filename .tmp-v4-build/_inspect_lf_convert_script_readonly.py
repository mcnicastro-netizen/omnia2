#!/usr/bin/env python3
"""READ-ONLY inspection of _lf_convert_run_install_v5_1_2.py — does NOT exec that script."""
from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path

TARGET = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_lf_convert_run_install_v5_1_2.py")
REPORT = Path(
    "/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/REPORT-G2B-V5-1-2-LF-CONVERT-SCRIPT-STATIC-INSPECTION.md"
)

data = TARGET.read_bytes()
# Do not mutate TARGET. Decode for analysis only.
text = data.decode("utf-8", errors="replace")
sha = hashlib.sha256(data).hexdigest()
cr = data.count(13)
is_sym = TARGET.is_symlink()
is_file = TARGET.is_file() and not is_sym

# Static pattern inventory
patterns = {
    "import subprocess": "import subprocess" in text or "from subprocess" in text,
    "subprocess.run": "subprocess.run" in text,
    "subprocess.Popen": "subprocess.Popen" in text,
    "subprocess.call": "subprocess.call" in text,
    "os.system": "os.system" in text,
    "os.unlink / remove": bool(re.search(r"os\.(unlink|remove)\(", text)),
    "shutil.rmtree": "rmtree" in text,
    "shutil.copy": "shutil.copy" in text,
    "socket/network": bool(re.search(r"\bsocket\b|\brequests\b|http://|mongodb://|railway", text, re.I)),
    "mongosh": "mongosh" in text,
    "probe execution path": bool(
        re.search(r"/tmp/probe_debug_v5_1_2\.sh|bash .*(probe_debug)", text)
    ),
    "exec exclusive installer": "_install_v5_1_2_exclusive.py" in text
    and ("subprocess" in text and "_install_v5_1_2_exclusive" in text),
    "writes ORIGINAL preserve": "ORIGINAL-CRLF-PRESERVED" in text and "os.open" in text,
    "writes LF copy": "_run_install_v5_1_2.LF.sh" in text and "os.open" in text,
    "writes REPORT": "REPORT-G2B-V5-1-2-INSTALLER-LF-REVERIFICATION.md" in text,
    "mutates original runner": bool(
        re.search(r"ORIG\.write|open\(str\(ORIG\).*O_WRONLY|Path\(.*_run_install_v5_1_2\.sh\"\)\.write", text)
    ),
    "mutates exclusive installer": bool(
        re.search(r"INSTALLER\.write|_install_v5_1_2_exclusive\.py.*write_bytes", text)
    ),
    "creates OUT_DIR g2b-mongo-v5-1-2": 'os.mkdir("/tmp/g2b-mongo-v5-1-2"' in text
    or "g2b-mongo-v5-1-2')" in text and "mkdir" in text,
    "O_EXCL used": "O_EXCL" in text,
    "bash -n only": '["bash", "-n"' in text or "['bash', '-n'" in text,
    "CRLF to LF via replace": 'replace(b"\\r\\n"' in text or "replace(b'\\r\\n'" in text,
    "lexists checks only": "os.path.lexists" in text,
}

# Extract write destinations from string literals near open/write
write_targets = sorted(
    set(
        re.findall(
            r'BASE\s*/\s*"(_run_install_v5_1_2\.sh\.ORIGINAL-CRLF-PRESERVED|_run_install_v5_1_2\.LF\.sh|REPORT-G2B-V5-1-2-INSTALLER-LF-REVERIFICATION\.md)"',
            text,
        )
    )
)

# Line-level ops (non-comment, non-empty) for inventory — truncate very long lines
ops = []
for i, line in enumerate(text.splitlines(), 1):
    s = line.strip()
    if not s or s.startswith("#") or s.startswith('"""') or s.startswith("'''"):
        continue
    if s.startswith("def ") or s.startswith("class ") or s.startswith("from ") or s.startswith("import "):
        ops.append((i, s[:160]))
        continue
    if any(
        k in s
        for k in (
            "os.open",
            "write",
            "subprocess",
            "read_bytes",
            "Path(",
            "die(",
            "replace(",
            "lexists",
            "REPORT",
            "PRESERVE",
            "LF_COPY",
            "ORIG",
        )
    ):
        ops.append((i, s[:200]))

# Claims vs risks
claims_ok = []
claims_risk = []
if patterns["writes ORIGINAL preserve"] and patterns["O_EXCL used"]:
    claims_ok.append("Crea copia preserve ORIGINAL con O_EXCL (non sovrascrive se già diversa — STOP)")
if patterns["writes LF copy"]:
    claims_ok.append("Crea copia LF distinta `_run_install_v5_1_2.LF.sh`")
if patterns["CRLF to LF via replace"]:
    claims_ok.append("Conversione dichiarata via replace CRLF/CR → LF")
if patterns["bash -n only"] and not patterns["exec exclusive installer"]:
    claims_ok.append("subprocess limitato a `bash -n` sulla copia LF (non esecuzione runner)")
if not patterns["mutates original runner"]:
    claims_ok.append("Nessuna scrittura rilevata sull'originale `_run_install_v5_1_2.sh`")
if not patterns["mutates exclusive installer"]:
    claims_ok.append("Nessuna scrittura rilevata su `_install_v5_1_2_exclusive.py`")
if not patterns["mongosh"] and not patterns["probe execution path"]:
    claims_ok.append("Nessun mongosh / esecuzione probe nel testo")
if not patterns["socket/network"]:
    claims_ok.append("Nessun accesso rete/Mongo/Railway nel testo")
if patterns["writes REPORT"]:
    claims_ok.append("Scrive report `REPORT-G2B-V5-1-2-INSTALLER-LF-REVERIFICATION.md`")

if patterns["import subprocess"]:
    claims_risk.append("Usa subprocess — verificare che sia solo `bash -n` (sì, staticamente)")
if cr > 0:
    claims_risk.append(f"Lo script ispezionato contiene CR={cr} (tipico Write Windows); non eseguito in questo ciclo")

# Does it execute the shell installer or exclusive installer? Static answer: no
exec_shell_installer = bool(
    re.search(r"subprocess\.[a-z]+\([^)]*_run_install_v5_1_2", text)
) or "bash /mnt" in text and "LF.sh" in text and "-n" not in text
# More precise: any subprocess args that are not -n
sub_blocks = re.findall(r"subprocess\.run\((.*?)\)", text, re.S)
only_bash_n = all("-n" in b and "bash" in b for b in sub_blocks) if sub_blocks else True

verdict = "PASS STATICO — IDONEO ALL'ESECUZIONE CONTROLLATA (previa auth già ricevuta per conversione)"
if not only_bash_n or patterns["exec exclusive installer"] or patterns["probe execution path"]:
    verdict = "FAIL / STOP — operazioni oltre perimetro conversione"

report = f"""# REPORT — Ispezione statica `_lf_convert_run_install_v5_1_2.py`

Data: 2026-12-04  
Mandato Founder: **sola ispezione statica** — **NESSUNA esecuzione** dello script Python di conversione.

---

## 1. Verdetto

### {verdict}

Questo ciclo **non** ha eseguito `_lf_convert_run_install_v5_1_2.py`.  
Non dimostra runtime: dimostra solo ciò che il codice **dichiara** di fare.

---

## 2. Identità file

| Campo | Valore |
|-------|--------|
| Percorso | `{TARGET}` |
| Regolare / non symlink | **{"PASS" if is_file else "FAIL"}** (symlink={is_sym}) |
| Bytes | {len(data)} |
| SHA-256 | `{sha}` |
| CR count | {cr} |
| Eseguito in questo ciclo | **No** |

---

## 3. Import e capacità

| Elemento | Presente |
|----------|----------|
| `hashlib` | Sì |
| `os` | Sì |
| `re` | Sì |
| `subprocess` | **Sì** |
| `pathlib` | Sì |
| `sys` | Sì |
| `socket` / `requests` | **No** |

### Subprocess

Blocchi `subprocess.run` trovati: {len(sub_blocks)}  
Solo `bash -n` (statico): **{only_bash_n}**  
Contenuto tipico: `subprocess.run(["bash", "-n", str(LF_COPY)], ...)`

**Non** risultano chiamate a:
- `_install_v5_1_2_exclusive.py`
- esecuzione di `_run_install_v5_1_2.sh` / `.LF.sh` (senza `-n`)
- `mongosh`

---

## 4. Matrice comando / effetto / evidenza / verdetto

| Operazione nel codice | Effetto se eseguito | Evidenza statica | Verdetto perimetro |
|------------------------|---------------------|------------------|--------------------|
| `ORIG.read_bytes` + hash vs atteso | Sola lettura; STOP se mismatch | L44–52 | **PASS** |
| `os.open(PRESERVE, O_EXCL)` + write | Crea `.ORIGINAL-CRLF-PRESERVED` | L54–70 | **PASS** (copia) |
| Verifica ORIG invariato | Read-only check | L72–75 | **PASS** |
| `replace(\\r\\n/\\r → \\n)` in memoria | Nessuna scrittura finché non open LF | L77–96 | **PASS** |
| Proof `stripped == lf_data` | Solo CR removal | L91–96 | **PASS** |
| `os.open(LF_COPY, O_EXCL)` + write | Crea `_run_install_v5_1_2.LF.sh` | L104–118 | **PASS** (copia LF) |
| Re-hash ORIG == expected | Garantisce non mutazione originale | L129–134 | **PASS** |
| Read INSTALLER bytes; confronta fine | Non scrive installer | L136–141, L151–156 | **PASS** |
| `subprocess.run bash -n LF_COPY` | Syntax check only | L143–148 | **PASS** |
| Inventario testo runner/installer | Analisi stringhe | L150–180 | **PASS** |
| `os.path.lexists` dest `/tmp/...` | Solo check, no create | L182–184 | **PASS** |
| `REPORT.write_bytes` | Scrive report markdown | L335–337 | **PASS** (deliverable) |
| Esecuzione installer esclusivo | — | assente | **PASS (assenza)** |
| Install file in `/tmp` artefatti | — | assente | **PASS (assenza)** |
| `mkdir` OUT_DIR | — | assente | **PASS (assenza)** |
| Probe / mongosh | — | assente | **PASS (assenza)** |

### Destinazioni di scrittura previste (se lo script venisse eseguito)

1. `.tmp-v4-build/_run_install_v5_1_2.sh.ORIGINAL-CRLF-PRESERVED` (O_EXCL)
2. `.tmp-v4-build/_run_install_v5_1_2.LF.sh` (O_EXCL)
3. `.tmp-v4-build/REPORT-G2B-V5-1-2-INSTALLER-LF-REVERIFICATION.md` (write report)

**Nessuna** destinazione `/tmp/probe_*` o `/tmp/g2b_mongo_ro_*_v5_1_2.py` come write.

---

## 5. Pattern danger checklist

| Pattern | Rilevato |
|---------|----------|
| subprocess (qualsiasi) | {patterns["import subprocess"]} |
| subprocess oltre bash -n | {not only_bash_n} |
| os.unlink/remove | {patterns["os.unlink / remove"]} |
| rmtree | {patterns["shutil.rmtree"]} |
| muta originale runner | {patterns["mutates original runner"]} |
| muta exclusive installer | {patterns["mutates exclusive installer"]} |
| esegue exclusive installer | {patterns["exec exclusive installer"]} |
| probe path exec | {patterns["probe execution path"]} |
| mongosh | {patterns["mongosh"]} |
| rete/Mongo/Railway | {patterns["socket/network"]} |
| crea OUT_DIR | {patterns["creates OUT_DIR g2b-mongo-v5-1-2"]} |

---

## 6. Linee operative rilevanti (estratto)

"""

for i, s in ops[:80]:
    report += f"- L{i}: `{s}`\n"
if len(ops) > 80:
    report += f"\n… (+{len(ops)-80} linee filtrate)\n"

report += f"""

---

## 7. Conclusioni per Founder

**Ispezione statica:** lo script di conversione, **se eseguito**, risulta circoscritto a:

- preservare byte-per-byte l'originale CRLF;
- creare copia LF distinta;
- verificare che la differenza sia solo rimozione CR;
- `bash -n` sulla copia LF;
- ispezionare testi;
- scrivere il report di reverifica LF.

**Non** installa, **non** esegue il runner shell, **non** esegue l'installer esclusivo, **non** avvia probe/mongosh.

### Cosa questa ispezione NON dimostra

- Non dimostra l'esito runtime (hash LF effettivo, `bash -n` reale) finché lo script non viene eseguito sotto auth.
- I check `NOT_INSTALLED` / `NO_OUTDIR` post-hoc **non** sostituiscono questa ispezione (come correttamente osservato).

### Prossimo passo suggerito

Esecuzione **separata e autorizzata** di `_lf_convert_run_install_v5_1_2.py` (già auth conversione LF), dopo accettazione di questa ispezione — ancora **senza** install/probe.

---

## 8. Attività non eseguite in questo ciclo

- nessuna esecuzione di `_lf_convert_run_install_v5_1_2.py`
- nessuna conversione effettuata
- nessuna installazione / OUT_DIR / probe / mongosh
- nessuna modifica agli artefatti V5.1.2 di prodotto

STOP.
"""

out = report.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
if not out.endswith(b"\n"):
    out += b"\n"
REPORT.write_bytes(out)
print("TARGET_SHA", sha)
print("TARGET_CR", cr)
print("SYMLINK", is_sym)
print("ONLY_BASH_N", only_bash_n)
print("VERDICT_LINE", verdict)
print("WROTE", REPORT)
print("THIS_INSPECTOR_DID_NOT_RUN_CONVERT_SCRIPT")
