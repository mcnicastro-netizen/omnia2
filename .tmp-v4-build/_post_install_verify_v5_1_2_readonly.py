#!/usr/bin/env python3
"""READ-ONLY post-install verification for V5.1.2. No install, no probe, no mutations."""
from __future__ import annotations

import hashlib
import os
import stat
import subprocess
from pathlib import Path

BASE = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
REPORT = BASE / "REPORT-G2B-V5-1-2-POST-INSTALL-VERIFICATION.md"

EXPECTED = {
    "/tmp/g2b_mongo_ro_meta_io_v5_1_2.py": (
        "a3553aa561f6ffff1171f0df1cac287d82804340e2b331543a3c0df46faa65a7",
        0o600,
    ),
    "/tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py": (
        "6f652c9241caf5a0ef635947406725e7c7193aa21a6b2c39fe0e9d709317fdad",
        0o600,
    ),
    "/tmp/probe_debug_v5_1_2.sh": (
        "8eeaf556a8c3cd3779c5da9ff41291b0797f6e253fc54b5d4d10f8067d4d504e",
        0o700,
    ),
}

V511 = {
    "g2b_mongo_ro_meta_io_v5_1_1.py": "7986013282706c661ed10bcf9ca1c9afcec44c7544c97a01b20605f1ab49c049",
    "probe_debug_v5_1_1.sh": "5cd559cd54ec9d30f0eabb94a1bb7d4acebc23f50f0a4517850db8a06526757d",
}


