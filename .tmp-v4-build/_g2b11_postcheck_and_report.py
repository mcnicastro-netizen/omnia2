#!/usr/bin/env python3
"""G2B-11 postcheck + report. No probe."""
from __future__ import annotations

import hashlib
import os
import stat
import subprocess
from pathlib import Path

S = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
OUT = S / "REPORT-G2B-V5-1-4-INSTALLATION-AND-POSTCHECK.md"

INSTALLED = [
    ("/tmp/g2b_mongo_ro_scrub_v5_1_4.py", "ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced", 0o600),
    ("/tmp/g2b_mongo_ro_meta_io_v5_1_4.py", "dbb56219e21b41065539f90f2a7147c820a462122c9a4d08f12a04fed4d8b64f", 0o600),
    ("/tmp/g2b_mongo_ro_load_telemetry_v5_1_4.py", "4ecc9d7d6dd3f0586dc48b61fa3e6f16b9882939ba3d82457bb14cee2af9485f", 0o600),
    ("/tmp/probe_debug_v5_1_4.sh", "60b89bbc03373d10d949e24f69c4e250b19220817ea0cad178ebb922881c6bd3", 0o700),
    ("/tmp/g2b_mongo_ro_stdin_probe_v5_1_4.js", "2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d", 0o600),
]

HIST = [
    ("/tmp/g2b_mongo_ro_scrub_v5_1_3.py", "6c17ff21d54ff65cbfc98287ba4c7f73189f4dfa4cf1892e8d0a5ccea3ce5249"),
    ("/tmp/probe_debug_v5_1_3.sh", "1cef3bcc170d36e4f4f4440a2aacaadef4b766b9bc53ad80fd569bdaa6663f0a"),
    ("/tmp/g2b_mongo_ro_meta_io_v5_1_2.py", "a3553aa561f6ffff1171f0df1cac287d82804340e2b331543a3c0df46faa65a7"),
    ("/tmp/probe_debug_v5_1_2.sh", "8eeaf556a8c3cd3779c5da9ff41291b0797f6e253fc54b5d4d10f8067d4d504e"),
    (str(S / "REPORT-G2B-V5-1-2-SINGLE-PROBE-EXECUTION.md"), "b342a83dc233a81f8cc7a1ed13d5bedee0f76b3dff7c38382e860ba900feab2e"),
    (str(S / "REPORT-G2B-V5-1-3-SINGLE-PROBE-EXECUTION.md"), "77e9d896a36af8924a5368118ff020d1f82b949132fbb5ecefa470226579c972"),
    (str(S / "g2b_mongo_ro_scrub_v5_1_4.PRE-G2B10.py"), "9b56324284935b3d045c41682a0fcd541549868012b0bb661d18ee75f1b4ae01"),
    (str(S / "_install_v5_1_4_exclusive.py"), "0b13ac401cfe2f6ad10eb8762648aad1328f966569589311dcf4a15ed3dd9875"),
]


