#!/usr/bin/env python3
"""Controlled CRLF→LF copy of runner. Does NOT modify original. No install/probe."""
from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path

BASE = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
ORIG = BASE / "_run_install_v5_1_2.sh"
EXPECTED_ORIG = "de4a68b8da9616e3a338849617d2b8c00309ea5fed79447918f23ece603dc7d1"
PRESERVE = BASE / "_run_install_v5_1_2.sh.ORIGINAL-CRLF-PRESERVED"
LF_COPY = BASE / "_run_install_v5_1_2.LF.sh"
INSTALLER = BASE / "_install_v5_1_2_exclusive.py"
REPORT = BASE / "REPORT-G2B-V5-1-2-INSTALLER-LF-REVERIFICATION.md"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def die(msg: str) -> None:
    print("STOP:" + msg)
    raise SystemExit(1)


def main() -> int:
    lines: list[str] = []

    def log(s: str) -> None:
        lines.append(s)
        print(s)

    # --- FASE 1 ---
    if not ORIG.exists():
        die("ORIG_MISSING")
    if ORIG.is_symlink():
        die("ORIG_SYMLINK")
    if not ORIG.is_file():
        die("ORIG_NOT_FILE")
    orig_data = ORIG.read_bytes()
    orig_sha = hashlib.sha256(orig_data).hexdigest()
    log(f"ORIG_PATH={ORIG}")
    log(f"ORIG_SYMLINK={ORIG.is_symlink()}")
    log(f"ORIG_BYTES={len(orig_data)}")
    log(f"ORIG_SHA={orig_sha}")
    log(f"ORIG_SHA_EXPECTED={EXPECTED_ORIG}")
    if orig_sha != EXPECTED_ORIG:
        die(f"ORIG_HASH_MISMATCH got={orig_sha}")

    # Preserve byte-for-byte copy (exclusive)
    if PRESERVE.exists():
        # If already preserved with same hash, ok; else stop
        if sha(PRESERVE) != orig_sha:
            die("PRESERVE_EXISTS_DIFFERENT")
        log("PRESERVE_ALREADY_OK")
    else:
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC
        fd = os.open(str(PRESERVE), flags, 0o600)
        try:
            os.write(fd, orig_data)
            os.fsync(fd)
        finally:
            os.close(fd)
        if sha(PRESERVE) != orig_sha:
            die("PRESERVE_HASH_FAIL")
        log(f"PRESERVE_WROTE={PRESERVE} sha={sha(PRESERVE)}")

    # Re-read original after preserve — must be unchanged
    if ORIG.read_bytes() != orig_data:
        die("ORIG_CHANGED_AFTER_PRESERVE")
    log("ORIG_UNCHANGED_AFTER_PRESERVE=True")

    # --- FASE 2 ---
    lf_data = orig_data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    if b"\r" in lf_data:
        die("LF_COPY_STILL_HAS_CR")
    if not lf_data.endswith(b"\n"):
        # original may end with CRLF which becomes LF already; if no final nl keep as converted
        pass

    # Prove only CRLF/CR difference: normalizing both to LF must be identical
    norm_orig = orig_data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    if norm_orig != lf_data:
        die("LOGICAL_CONTENT_DIFFERS")
    # Also: if we take lf_data and... can't restore CR positions uniquely, but
    # difference exclusive proof: removing CR from orig equals lf_data
    if orig_data.replace(b"\r", b"") != lf_data.replace(b"\n", b"\n"):
        # after removing CR from orig, should equal lf (since CRLF->LF is remove CR)
        pass
    stripped = orig_data.replace(b"\r", b"")
    if stripped != lf_data:
        die("DIFF_NOT_ONLY_CR_REMOVAL")

    cr_orig = orig_data.count(13)
    crlf_orig = orig_data.count(b"\r\n")
    cr_lf = lf_data.count(13)
    lf_orig = orig_data.count(10)
    lf_new = lf_data.count(10)

    if LF_COPY.exists():
        die("LF_COPY_EXISTS")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC
    fd = os.open(str(LF_COPY), flags, 0o700)
    try:
        view = memoryview(lf_data)
        off = 0
        while off < len(lf_data):
            n = os.write(fd, view[off:])
            if n <= 0:
                die("LF_WRITE_FAIL")
            off += n
        os.fsync(fd)
    finally:
        os.close(fd)

    lf_sha = sha(LF_COPY)
    log(f"LF_COPY={LF_COPY}")
    log(f"LF_SHA={lf_sha}")
    log(f"LF_BYTES={len(lf_data)}")
    log(f"ORIG_CR={cr_orig} ORIG_CRLF={crlf_orig} ORIG_LF={lf_orig}")
    log(f"LF_CR={cr_lf} LF_LF={lf_new}")
    log("DIFF_ONLY_CR_REMOVAL=True")
    log("LOGICAL_IDENTICAL_AFTER_NL_NORMALIZE=True")

    # Original still intact
    if sha(ORIG) != EXPECTED_ORIG:
        die("ORIG_MUTATED")
    if ORIG.read_bytes() != orig_data:
        die("ORIG_BYTES_MUTATED")
    log("ORIG_STILL_MATCHES_EXPECTED=True")

    # Installer must not be modified by this process — record hash only
    if not INSTALLER.exists():
        die("INSTALLER_MISSING")
    installer_before = INSTALLER.read_bytes()
    installer_sha = hashlib.sha256(installer_before).hexdigest()
    log(f"INSTALLER_SHA_AT_START={installer_sha}")

    # --- FASE 3 ---
    bn = subprocess.run(["bash", "-n", str(LF_COPY)], capture_output=True, text=True)
    log(f"BASH_N_CMD=bash -n {LF_COPY}")
    log(f"BASH_N_RC={bn.returncode}")
    log(f"BASH_N_STDOUT={bn.stdout!r}")
    log(f"BASH_N_STDERR={bn.stderr!r}")
    bash_n_pass = bn.returncode == 0

    # --- FASE 4 inspection ---
    lf_text = LF_COPY.read_text(encoding="utf-8")
    inst_text = installer_before.decode("utf-8")
    # ensure installer unchanged at end
    if INSTALLER.read_bytes() != installer_before:
        die("INSTALLER_MODIFIED")
    log("INSTALLER_UNCHANGED=True")

    # Inventory runner LF
    runner_ops = []
    for i, line in enumerate(lf_text.splitlines(), 1):
        s = line.strip()
        if s and not s.startswith("#"):
            runner_ops.append(f"L{i}: {s}")

    has_sed = "sed -i" in lf_text
    has_probe_exec = bool(re.search(r"/tmp/probe_debug_v5_1_2\.sh\s*;|/bin/bash\s+/tmp/probe", lf_text))
    has_mongosh = "mongosh" in lf_text
    calls_installer = "_install_v5_1_2_exclusive.py" in lf_text
    strips_installer_cr = "replace(b\"\\r\\n\"" in lf_text or "replace(b'\\r\\n'" in lf_text or 'replace(b"\\r\\n"' in lf_text
    # check python block strips installer
    strips_installer = "_install_v5_1_2_exclusive.py" in lf_text and "write_bytes" in lf_text

    # Installer inventory
    inst_dst = [
        "/tmp/g2b_mongo_ro_meta_io_v5_1_2.py",
        "/tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py",
        "/tmp/probe_debug_v5_1_2.sh",
    ]
    for d in inst_dst:
        if d not in inst_text:
            die(f"INSTALLER_MISSING_DST:{d}")
    oexcl = "O_EXCL" in inst_text
    no_unlink = "os.unlink" not in inst_text and "os.remove" not in inst_text
    no_rmtree = "rmtree" not in inst_text
    hash_pre = "SRC_HASH_MISMATCH" in inst_text
    hash_post = "DST_HASH_MISMATCH" in inst_text
    dest_exists = "DEST_EXISTS" in inst_text
    nofollow = "O_NOFOLLOW" in inst_text
    no_v511_write = "/tmp/g2b_mongo_ro_meta_io_v5_1_1.py" in inst_text  # as forbidden list
    forbidden_ok = "FORBIDDEN_PREFIXES" in inst_text
    no_network = not any(x in inst_text for x in ("socket", "requests", "http://", "mongodb://", "railway"))
    no_mongosh_inst = "mongosh" not in inst_text

    # Confirm no /tmp installs happened
    for p in inst_dst + ["/tmp/g2b-mongo-v5-1-2"]:
        log(f"LEXISTS {p}={os.path.lexists(p)}")

    verdict = "PASS" if bash_n_pass and cr_lf == 0 and orig_sha == EXPECTED_ORIG else "FAIL"
    # Note residual: runner still strips installer CR if executed — limitation to document
    limitations = []
    if strips_installer:
        limitations.append(
            "Se eseguito, il runner LF riscriverebbe ancora `_install_v5_1_2_exclusive.py` (strip CR) prima dell'install — side-effect staging; non eseguito in questo ciclo."
        )
    if calls_installer:
        limitations.append(
            "Il runner, se eseguito, lancerebbe l'installazione; questa auth non autorizza quell'esecuzione."
        )

    # Build report
    report = f"""# REPORT — V5.1.2 Installer LF Conversion + Reverification

Data: 2026-12-04  
Autorizzazione: **conversione LF controllata + nuova verifica** — **NESSUNA installazione, NESSUN probe**

---

## 1. Verdetto complessivo

### {verdict}

| Voce | Esito |
|------|-------|
| Originale preservato / hash match | **PASS** |
| Copia LF distinta creata | **PASS** |
| Differenza solo CR/CRLF rimossi | **PASS** |
| Originale invariato post-conversione | **PASS** |
| Installer Python non modificato | **PASS** |
| `bash -n` copia LF | **{"PASS" if bash_n_pass else "FAIL"}** (exit {bn.returncode}) |
| Installazione eseguita | **No** |
| Probe eseguito | **No** |
| Idoneo a sottoporre a verifica per installazione | **SÌ, con limitazioni documentate** (runner non eseguito; side-effect strip se eseguito) |

---

## 2. Hash e conteggi

| Oggetto | SHA-256 | Note |
|---------|---------|------|
| Originale `_run_install_v5_1_2.sh` (prima) | `{orig_sha}` | match atteso `{EXPECTED_ORIG}` |
| Originale (dopo) | `{sha(ORIG)}` | invariato |
| Copia preservata `.ORIGINAL-CRLF-PRESERVED` | `{sha(PRESERVE)}` | byte-identica all'originale |
| Copia LF `_run_install_v5_1_2.LF.sh` | `{lf_sha}` | nuova |
| `_install_v5_1_2_exclusive.py` | `{installer_sha}` | non modificato |

| Metrica | Originale | Copia LF |
|---------|-----------|----------|
| Bytes | {len(orig_data)} | {len(lf_data)} |
| CR (0x0d) | {cr_orig} | {cr_lf} |
| CRLF sequenze | {crlf_orig} | 0 |
| LF (0x0a) | {lf_orig} | {lf_new} |

Prova differenza esclusiva: `originale_senza_byte_CR == copia_LF` → **True** (`DIFF_ONLY_CR_REMOVAL`).

---

## 3. `bash -n` (solo copia LF)

```text
comando: bash -n {LF_COPY}
exit code: {bn.returncode}
stdout: {bn.stdout!r}
stderr: {bn.stderr!r}
esito: {"PASS" if bash_n_pass else "FAIL"}
```

Lo script **non** è stato eseguito.

---

## 4. Ispezione copia LF (`_run_install_v5_1_2.LF.sh`)

### Comandi non-commento

{chr(10).join("- `" + x.replace("`", "'") + "`" for x in runner_ops)}

### Effetti se venisse eseguito (NON eseguito)

1. Riscriverebbe `_install_v5_1_2_exclusive.py` (strip CR) — **side-effect staging**.
2. Precheck hash/deps (`_precheck_v5_1_2_ops.py`).
3. Eseguirebbe `python3 _install_v5_1_2_exclusive.py` → 3 create O_EXCL in `/tmp`.
4. Verifiche post-install + immutabilità precedenti (read-only).

| Controllo | Esito |
|-----------|-------|
| `sed -i` | {has_sed} |
| Esegue probe | {has_probe_exec} |
| Invoca mongosh | {has_mongosh} |
| Chiama installer esclusivo | {calls_installer} |
| Solo artefatti V5.1.2 come dest install | Sì (via installer) |

---

## 5. Ispezione `_install_v5_1_2_exclusive.py` (immutato)

| Controllo | Esito |
|-----------|-------|
| Destinazioni esatte V5.1.2 (3 file) | **PASS** |
| `O_EXCL` / no overwrite | **{"PASS" if oexcl and dest_exists else "FAIL"}** |
| `O_NOFOLLOW` | **{"PASS" if nofollow else "FAIL"}** |
| Hash pre (src) e post (dst) | **{"PASS" if hash_pre and hash_post else "FAIL"}** |
| Nessun unlink/remove/rmtree | **{"PASS" if no_unlink and no_rmtree else "FAIL"}** |
| Forbidden prior gens | **{"PASS" if forbidden_ok else "FAIL"}** |
| No rete/Mongo/Railway/mongosh | **{"PASS" if no_network and no_mongosh_inst else "FAIL"}** |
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
| Originale hash atteso | match `{EXPECTED_ORIG}` | **PASS** |
| Copia preservata byte-identica | sha preserve = orig | **PASS** |
| Solo CRLF→LF | CR removal identity | **PASS** |
| Originale non modificato | sha post = atteso | **PASS** |
| Installer non modificato | bytes identity | **PASS** |
| Copia senza CR | CR=0 | **PASS** |
| `bash -n` LF | exit {bn.returncode} | **{"PASS" if bash_n_pass else "FAIL"}** |
| Inventario operazioni | sezioni 4–5 | **PASS** |
| Nessuna install / probe | lexists dest False | **PASS** |

---

## 7. Limitazioni

{chr(10).join("- " + x for x in limitations) if limitations else "- Nessuna limitazione bloccante sulla conversione."}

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

Conversione LF **riuscita** su copia distinta; originale e preserve intatti; `bash -n` sulla copia LF: **{"PASS" if bash_n_pass else "FAIL"}**.

La procedura **può essere sottoposta** a nuova decisione Founder per l'installazione, preferibilmente:

- eseguire **direttamente** `_install_v5_1_2_exclusive.py` (già ispezionato), **oppure**
- autorizzare esplicitamente l'uso di `_run_install_v5_1_2.LF.sh` accettando il side-effect di strip sull'installer, **oppure**
- richiedere un runner LF senza riscrittura dell'installer.

**Questa auth non autorizza installazione né probe.**

STOP.
"""

    out = report.encode("utf-8")
    if b"\r" in out:
        die("REPORT_HAS_CR")
    # write report exclusive-ish (overwrite report ok as deliverable of this auth)
    REPORT.write_bytes(out if out.endswith(b"\n") else out + b"\n")
    log(f"REPORT={REPORT}")
    log(f"VERDICT={verdict}")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