def main() -> int:
    rows = []
    anomalies = []
    missing = []

    for path, (exp_hash, exp_mode) in EXPECTED.items():
        if not os.path.lexists(path):
            missing.append(path)
            rows.append(
                {
                    "path": path,
                    "exists": False,
                    "symlink": None,
                    "regular": None,
                    "mode": None,
                    "sha": None,
                    "exp": exp_hash,
                    "match": False,
                    "cr": None,
                    "exp_mode": oct(exp_mode),
                }
            )
            continue
        is_link = os.path.islink(path)
        st = os.lstat(path)
        is_reg = stat.S_ISREG(st.st_mode)
        mode = st.st_mode & 0o777
        with open(path, "rb") as f:
            data = f.read()
        sha = hashlib.sha256(data).hexdigest()
        cr = data.count(13)
        match = sha == exp_hash
        if is_link:
            anomalies.append(f"SYMLINK:{path}")
        if not is_reg:
            anomalies.append(f"NOT_REGULAR:{path}")
        if not match:
            anomalies.append(f"HASH_MISMATCH:{path}")
        if mode != exp_mode:
            anomalies.append(f"MODE_DIFF:{path}:got={oct(mode)}:exp={oct(exp_mode)}")
        if path.endswith(".sh") and cr:
            anomalies.append(f"CRLF_IN_SHELL:{path}:cr={cr}")
        elif cr and path.endswith(".py"):
            # unexpected CR in installed py
            anomalies.append(f"CR_IN_PY:{path}:cr={cr}")
        rows.append(
            {
                "path": path,
                "exists": True,
                "symlink": is_link,
                "regular": is_reg,
                "mode": oct(mode),
                "sha": sha,
                "exp": exp_hash,
                "match": match,
                "cr": cr,
                "exp_mode": oct(exp_mode),
            }
        )

    if missing:
        verdict = "STOP"
        stop_reason = "MISSING_ARTIFACTS: " + ", ".join(missing)
    else:
        stop_reason = ""
        # bash -n only if probe exists
        bn = subprocess.run(
            ["bash", "-n", "/tmp/probe_debug_v5_1_2.sh"],
            capture_output=True,
            text=True,
        )
        bash_n_rc = bn.returncode
        bash_n_out = bn.stdout
        bash_n_err = bn.stderr
        if bash_n_rc != 0:
            anomalies.append(f"BASH_N_FAIL:rc={bash_n_rc}")

        out_dir = os.path.lexists("/tmp/g2b-mongo-v5-1-2")
        if out_dir:
            anomalies.append("OUT_DIR_PRESENT")
            verdict = "STOP"
            stop_reason = "OUT_DIR /tmp/g2b-mongo-v5-1-2 present"
        else:
            # classify
            hard = [a for a in anomalies if not a.startswith("MODE_DIFF")]
            if hard:
                verdict = "STOP" if any(
                    a.startswith(("HASH_", "SYMLINK", "NOT_REGULAR", "CRLF_", "MISSING"))
                    for a in anomalies
                ) else "PASS CON LIMITAZIONI"
                if any(a.startswith(("HASH_", "SYMLINK", "NOT_REGULAR", "CRLF_")) for a in anomalies):
                    verdict = "STOP"
                elif anomalies:
                    verdict = "PASS CON LIMITAZIONI"
                else:
                    verdict = "PASS"
            else:
                verdict = "PASS" if not anomalies else "PASS CON LIMITAZIONI"

    # V5.1.1 hashes
    v511_rows = []
    for name, exp in V511.items():
        p = BASE / name
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        v511_rows.append((name, exp, h, h == exp))

    if missing:
        bash_n_rc = None
        bash_n_out = ""
        bash_n_err = ""
        out_dir = os.path.lexists("/tmp/g2b-mongo-v5-1-2")

    # Rebuild verdict cleanly
    if missing:
        verdict = "STOP"
    elif out_dir:
        verdict = "STOP"
    elif any(
        (not r["exists"])
        or r["symlink"]
        or (not r["regular"])
        or (not r["match"])
        or (r["path"].endswith(".sh") and (r["cr"] or 0) > 0)
        for r in rows
    ):
        verdict = "STOP"
    elif bash_n_rc != 0:
        verdict = "STOP"
    elif any(a.startswith("MODE_DIFF") for a in anomalies):
        verdict = "PASS CON LIMITAZIONI"
    elif anomalies:
        verdict = "PASS CON LIMITAZIONI"
    else:
        verdict = "PASS"

    report = f"""# REPORT — G2-B V5.1.2 Post-Install Verification (read-only)

Data: 2026-12-04  
Mandato: **sola lettura** — nessuna installazione, nessun probe, nessuna modifica

---

## 1. Verdetto finale

### {verdict}

{f"**Motivo STOP:** {stop_reason}" if verdict == "STOP" and stop_reason else ""}

---

## 2. Artefatti installati — hash / tipo / permessi / CRLF

| Path | Exists | Symlink | Regular | Mode (got/exp) | CR | SHA match | SHA effettivo |
|------|--------|---------|---------|----------------|----|-----------|---------------|
"""
    for r in rows:
        report += (
            f"| `{r['path']}` | {r['exists']} | {r['symlink']} | {r['regular']} | "
            f"{r['mode']}/{r['exp_mode']} | {r['cr']} | {r['match']} | "
            f"`{r['sha'] or '—'}` |\n"
        )

    report += f"""
### Hash attesi

| Path | Atteso |
|------|--------|
| meta_io | `a3553aa561f6ffff1171f0df1cac287d82804340e2b331543a3c0df46faa65a7` |
| load_telemetry | `6f652c9241caf5a0ef635947406725e7c7193aa21a6b2c39fe0e9d709317fdad` |
| probe_debug | `8eeaf556a8c3cd3779c5da9ff41291b0797f6e253fc54b5d4d10f8067d4d504e` |

---

## 3. `bash -n` (senza esecuzione)

```text
comando: bash -n /tmp/probe_debug_v5_1_2.sh
exit code: {bash_n_rc}
stdout: {bash_n_out!r}
stderr: {bash_n_err!r}
```

---

## 4. OUT_DIR

`/tmp/g2b-mongo-v5-1-2` lexists = **{out_dir}**  
Atteso: assente. Esito: **{"PASS" if not out_dir else "STOP"}**

---

## 5. Versioni precedenti V5.1.1 (immutabilità)

| Artefatto | Atteso storico | Riscontrato | Match |
|-----------|----------------|-------------|-------|
"""
    for name, exp, h, m in v511_rows:
        yn = "YES" if m else "NO"
        report += f"| `{name}` | `{exp}` | `{h}` | **{yn}** |\n"

    report += f"""
---

## 6. Matrice controllo / evidenza / verdetto

| Controllo | Evidenza | Verdetto |
|-----------|----------|----------|
| Tre file presenti | exists checks | **{"PASS" if not missing else "STOP"}** |
| SHA-256 match | tabella §2 | **{"PASS" if all(r.get("match") for r in rows if r["exists"]) and not missing else "STOP"}** |
| Non symlink | lstat | **{"PASS" if all(not r["symlink"] for r in rows if r["exists"]) else "STOP"}** |
| File regolari | S_ISREG | **{"PASS" if all(r["regular"] for r in rows if r["exists"]) else "STOP"}** |
| Permessi 0600/0700 | mode bits | **{"PASS" if not any(a.startswith("MODE_DIFF") for a in anomalies) else "PASS CON LIMITAZIONI / DIFF"}** |
| No CRLF in shell | CR count probe | **{"PASS" if all((r["cr"] or 0)==0 for r in rows if r["exists"] and r["path"].endswith(".sh")) else "STOP"}** |
| bash -n | rc={bash_n_rc} | **{"PASS" if bash_n_rc==0 else "STOP"}** |
| OUT_DIR assente | lexists={out_dir} | **{"PASS" if not out_dir else "STOP"}** |
| V5.1.1 immutati | hash storico | **{"PASS" if all(m for *_, m in v511_rows) else "STOP"}** |
| Nessuna modifica effettuata | mandato rispettato | **PASS** |

---

## 7. Anomalie / limitazioni

{chr(10).join("- " + a for a in anomalies) if anomalies else "- Nessuna anomalia rilevata."}

---

## 8. Attività non eseguite

- nessuna installazione
- nessuna esecuzione probe / mongosh
- nessun runner / suite G2-B
- nessun accesso remoto / credenziali
- nessuna modifica/cancellazione in `/tmp`
- nessun commit/push

---

## 9. Conclusione

Verdetto: **{verdict}**

Il probe **non** è autorizzato da questo incarico. Attendere nuova autorizzazione Founder.

STOP.
"""

    REPORT.write_bytes(report.replace("\r\n", "\n").encode("utf-8"))
    print(f"VERDICT={verdict}")
    for r in rows:
        print(
            f"ROW {r['path']} exists={r['exists']} match={r['match']} "
            f"mode={r['mode']} cr={r['cr']} symlink={r['symlink']}"
        )
    print(f"BASH_N_RC={bash_n_rc}")
    print(f"OUT_DIR={out_dir}")
    for name, exp, h, m in v511_rows:
        print(f"V511 {name} match={m}")
    print(f"REPORT={REPORT}")
    return 0 if verdict.startswith("PASS") else 1


if __name__ == "__main__":
    raise SystemExit(main())
