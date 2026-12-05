#!/usr/bin/env python3
"""Write G2B-06 security preflight report (LF). Does not touch FAIL report."""
from __future__ import annotations

import hashlib
from pathlib import Path

S = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
OUT = S / "REPORT-G2B-V5-1-3-SECURITY-PREFLIGHT.md"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    arts = {
        "scrub": S / "g2b_mongo_ro_scrub_v5_1_3.py",
        "meta": S / "g2b_mongo_ro_meta_io_v5_1_3.py",
        "tele": S / "g2b_mongo_ro_load_telemetry_v5_1_3.py",
        "probe": S / "probe_debug_v5_1_3.sh",
        "test": S / "test_scrub_telemetry_v5_1_3_synthetic.py",
        "meta512": S / "g2b_mongo_ro_meta_io_v5_1_2.py",
        "tele512": S / "g2b_mongo_ro_load_telemetry_v5_1_2.py",
        "probe512": S / "probe_debug_v5_1_2.sh",
        "test512": S / "test_probe_load_telemetry_v5_1_2.py",
        "fail": S / "REPORT-G2B-V5-1-2-SINGLE-PROBE-EXECUTION.md",
    }
    h = {k: sha(v) for k, v in arts.items()}
    assert h["fail"] == "b342a83dc233a81f8cc7a1ed13d5bedee0f76b3dff7c38382e860ba900feab2e"
    assert h["meta512"] == "a3553aa561f6ffff1171f0df1cac287d82804340e2b331543a3c0df46faa65a7"
    assert h["tele512"] == "6f652c9241caf5a0ef635947406725e7c7193aa21a6b2c39fe0e9d709317fdad"
    assert h["probe512"] == "8eeaf556a8c3cd3779c5da9ff41291b0797f6e253fc54b5d4d10f8067d4d504e"
    assert h["test512"] == "8f953392d207eeb46da287128fa8928b69c7de7eec98f8ced44260276eb35206"

    body = f"""# REPORT — G2-B V5.1.3 Security Preflight (STEP G2B-06)

Data: 2026-12-04  
Autorizzazione: **OMNIA — AUTORIZZAZIONE ESPLICITA — STEP G2B-06**  
Install / probe / mongosh: **NON eseguiti**

---

## 1. Verdetto finale

### PASS — V5.1.3 validata localmente; pronta per valutazione autorizzativa di installazione

| Significato del PASS | Non significa |
|----------------------|---------------|
| Validazione locale + suite isolata OK | Installazione autorizzata |
| Pacchetto staging integro e path-locked | Probe runtime superato |
| Gate invariato | PASS retroattivo del FAIL V5.1.2 |

FAIL V5.1.2 storico: **PRESERVATO**.

---

## 2. Diagnosi e correzioni applicate in G2B-06

### Audit statico (pre-fix)

Ordine in `scrub_text`:
1. `looks_secret(line)` → `[REDACTED_LINE]` (**prima** di qualsiasi riconoscimento marker)
2. `allowlisted_emit(line)` → token nudo
3. else → redazione / reject_unknown

### Difetti / hardening applicati in questa step

Rispetto alla prima bozza V5.1.3, lo scrubber è stato **irrigidito**:

| Controllo | Implementazione |
|-----------|-----------------|
| Una sola coppia esterna ASCII `"…"` / `'…'` | `s[0]==s[-1]`, `s.count(q)==2` |
| Nessuna virgoletta interna / nested | reject se `'`/`"` in inner |
| Nessun escape backslash | reject se `\\` in inner |
| Unicode / smart / fullwidth quotes | reject se presenti in `s` |
| Inner exact allowlist (no strip interno) | `ALLOWLIST_LINE.match(inner)` |
| Secret-first | invariato / confermato |
| Prefissi, ANSI, embedding | restano redatti |

Nessun allentamento del gate telemetria.

### Pacchetto staging completato

Oltre allo scrub: `meta_io` / `load_telemetry` / `probe_debug` V5.1.3 path-locked a `/tmp/g2b-mongo-v5-1-3`, con reject esplicito di `/tmp/g2b-mongo-v5-1-2`.  
**Non installati in `/tmp`.**

---

## 3. Hash SHA-256

### V5.1.3 (staging)

| Artefatto | SHA-256 | CR |
|-----------|---------|----|
| `g2b_mongo_ro_scrub_v5_1_3.py` | `{h['scrub']}` | 0 |
| `g2b_mongo_ro_meta_io_v5_1_3.py` | `{h['meta']}` | 0 |
| `g2b_mongo_ro_load_telemetry_v5_1_3.py` | `{h['tele']}` | 0 |
| `probe_debug_v5_1_3.sh` | `{h['probe']}` | 0 |
| `test_scrub_telemetry_v5_1_3_synthetic.py` | `{h['test']}` | 0 |

`bash -n probe_debug_v5_1_3.sh` → exit **0**.

### V5.1.2 (immutabile) + report FAIL

| Artefatto | SHA-256 | Verdetto |
|-----------|---------|----------|
| `g2b_mongo_ro_meta_io_v5_1_2.py` | `{h['meta512']}` | MATCH atteso |
| `g2b_mongo_ro_load_telemetry_v5_1_2.py` | `{h['tele512']}` | MATCH |
| `probe_debug_v5_1_2.sh` | `{h['probe512']}` | MATCH |
| `test_probe_load_telemetry_v5_1_2.py` | `{h['test512']}` | MATCH |
| `REPORT-G2B-V5-1-2-SINGLE-PROBE-EXECUTION.md` | `{h['fail']}` | MATCH `b342a83d…` |

---

## 4. Confronto con V5.1.2

| Aspetto | V5.1.2 | V5.1.3 |
|---------|--------|--------|
| OUT_DIR | `/tmp/g2b-mongo-v5-1-2` | `/tmp/g2b-mongo-v5-1-3` |
| Scrub dep | `/tmp/g2b_mongo_ro_scrub_v4.py` | `/tmp/g2b_mongo_ro_scrub_v5_1_3.py` |
| Quote-unwrap allowlist | no | sì, ristretto |
| Gate `PASS_GATE` | rc0 ∧ marker scrubbed stdout | **identico** |
| Artefatti V5.1.2 | — | **non modificati** |
| Report FAIL | — | **non modificato** |

---

## 5. Matrice requisito / test / evidenza / verdetto

| Requisito | Test / evidenza | Verdetto |
|-----------|-----------------|----------|
| Unwrap solo coppia esterna ASCII | nested/mismatched/count≠2 → redact | **PASS** |
| Secret-first prima del marker | same-line / quoted+secret / secret-before | **PASS** |
| Prefissi / ANSI / embedding redatti | `> MARKER`, ESC, `xxMARKERyy` | **PASS** |
| Escape / Unicode / BOM / ZWSP | backslash, smart quotes, BOM, U+200B | **PASS** |
| Inner spaces / nested quotes | `" MARKER "`, `""MARKER""` | **PASS** |
| LF/CRLF/spazi esterni | bare + quoted CRLF; strip esterni | **PASS** |
| Nessun leak secret/URI | SYNTHETIC_SECRET / mongodb:// | **PASS** |
| Gate invariato | PASS solo rc0+marker scrub; rc≠0→FAIL_LOAD_RC | **PASS** |
| V5.1.2 + FAIL immutabili | hash + ImmutableArtifactsTests | **PASS** |
| Path-lock V5.1.3 / reject V5.1.2 OUT | PathLockV513Tests | **PASS** |
| Firma 28-byte quoted → marker sopravvive | signature test + gate | **PASS** |
| Nessun install/probe | divieti rispettati | **PASS** |

---

## 6. Risultati suite

### Suite primaria G2B-06

```text
comando: python3 .tmp-v4-build/test_scrub_telemetry_v5_1_3_synthetic.py
tests:   34
esito:   OK
exit:    0
```

### Suite V5.1.2 (regressione immutabilità codice)

```text
comando: python3 .tmp-v4-build/test_probe_load_telemetry_v5_1_2.py
tests:   29
esito:   28 OK + 1 FAIL ambientale
exit:    1
fallimento: test_I03_outdir_not_created — /tmp/g2b-mongo-v5-1-2 esiste
            (residuo legittimo del probe FAIL autorizzato V5.1.2; non cancellato)
```

Il fallimento I03 **non** indica regressione del codice V5.1.2 (hash invariati; 28 test logici OK). OUT_DIR conservato come evidenza.

---

## 7. Preflight operativo (per futura auth install — NON eseguito)

### Dipendenze previste

| Destinazione install (futura) | Sorgente staging | Mode atteso | Note |
|-------------------------------|------------------|-------------|------|
| `/tmp/g2b_mongo_ro_scrub_v5_1_3.py` | scrub V5.1.3 | 0600 | O_EXCL create-only |
| `/tmp/g2b_mongo_ro_meta_io_v5_1_3.py` | meta_io V5.1.3 | 0600 | O_EXCL |
| `/tmp/g2b_mongo_ro_load_telemetry_v5_1_3.py` | telemetry V5.1.3 | 0600 | O_EXCL |
| `/tmp/probe_debug_v5_1_3.sh` | probe V5.1.3 | 0700 | O_EXCL |
| `/tmp/g2b_mongo_ro_stdin_probe_v4.js` | dep esistente | invariata | solo `print(marker)` |

### Percorsi runtime

- `OUT_DIR=/tmp/g2b-mongo-v5-1-3` — deve essere **assente** pre-run
- Meta: `/tmp/g2b-mongo-v5-1-3/probe_debug_meta.txt`
- Probe staging-bound: META_IO/TELEMETRY sotto `.tmp-v4-build/` finché non si decide altrimenti
- Reject: V4 / V5 / V5.1.1 / **V5.1.2** OUT paths; env override `G2B_OUT_DIR` ecc.

### Anti-sovrascrittura / STOP

- Installer futuro: solo `O_EXCL` — se target esiste → STOP (no rewrite)
- Non toccare artefatti `/tmp/*v5_1_2*` né OUT_DIR V5.1.2
- Symlink su dep → STOP
- Hash mismatch vs questo report → STOP

### Condizioni di STOP pre-install (checklist)

1. Hash staging ≠ tabella §3  
2. CRLF nei file shell/py V5.1.3  
3. Target `/tmp` già presente  
4. Symlink  
5. Tentativo di riusare OUT_DIR V5.1.2  

---

## 8. Limiti residui

| Limite | Impatto |
|--------|---------|
| Framing mongosh reale del FAIL V5.1.2 non recuperabile | quote-unwrap è correzione **sufficiente per la famiglia riprodotta**, non prova runtime |
| Framing non-quote (ANSI/prefix) ancora fail-closed | eventuale fix emissione = step futuro separato |
| Nessun install / nessun probe V5.1.3 | runtime non verificato |
| OUT_DIR V5.1.2 presente | I03 ambientale; evidenza conservata |
| Installer esclusivo V5.1.3 | non prodotto in G2B-06 (solo preflight) |

---

## 9. Condizioni per lo step successivo

Lo step successivo (**install V5.1.3**) richiede **nuova autorizzazione Founder** e deve:

1. Usare installer O_EXCL create-only sui soli path §7  
2. Verificare hash post-install = §3  
3. Lasciare OUT_DIR V5.1.3 assente  
4. **Non** eseguire il probe automaticamente  

Il probe runtime richiederà **ulteriore** autorizzazione separata.

---

## 10. STOP G2B-06

Nessuna installazione, nessun probe, nessun mongosh, nessun accesso remoto, nessun commit/push.

Attendo decisione Founder.
"""
    OUT.write_bytes(body.replace("\r\n", "\n").encode("utf-8"))
    print("WROTE", OUT)
    print("SHA", sha(OUT))
    for k, v in h.items():
        print(k, v)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
