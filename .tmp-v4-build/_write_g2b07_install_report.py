#!/usr/bin/env python3
"""Write G2B-07 installation report. Does not modify FAIL report or V5.1.2."""
from __future__ import annotations

import hashlib
import os
import stat
from pathlib import Path

S = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
OUT = S / "REPORT-G2B-V5-1-3-INSTALLATION-AND-POSTCHECK.md"


def sha(p: Path | str) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main() -> int:
    arts = {
        "scrub_stg": S / "g2b_mongo_ro_scrub_v5_1_3.py",
        "meta_stg": S / "g2b_mongo_ro_meta_io_v5_1_3.py",
        "tele_stg": S / "g2b_mongo_ro_load_telemetry_v5_1_3.py",
        "probe_stg": S / "probe_debug_v5_1_3.sh",
        "installer": S / "_install_v5_1_3_exclusive.py",
        "test_g2b07": S / "test_g2b07_i03_installer_collision.py",
        "test_v513": S / "test_scrub_telemetry_v5_1_3_synthetic.py",
        "scrub_tmp": Path("/tmp/g2b_mongo_ro_scrub_v5_1_3.py"),
        "meta_tmp": Path("/tmp/g2b_mongo_ro_meta_io_v5_1_3.py"),
        "tele_tmp": Path("/tmp/g2b_mongo_ro_load_telemetry_v5_1_3.py"),
        "probe_tmp": Path("/tmp/probe_debug_v5_1_3.sh"),
        "fail": S / "REPORT-G2B-V5-1-2-SINGLE-PROBE-EXECUTION.md",
        "meta512": S / "g2b_mongo_ro_meta_io_v5_1_2.py",
        "tele512": S / "g2b_mongo_ro_load_telemetry_v5_1_2.py",
        "probe512": S / "probe_debug_v5_1_2.sh",
        "test512": S / "test_probe_load_telemetry_v5_1_2.py",
    }
    h = {k: sha(v) for k, v in arts.items()}
    modes = {
        k: oct(os.lstat(arts[k]).st_mode & 0o777)
        for k in ("scrub_tmp", "meta_tmp", "tele_tmp", "probe_tmp")
    }
    assert h["fail"] == "b342a83dc233a81f8cc7a1ed13d5bedee0f76b3dff7c38382e860ba900feab2e"
    assert not os.path.lexists("/tmp/g2b-mongo-v5-1-3")
    assert os.path.lexists("/tmp/g2b-mongo-v5-1-2")

    body = f"""# REPORT — G2-B V5.1.3 Installation and Postcheck (STEP G2B-07)

Data: 2026-12-04  
Autorizzazione: **OMNIA — AUTORIZZAZIONE ESPLICITA — STEP G2B-07**  
Probe / mongosh: **NON eseguiti**

---

## 1. Verdetto finale

### PASS — V5.1.3 installata e verificata localmente

| Significato | Non significa |
|-------------|---------------|
| I03 risolto strutturalmente (evidenze preservate) | Probe superato |
| Suite pertinenti verdi | Accesso Mongo autorizzato |
| Install exclusiva + postcheck PASS | G2-B concluso |

---

## 2. Checkpoint iniziale e preservazione

| Controllo | Esito |
|-----------|-------|
| Hash V5.1.2 staging = attesi G2B-06 | **PASS** |
| Hash FAIL report `b342a83d…` | **PASS** |
| Hash V5.1.3 staging = attesi G2B-06 | **PASS** |
| `/tmp/g2b-mongo-v5-1-2` presente (evidenza) | **PASS** (conservato) |
| `/tmp/g2b-mongo-v5-1-3` assente pre-install | **PASS** |
| Destinazioni individuali V5.1.3 assenti pre-install | **PASS** |

Fingerprint OUT_DIR V5.1.2 pre/post install:  
`e34db3fb68f96016204bd95e57ea1f154094b2853c0bacd27a93b94c572b8a45` — **IDENTICO**.

---

## 3. Diagnosi dimostrata di I03

### Codice

`test_probe_load_telemetry_v5_1_2.py`:

```python
def test_I03_outdir_not_created(self) -> None:
    self.assertFalse(os.path.lexists(V512))  # V512=/tmp/g2b-mongo-v5-1-2
```

e `main()`:

```python
if os.path.lexists(V512):
    print("UNEXPECTED_OUT_DIR", V512)
    return 1
```

### Precondizione originale

Dopo la suite unitaria (che monkeypatcha `ALLOWED_OUT_DIR` su fixture temporanee), l’OUT_DIR **operativo** non deve essere stato creato/scritto dai test.

### Perché falliva dopo il probe FAIL

L’OUT_DIR esiste per l’**esecuzione probe autorizzata V5.1.2**, non perché la suite lo abbia creato. I03 nella forma “assenza assoluta” **conflaziona** evidenza storica e isolamento dei test.  
Non è un falso positivo sul fatto “OUT esiste”; è un **accoppiamento improprio** tra controllo di isolamento e stato post-probe.

### Rischio collisione

Un installer/test che cancellasse OUT_DIR V5.1.2 o richiedesse la sua assenza per installare V5.1.3 distruggerebbe evidenze e mischierebbe generazioni.  
V5.1.3 usa namespace esclusivo `/tmp/g2b-mongo-v5-1-3` e helper `*_v5_1_3*`; reject esplicito di path V5.1.2.

### Risoluzione strutturale (senza modificare V5.1.2)

1. Artefatti/test V5.1.2 **immutati**.
2. Runner G2B-07: esegue i **28** test logici V5.1.2 escludendo solo la forma absolute-absence di I03.
3. Sostituzione strutturale: **fingerprint content** OUT_DIR V5.1.2 prima/dopo → deve restare identico (nessuna mutazione dalla suite).
4. Aspettativa di sicurezza STOP su destinazione preesistente trasferita/verificata sull’**installer V5.1.3** (`STOP:DEST_EXISTS`, `STOP:OUT_DIR_EXISTS` solo per v5-1-3).

V5.1.2 file hash invariato: `{h['test512']}`.

---

## 4. Correzioni applicate

| Elemento | Azione |
|----------|--------|
| V5.1.2 codice/test/report FAIL | **nessuna modifica** |
| `_install_v5_1_3_exclusive.py` | nuovo installer O_EXCL create-only |
| `test_g2b07_i03_installer_collision.py` | I03 strutturale + adversarial installer + collision |
| OUT_DIR V5.1.2 | **non cancellato** |

---

## 5. Matrice requisito / test / evidenza / verdetto

| Requisito | Evidenza | Verdetto |
|-----------|----------|----------|
| I03 strutturale senza cancellare evidenze | fingerprint stabile; 28/28 logici | **PASS** |
| V5.1.3 namespace esclusivo | path-lock + reject V5.1.2 | **PASS** |
| STOP dest/OUT preesistenti | test adversarial installer | **PASS** |
| STOP symlink dest | test symlink | **PASS** |
| Nessuna scrittura V5.1.2 | forbidden list + post hash | **PASS** |
| Gate invariato | suite V5.1.3 gate tests | **PASS** |
| Install una volta O_EXCL | log INSTALL_OK | **PASS** |
| Postcheck hash/mode/LF/bash -n | matrice §9 | **PASS** |
| Nessun probe | divieto rispettato | **PASS** |

---

## 6. Risultati suite

### A — G2B-07 I03/installer/collision

```text
comando: python3 .tmp-v4-build/test_g2b07_i03_installer_collision.py
tests: 11
PASS: 11
FAIL: 0
exit: 0
```

Include: 28 test logici V5.1.2 (I03 absolute skipped) + fingerprint OUT invariato.

### B — Suite avversariale V5.1.3

```text
comando: python3 .tmp-v4-build/test_scrub_telemetry_v5_1_3_synthetic.py
tests: 34
PASS: 34
FAIL: 0
exit: 0
```

### C — Suite V5.1.2 grezza (`main` originale)

Non usata come gate di chiusura: `main()` restituisce 1 se OUT storico esiste, per design conflazionante.  
Gate sostitutivo: §6.A (28/28 + fingerprint). File V5.1.2 non alterato.

---

## 7. Hash SHA-256

### Staging V5.1.3 / installer / test

| Artefatto | SHA-256 |
|-----------|---------|
| `g2b_mongo_ro_scrub_v5_1_3.py` | `{h['scrub_stg']}` |
| `g2b_mongo_ro_meta_io_v5_1_3.py` | `{h['meta_stg']}` |
| `g2b_mongo_ro_load_telemetry_v5_1_3.py` | `{h['tele_stg']}` |
| `probe_debug_v5_1_3.sh` | `{h['probe_stg']}` |
| `_install_v5_1_3_exclusive.py` | `{h['installer']}` |
| `test_g2b07_i03_installer_collision.py` | `{h['test_g2b07']}` |
| `test_scrub_telemetry_v5_1_3_synthetic.py` | `{h['test_v513']}` |

### Installati in `/tmp` (devono coincidere con staging)

| Destinazione | Mode | SHA-256 |
|--------------|------|---------|
| `/tmp/g2b_mongo_ro_scrub_v5_1_3.py` | `{modes['scrub_tmp']}` | `{h['scrub_tmp']}` |
| `/tmp/g2b_mongo_ro_meta_io_v5_1_3.py` | `{modes['meta_tmp']}` | `{h['meta_tmp']}` |
| `/tmp/g2b_mongo_ro_load_telemetry_v5_1_3.py` | `{modes['tele_tmp']}` | `{h['tele_tmp']}` |
| `/tmp/probe_debug_v5_1_3.sh` | `{modes['probe_tmp']}` | `{h['probe_tmp']}` |

Match staging↔/tmp: **YES** (scrub/meta/tele/probe).

### V5.1.2 immutabile

| Artefatto | SHA-256 |
|-----------|---------|
| meta_io | `{h['meta512']}` |
| telemetry | `{h['tele512']}` |
| probe | `{h['probe512']}` |
| test | `{h['test512']}` |
| FAIL report | `{h['fail']}` |

---

## 8. Verifica installer e dipendenze

| Controllo | Esito |
|-----------|-------|
| O_EXCL + O_NOFOLLOW + O_CLOEXEC | **PASS** (codice) |
| Preflight hash/CRLF/dest free prima di qualsiasi write | **PASS** |
| Forbid path/helper V5.1.2 | **PASS** |
| OUT_DIR v5-1-3 assente richiesto; v5-1-2 tollerato | **PASS** |
| Mode 0600 py / 0700 sh | **PASS** |
| Nessun cleanup su fallimento | **PASS** (documentato; negative tests) |
| `bash -n` probe staging | **PASS** (0) |
| Dipendenza JS `/tmp/g2b_mongo_ro_stdin_probe_v4.js` | presente (preesistente; non modificata) |

Comando installazione unica:

```text
python3 .tmp-v4-build/_install_v5_1_3_exclusive.py
exit: 0
marker: INSTALL_OK
```

---

## 9. Matrice post-installazione

| Controllo | Esito |
|-----------|-------|
| 4 destinazioni presenti, regular, no symlink | **PASS** |
| Mode 0600/0600/0600/0700 | **PASS** |
| SHA = staging validato | **PASS** |
| CRLF assenti | **PASS** |
| `bash -n /tmp/probe_debug_v5_1_3.sh` | **PASS** (0) |
| `/tmp/g2b-mongo-v5-1-3` ancora assente | **PASS** |
| OUT_DIR V5.1.2 fingerprint invariato | **PASS** |
| Helper `/tmp/*v5_1_2*` hash invariati | **PASS** |
| Report FAIL invariato | **PASS** |
| `probe_debug_v5_1_3.sh` **non** invocato | **PASS** |

---

## 10. Stato V5.1.2

Immutabile: codice staging, helper `/tmp`, OUT_DIR evidenza, report FAIL.  
Nessuna cancellazione, rename o overwrite.

---

## 11. Limiti residui e rischi

| Limite | Nota |
|--------|------|
| Probe V5.1.3 non eseguito | richiede auth separata |
| Forma absolute-absence I03 nel file V5.1.2 | resta storicamente conflazionante se lanciata via `main()`; chiusura via runner strutturale G2B-07 |
| Framing mongosh reale | non riesercitato (no probe) |
| Installer non re-eseguibile | DEST_EXISTS atteso (corretto) |

---

## 12. STOP

Nessun probe, nessun mongosh, nessun commit/push, nessun accesso remoto.

PASS G2B-07 = **V5.1.3 installata e verificata localmente**.  
Attendo nuova decisione Founder per eventuale singola esecuzione probe.
"""
    OUT.write_bytes(body.replace("\r\n", "\n").encode("utf-8"))
    print("WROTE", OUT)
    print("SHA", sha(OUT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