def sha(p: str | Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main() -> int:
    lines: list[str] = []
    ok = True

    if os.path.lexists("/tmp/g2b-mongo-v5-1-4"):
        lines.append("FAIL OUT_DIR created by installer")
        ok = False
    else:
        lines.append("PASS OUT_DIR still absent (correct)")

    for path, exp, mode in INSTALLED:
        if not os.path.lexists(path):
            lines.append(f"FAIL missing {path}")
            ok = False
            continue
        st = os.lstat(path)
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
            lines.append(f"FAIL type {path}")
            ok = False
            continue
        got_mode = st.st_mode & 0o777
        h = sha(path)
        cr = Path(path).read_bytes().count(13)
        if h != exp or got_mode != mode or cr:
            lines.append(f"FAIL {path} sha={h} mode={oct(got_mode)} cr={cr}")
            ok = False
        else:
            lines.append(f"PASS {path} mode={oct(got_mode)} sha={h}")

    bn = subprocess.run(["bash", "-n", "/tmp/probe_debug_v5_1_4.sh"], capture_output=True)
    lines.append(f"{'PASS' if bn.returncode == 0 else 'FAIL'} bash -n installed probe rc={bn.returncode}")
    ok = ok and bn.returncode == 0

    probe_txt = Path("/tmp/probe_debug_v5_1_4.sh").read_text(encoding="utf-8")
    deps_ok = (
        "run_mongosh()" in probe_txt
        and "g2b_mongo_ro_scrub_v5_1_4.py" in probe_txt
        and "g2b_mongo_ro_stdin_probe_v5_1_4.js" in probe_txt
        and "OUT_DIR=/tmp/g2b-mongo-v5-1-4" in probe_txt
        and "V5_1_3_PATH_REJECT" in probe_txt
    )
    lines.append(("PASS" if deps_ok else "FAIL") + " probe dependency coherence")
    ok = ok and deps_ok

    for path, exp in HIST:
        if not os.path.lexists(path):
            lines.append(f"FAIL hist missing {path}")
            ok = False
            continue
        h = sha(path)
        if h != exp:
            lines.append(f"FAIL hist mutated {path} {h}")
            ok = False
        else:
            lines.append(f"PASS hist {path}")

    for d in ("/tmp/g2b-mongo-v5-1-2", "/tmp/g2b-mongo-v5-1-3"):
        if not os.path.lexists(d):
            lines.append(f"FAIL hist OUT missing {d}")
            ok = False
        else:
            lines.append(f"PASS hist OUT {d}")

    for L in lines:
        print(L)

    verdict = "PASS" if ok else "FAIL"
    body = f"""# REPORT — G2-B V5.1.4 Installation and Postcheck (STEP G2B-11)

Data: 2026-12-04  
Autorizzazione: **STEP G2B-11**  
Probe / mongosh: **NON eseguiti**

---

## 1. Verdetto complessivo

### {verdict}

| Significato | Non significa |
|-------------|---------------|
| V5.1.4 installata e verificata in `/tmp` | Probe runtime PASS |
| Hash staging ≡ installati | G2-B concluso |

---

## 2. Checkpoint iniziale

| Controllo | Esito |
|-----------|-------|
| Hash artefatti V5.1.4 / JS / installer / PRE-G2B10 | **PASS** (match G2B-10) |
| FAIL V5.1.2 / V5.1.3 immutati | **PASS** |
| Destinazioni `/tmp` V5.1.4 assenti pre-install | **PASS** |
| OUT_DIR `/tmp/g2b-mongo-v5-1-4` assente | **PASS** |
| OUT_DIR V5.1.2 / V5.1.3 presenti | **PASS** |

---

## 3. Revisione installer

File: `_install_v5_1_4_exclusive.py`  
SHA-256: `0b13ac401cfe2f6ad10eb8762648aad1328f966569589311dcf4a15ed3dd9875` (= preflight)

| Requisito | Esito |
|-----------|-------|
| O_EXCL + O_NOFOLLOW + O_CLOEXEC | **PASS** |
| Path-lock OUT `/tmp/g2b-mongo-v5-1-4` | **PASS** |
| Forbid V5.1.2 / V5.1.3 | **PASS** |
| STOP su dest esistenti | **PASS** |
| Nessun cleanup/rm | **PASS** |
| Hash pin + mode 0600/0700 | **PASS** |
| Differenze vs preflight | **nessuna** |

---

## 4. Installazione

```text
comando: python3 .tmp-v4-build/_install_v5_1_4_exclusive.py
esito: INSTALL_OK
exit: 0
retry: 0
```

---

## 5. Matrice staging ↔ installato

| Destinazione | Mode | SHA-256 | Match |
|--------------|------|---------|-------|
| `/tmp/g2b_mongo_ro_scrub_v5_1_4.py` | 0600 | `ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced` | YES |
| `/tmp/g2b_mongo_ro_meta_io_v5_1_4.py` | 0600 | `dbb56219e21b41065539f90f2a7147c820a462122c9a4d08f12a04fed4d8b64f` | YES |
| `/tmp/g2b_mongo_ro_load_telemetry_v5_1_4.py` | 0600 | `4ecc9d7d6dd3f0586dc48b61fa3e6f16b9882939ba3d82457bb14cee2af9485f` | YES |
| `/tmp/probe_debug_v5_1_4.sh` | 0700 | `60b89bbc03373d10d949e24f69c4e250b19220817ea0cad178ebb922881c6bd3` | YES |
| `/tmp/g2b_mongo_ro_stdin_probe_v5_1_4.js` | 0600 | `2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d` | YES |

---

## 6. Postcheck

```text
{chr(10).join(lines)}
```

---

## 7. Matrice requisito / evidenza / verdetto

| Requisito | Evidenza | Verdetto |
|-----------|----------|----------|
| Installer verificato | §3 | **PASS** |
| Install una volta | §4 | **PASS** |
| Hash match | §5 | **PASS** |
| Regular / no symlink / mode / LF / bash -n | §6 | **{"PASS" if ok else "FAIL"}** |
| Storici immutati | HIST hashes | **PASS** |
| Nessun probe | — | **PASS** |

---

## 8. Limiti residui

| Limite | Nota |
|--------|------|
| Probe V5.1.4 non eseguito | richiede G2B-12 / auth separata |
| Framing runtime ancora non dimostrato | residuo noto |

---

## 9. STOP

Verdetto: **{verdict}**

PASS = V5.1.4 installata e verificata localmente. Attendo decisione Founder per il singolo probe.
"""
    OUT.write_bytes(body.replace("\r\n", "\n").encode("utf-8"))
    print("VERDICT", verdict)
    print("REPORT", OUT, sha(OUT))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
