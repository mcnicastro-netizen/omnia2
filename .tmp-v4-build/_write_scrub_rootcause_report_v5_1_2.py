#!/usr/bin/env python3
"""Write offline root-cause report (LF). Does not modify FAIL probe report."""
from __future__ import annotations

import hashlib
from pathlib import Path

STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
REPORT = STAGING / "REPORT-G2B-V5-1-2-SCRUBBER-ROOT-CAUSE-AND-SYNTHETIC-REPRODUCTION.md"
FAIL = STAGING / "REPORT-G2B-V5-1-2-SINGLE-PROBE-EXECUTION.md"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    fail_sha = sha(FAIL)
    body = f"""# REPORT — G2-B V5.1.2 Scrubber Root-Cause + Synthetic Reproduction

Data: 2026-12-04  
Autorizzazione: diagnosi offline + riproduzione sintetica + correzione locale V5.1.3 se dimostrata  
Probe / mongosh / retry / install: **NON eseguiti**

---

## 1. Verdetto complessivo

### ROOT CAUSE DIMOSTRATA (meccanismo) + CORREZIONE LOCALE V5.1.3 VERIFICATA (test isolati)

| Voce | Stato |
|------|-------|
| FAIL probe V5.1.2 originale | **PRESERVATO** (immutato) |
| Meccanismo class B | **DIMOSTRATO** |
| Framing mongosh esatto (byte-for-byte del raw load) | **NON DETERMINATO** (mktemp rimossi; famiglia di fixture firmate sì) |
| Regola scrub responsabile di `[REDACTED_LINE]` | **DIMOSTRATA** |
| Riproduzione sintetica firma meta (28→48, 3 redacts, class B) | **PASS** |
| Correzione V5.1.3 scrub (quote-unwrap sicuro) | **implementata in staging + 16/16 test PASS** |
| Privacy (no leak SYNTHETIC_SECRET / URI) | **PRESERVATA** nei test |
| Install / nuovo probe | **NON ESEGUITI** |

---

## 2. Hash e inventario artefatti analizzati

### 2.1 Report FAIL originale (immutabile)

| File | SHA-256 | Note |
|------|---------|------|
| `REPORT-G2B-V5-1-2-SINGLE-PROBE-EXECUTION.md` | `{fail_sha}` | non modificato da questa sessione |

### 2.2 Artefatti V5.1.2 (staging) — immutati

| File | SHA-256 | Symlink | Note |
|------|---------|---------|------|
| `g2b_mongo_ro_meta_io_v5_1_2.py` | `a3553aa561f6ffff1171f0df1cac287d82804340e2b331543a3c0df46faa65a7` | no | |
| `g2b_mongo_ro_load_telemetry_v5_1_2.py` | `6f652c9241caf5a0ef635947406725e7c7193aa21a6b2c39fe0e9d709317fdad` | no | |
| `probe_debug_v5_1_2.sh` | `8eeaf556a8c3cd3779c5da9ff41291b0797f6e253fc54b5d4d10f8067d4d504e` | no | |
| `test_probe_load_telemetry_v5_1_2.py` | `8f953392d207eeb46da287128fa8928b69c7de7eec98f8ced44260276eb35206` | no | |

### 2.3 Dipendenza scrub usata dal probe (e staging)

| File | SHA-256 | Note |
|------|---------|------|
| `/tmp/g2b_mongo_ro_scrub_v4.py` (e `scrub_staged.py`) | `b340a1f9c97a6dbda9b5d69897c63ee5ac7a39e7088da00b43ff51bd1819fd7f` | LF; **usato dal probe** |
| `.tmp-v4-build/g2b_mongo_ro_scrub_v4.py` | `cab6ea94702b14b37d4a1261e22b078b66c61311c24625fb07ea35c1a176f5f3` | **CRLF** (stesso testo logico; non usato dal probe) |
| `/tmp/g2b_mongo_ro_stdin_probe_v4.js` | `2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d` | `print("G2B_STDIN_PROBE_OK");\\n` |

### 2.4 Evidenze OUT_DIR post-probe (sola lettura)

| Artefatto | Evidenza |
|-----------|----------|
| `load_stdout.scrub` | 48 byte = `[REDACTED_LINE]\\n` ×3 |
| `load_stderr.scrub` | 0 byte |
| `probe_debug_meta.txt` | `load_rc=0`, raw_out=28, scrub_out=48, raw_marker=yes, scrub_marker=no, class=B, verdict=FAIL_LOAD_MARKER |
| raw mktemp | assenti (cleanup trap) — **byte grezzi load non recuperabili** |

### 2.5 Nuovi artefatti V5.1.3 (solo staging, non installati)

| File | SHA-256 |
|------|---------|
| `g2b_mongo_ro_scrub_v5_1_3.py` | `{sha(STAGING / "g2b_mongo_ro_scrub_v5_1_3.py")}` |
| `test_scrub_telemetry_v5_1_3_synthetic.py` | `{sha(STAGING / "test_scrub_telemetry_v5_1_3_synthetic.py")}` |

---

## 3. Ricostruzione del flusso stdout (ramo load)

```
mongosh --nodb --quiet  <  printf 'load("…/stdin_probe_staged.js")\\n'
        │
        ▼
 raw stdout (mktemp)     raw stderr (mktemp)
   bytes=28 (meta)         bytes=0
   marker substring=yes    marker=no
        │
        ▼
 telemetry.evaluate → default_scrub_fn_from_module(scrub_staged.py)
        │  scrub_text(text, reject_unknown=False)
        ▼
 per riga:
   1) ALLOWLIST_LINE.match(line.strip())  → keep token
   2) looks_secret(line)                  → [REDACTED_LINE]
   3) non-empty non-allowlist             → [REDACTED_LINE]   ← REGOLA ATTIVA
        │
        ▼
 scrubbed stdout persistito (O_EXCL): 48 byte, 3× [REDACTED_LINE]
 marker_present(scrubbed) == False
        │
        ▼
 classify_root_cause: raw_out=yes & scrub_out=no → class B
 verdict: rc==0 and not m_out → FAIL_LOAD_MARKER
 emit: FAIL:PROBE_LOAD_MARKER / STOP:PROBE_LOAD_FAIL / exit 1
```

Contrasto utile: nella **stessa** run, il ramo `--file` ha emesso `PROBE_FILE_OK` (marker sopravvissuto allo scrub). Quindi il JS e lo scrubber **possono** accettare il marker nudo; il ramo `load()` ha prodotto uno stdout grezzo **diverso** (28 byte, 3 linee non allowlist-esatte).

---

## 4. Root cause

### Dimostrata

1. **Telemetria corretta:** `load_marker_raw_stdout=yes` vs `load_marker_stdout=no` ⇒ class **B** per design (`classify_root_cause`).
2. **Scrub perde il marker** perché `marker_present` sul grezzo è una ricerca di **substring**, mentre l’allowlist scrub richiede **match esatto di riga** (`^G2B_STDIN_PROBE_OK$` dopo strip).
3. **Regola esatta di redazione:** in `scrub_text` (sanitize / `reject_unknown=False`), dopo fallimento allowlist e assenza `looks_secret`, ogni riga non vuota esegue `out.append("[REDACTED_LINE]")` — **non** la regola DENY dei secret (per le fixture framed senza secret).
4. **Firma osservata riprodotta offline:** payload sintetici da 28 byte con marker **framed** (es. `true\\n"G2B_STDIN_PROBE_OK"\\n!\\n`) producono **identica** firma meta: class B, scrub 48 byte, 3× `[REDACTED_LINE]`, `FAIL_LOAD_MARKER`.

### Non determinato

- Il **contenuto esatto** dei 28 byte grezzi del probe (mktemp cancellati).
- Quale framing mongosh preciso (quote / prompt / ANSI / altro) sia stato emesso in quella run.
- Resta dimostrato che appartiene alla **famiglia** “marker presente come substring su riga non allowlist-esatta”.

### Ipotesi A–E

| Ipotesi | Esito |
|---------|-------|
| A. Regola generica di redazione | **CONFERMATA** come meccanismo operativo (ramo non-allowlist → REDACTED_LINE) |
| B. Marker + materiale sensibile stessa riga | **POSSIBILE in generale**; **non necessaria** per spiegare la firma 28/48 (fixture framed senza secret la riproducono) |
| C. Framing / struttura riga | **CONFERMATA** come causa sufficiente; variante esatta mongosh **non determinata** |
| D. Telemetria stream sbagliato | **ESCLUSA** (raw yes / scrub no coerenti; stderr 0) |
| E. Encoding / newline | **ESCLUSA come causa primaria** (CRLF/spazi su marker nudo → PASS allowlist) |

---

## 5. Regola esatta responsabile

File: `/tmp/g2b_mongo_ro_scrub_v4.py` → `scrub_text()` (sanitize):

```text
if ALLOWLIST_LINE.match(line.strip()): keep
elif looks_secret(line): "[REDACTED_LINE]"
elif reject_unknown and line.strip(): reject stream
elif line.strip() == "": drop
else: "[REDACTED_LINE]"   # ← questa
```

Allowlist include già `G2B_STDIN_PROBE_OK`, ma **solo** come riga intera.  
`"G2B_STDIN_PROBE_OK"`, `> G2B_STDIN_PROBE_OK`, ANSI+marker, `xxMARKERyy` → redazione intera riga → substring marker distrutta nello scrubbed.

---

## 6. Matrice fixture sintetiche (scrub V4 operativo del probe)

Legenda gate: telemetria V5.1.2 con `rc=0` e marker solo su stdout scrubbed ⇒ `PASS_GATE`, altrimenti `FAIL_LOAD_MARKER`.

| Fixture | Input (sintetico) | Scrub out (essenza) | Marker scrub | Privacy leak | Class | Gate |
|---------|-------------------|---------------------|--------------|--------------|-------|------|
| 01 alone LF | `MARKER\\n` | keep | yes | no | OK | PASS |
| 02 surround safe | safe + MARKER + safe | keep marker | yes | no | OK | PASS |
| 03 adjacent secret lines | SECRET / MARKER / SECRET | redacted / marker / redacted | yes | no | OK | PASS |
| 04 same-line secret | `MARKER password=SECRET` | REDACTED | no | no | B | FAIL |
| 05 CRLF | `MARKER\\r\\n` | keep | yes | no | OK | PASS |
| 07 spaces/tabs | padded MARKER | keep | yes | no | OK | PASS |
| 08a double quotes | `"MARKER"` | REDACTED | no | no | B | FAIL |
| 08b single quotes | `'MARKER'` | REDACTED | no | no | B | FAIL |
| 08c prompt prefix | `> MARKER` | REDACTED | no | no | B | FAIL |
| 08g embedded | `xxMARKERyy` | REDACTED | no | no | B | FAIL |
| 09 absent | no marker | — | no | no | A | FAIL |
| 10 duplicate | MARKER×2 | keep | yes | no | OK | PASS |
| 11 stderr only | marker su stderr | (stdout vuoto) | stdout no | no | C | FAIL |
| 12 empty | `""` / `\\n` | empty | no | no | A | FAIL |
| 28-signature quoted | `true\\n"MARKER"\\n!\\n` (28B) | 3× REDACTED (48B) | no | no | B | FAIL |

`REPRO_MATCH_PROBE_META_SIGNATURE=YES` per la fixture 28-byte quoted.

---

## 7. Risultati test sintetici / regressione V5.1.3

Comando: `python3 .tmp-v4-build/test_scrub_telemetry_v5_1_3_synthetic.py`  
**Esito: 16/16 OK — exit code 0**

Copertura: immutabilità V5.1.2 + report FAIL; scrub V5.1.3 quote-unwrap; privacy same-line secret; prefissi/ANSI ancora fail-closed; integrazione telemetria V5.1.2 + scrub V5.1.3 sulla firma 28-byte → `PASS_GATE`.

---

## 8. Correzione V5.1.3 (locale, non installata)

### Delta minimo (`g2b_mongo_ro_scrub_v5_1_3.py`)

1. `looks_secret(line)` **prima** di qualsiasi keep/unwrap → niente estrazione marker da righe sensibili.
2. Allowlist esatta invariata.
3. **Solo** unwrap di **una** coppia di virgolette matching (`"` o `'`) intorno a un token allowlist; si emette il **token nudo**.
4. Prefissi, ANSI, embedding, contenuto misto → restano `[REDACTED_LINE]`.
5. Nessun cambiamento al gate telemetria (`PASS_GATE` solo con marker nello stdout scrubbed + rc=0).

### Cosa non fa

- nessuna whitelist indiscriminata;
- nessun passthrough del grezzo;
- nessuna conversione stderr→stdout;
- nessun PASS su solo exit 0.

### Limite residuo della correzione

Se mongosh emettesse framing **non** riducibile a quote-wrap (es. `> MARKER`, ANSI), V5.1.3 scrub **continua a fallire in modo fail-closed** (corretto per privacy). Serve allora correzione lato emissione/probe in una fase successiva autorizzata — **senza** allentare lo scrub.

---

## 9. Test di regressione ed exit code

| Suite | Tests | Exit |
|-------|-------|------|
| `test_scrub_telemetry_v5_1_3_synthetic.py` | 16 | **0** |

V5.1.2 suite FIFO/TOCTOU: **non rilanciata** (artefatti immutati; fuori scope minimo). Hash V5.1.2 verificati nella suite V5.1.3.

---

## 10. Verifica immutabilità V5.1.2

Hash §2.2 riconfermati dai test `ImmutableArtifactsTests` → **PASS**.

---

## 11. Verifica immutabilità report FAIL originale

SHA report FAIL: `{fail_sha}` — test dedicato **PASS**. Contenuto e verdetto FAIL **non** alterati.

---

## 12. Limiti residui e attività da autorizzare

| Residuo | Stato |
|---------|-------|
| Byte grezzi load del probe | non recuperabili |
| Framing mongosh esatto | non determinato |
| Package completo probe/meta_io/telemetry path-locked V5.1.3 | **non prodotto** (delta dimostrato = scrub) |
| Install `/tmp` V5.1.3 | **non autorizzato / non eseguito** |
| Nuovo probe operativo | **non autorizzato** |
| Scelta se quote-unwrap è sufficiente vs fix emissione | decisione Founder |

### Matrice conclusiva obbligatoria

| Requisito | Evidenza | Test | Verdetto |
|-----------|----------|------|----------|
| Diagnosi offline senza mongosh/probe | questo report; script synth | eseguiti | **PASS** |
| Root cause meccanismo class B | §4–5; firma 28/48 | synth + tele | **PASS** |
| Framing esatto byte-for-byte | mktemp assenti | — | **NON DETERMINATO** |
| Privacy scrub preservata | secret fixtures; no leak | T secret | **PASS** |
| Gate non allentato | PASS solo marker scrubbed | tele integ. | **PASS** |
| V5.1.2 immutato | hash §2.2 | ImmutableArtifacts | **PASS** |
| Report FAIL immutato | hash §2.1 | ImmutableArtifacts | **PASS** |
| Correzione V5.1.3 locale | scrub nuovo + suite | 16/16 exit 0 | **PASS (staging)** |
| Install / probe nuovo | — | — | **NON ESEGUITO** |

---

## 13. STOP

Nessuna installazione, nessun probe, nessun retry, nessun accesso MongoDB/Railway/Production/Toshiba/Auth B, nessun commit/push.

Attendo nuova decisione Founder.
"""
    REPORT.write_bytes(body.replace("\r\n", "\n").encode("utf-8"))
    print("WROTE", REPORT)
    print("SHA", sha(REPORT))
    print("FAIL_SHA", fail_sha)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
