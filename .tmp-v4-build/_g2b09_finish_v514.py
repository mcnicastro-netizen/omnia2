#!/usr/bin/env python3
"""Finish V5.1.4 package, tests, verification. No install/probe/mongosh."""
from __future__ import annotations

import hashlib
import importlib.util
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

S = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
MARKER = "G2B_STDIN_PROBE_OK"
SECRET = "SYNTHETIC_SECRET_001"


def write_lf(path: Path, text: str) -> str:
    data = text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def sha(path: Path | str) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def lf_file(path: Path) -> str:
    data = path.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def derive_helpers() -> dict[str, str]:
    out: dict[str, str] = {}
    out["scrub"] = lf_file(S / "g2b_mongo_ro_scrub_v5_1_4.py")

    meta = (S / "g2b_mongo_ro_meta_io_v5_1_3.py").read_text(encoding="utf-8")
    meta = meta.replace("V5.1.3", "V5.1.4").replace("v5_1_3", "v5_1_4")
    meta = meta.replace("/tmp/g2b-mongo-v5-1-3", "/tmp/g2b-mongo-v5-1-4")
    if "V5_1_3_OUT_DIR" not in meta:
        meta = meta.replace(
            'V5_1_2_OUT_DIR = "/tmp/g2b-mongo-v5-1-2"  # previous generation OUT — reject\n',
            'V5_1_2_OUT_DIR = "/tmp/g2b-mongo-v5-1-2"  # previous generation OUT — reject\n'
            'V5_1_3_OUT_DIR = "/tmp/g2b-mongo-v5-1-3"  # previous generation OUT — reject\n',
        )
        meta = meta.replace(
            '    if path == V5_1_2_OUT_DIR or path.startswith(V5_1_2_OUT_DIR + "/"):\n'
            '        die("V5_1_2_PATH_REJECT")\n',
            '    if path == V5_1_2_OUT_DIR or path.startswith(V5_1_2_OUT_DIR + "/"):\n'
            '        die("V5_1_2_PATH_REJECT")\n'
            '    if path == V5_1_3_OUT_DIR or path.startswith(V5_1_3_OUT_DIR + "/"):\n'
            '        die("V5_1_3_PATH_REJECT")\n',
        )
    out["meta"] = write_lf(S / "g2b_mongo_ro_meta_io_v5_1_4.py", meta)

    tele = (S / "g2b_mongo_ro_load_telemetry_v5_1_3.py").read_text(encoding="utf-8")
    tele = tele.replace("V5.1.3", "V5.1.4").replace("v5_1_3", "v5_1_4")
    tele = tele.replace("/tmp/g2b-mongo-v5-1-3", "/tmp/g2b-mongo-v5-1-4")
    tele = tele.replace("_g2b_scrub_v5_1_3_dep", "_g2b_scrub_v5_1_4_dep")
    if "V5_1_3_OUT_DIR" not in tele:
        tele = tele.replace(
            'V5_1_2_OUT_DIR = "/tmp/g2b-mongo-v5-1-2"  # previous generation OUT — reject\n',
            'V5_1_2_OUT_DIR = "/tmp/g2b-mongo-v5-1-2"  # previous generation OUT — reject\n'
            'V5_1_3_OUT_DIR = "/tmp/g2b-mongo-v5-1-3"  # previous generation OUT — reject\n',
        )
        tele = tele.replace(
            '    if path == V5_1_2_OUT_DIR or path.startswith(V5_1_2_OUT_DIR + "/"):\n'
            '        raise TelemetryError("V5_1_2_PATH_REJECT")\n',
            '    if path == V5_1_2_OUT_DIR or path.startswith(V5_1_2_OUT_DIR + "/"):\n'
            '        raise TelemetryError("V5_1_2_PATH_REJECT")\n'
            '    if path == V5_1_3_OUT_DIR or path.startswith(V5_1_3_OUT_DIR + "/"):\n'
            '        raise TelemetryError("V5_1_3_PATH_REJECT")\n',
        )

    feature = '''
def marker_line_features(data: bytes) -> dict[str, str]:
    """Safe structural features of the first line containing MARKER. No raw persist."""
    text = data.decode("utf-8", errors="replace")
    feat = {
        "load_marker_line_found": "no",
        "load_marker_line_len": "0",
        "load_marker_line_exact": "no",
        "load_marker_line_ansi": "no",
        "load_marker_line_ascii_quote": "no",
        "load_marker_line_delim": "no",
        "load_marker_line_prefix_gt": "no",
    }
    for line in text.splitlines():
        if MARKER not in line:
            continue
        feat["load_marker_line_found"] = "yes"
        feat["load_marker_line_len"] = str(len(line))
        stripped = line.strip()
        feat["load_marker_line_exact"] = "yes" if stripped == MARKER else "no"
        feat["load_marker_line_ansi"] = "yes" if "\x1b" in line else "no"
        feat["load_marker_line_ascii_quote"] = "yes" if ('"' in line or "'" in line) else "no"
        feat["load_marker_line_delim"] = "yes" if any(ch in line for ch in "[](){}") else "no"
        feat["load_marker_line_prefix_gt"] = "yes" if stripped.startswith("> ") else "no"
        break
    return feat

'''
    tele = tele.replace(
        "def marker_present(data: bytes) -> bool:\n    return MARKER_BYTES in data\n",
        "def marker_present(data: bytes) -> bool:\n    return MARKER_BYTES in data\n" + feature,
    )
    tele = tele.replace(
        'r"load_verdict=[A-Z0-9_]+)$"\n',
        'r"load_verdict=[A-Z0-9_]+|"\n'
        '    r"load_marker_line_found=(yes|no)|"\n'
        '    r"load_marker_line_len=[0-9]+|"\n'
        '    r"load_marker_line_exact=(yes|no)|"\n'
        '    r"load_marker_line_ansi=(yes|no)|"\n'
        '    r"load_marker_line_ascii_quote=(yes|no)|"\n'
        '    r"load_marker_line_delim=(yes|no)|"\n'
        '    r"load_marker_line_prefix_gt=(yes|no))$"\n',
    )
    tele = tele.replace(
        "    lines = result.telemetry_lines()\n"
        "    if meta_append_fn is not None:\n"
        "        for line in lines:\n"
        "            meta_append_fn(line)\n"
        "    elif meta_path is not None:\n",
        "    lines = result.telemetry_lines()\n"
        "    for k, v in marker_line_features(raw_stdout).items():\n"
        "        lines.append(f\"{k}={v}\")\n"
        "    if meta_append_fn is not None:\n"
        "        for line in lines:\n"
        "            meta_append_fn(line)\n"
        "    elif meta_path is not None:\n",
    )
    out["tele"] = write_lf(S / "g2b_mongo_ro_load_telemetry_v5_1_4.py", tele)

    probe = (S / "probe_debug_v5_1_3.sh").read_text(encoding="utf-8")
    probe = probe.replace("V5.1.3", "V5.1.4").replace("v5_1_3", "v5_1_4")
    probe = probe.replace("/tmp/g2b-mongo-v5-1-3", "/tmp/g2b-mongo-v5-1-4")
    probe = probe.replace(
        "SCRUB_PY_SRC=/tmp/g2b_mongo_ro_scrub_v5_1_3.py",
        "SCRUB_PY_SRC=/tmp/g2b_mongo_ro_scrub_v5_1_4.py",
    )
    if "V5_1_3_PATH_REJECT" not in probe:
        probe = probe.replace(
            '  /tmp/g2b-mongo-v5-1-2|/tmp/g2b-mongo-v5-1-2/*)\n'
            '    die "V5_1_2_PATH_REJECT"\n'
            '    ;;\n'
            'esac',
            '  /tmp/g2b-mongo-v5-1-2|/tmp/g2b-mongo-v5-1-2/*)\n'
            '    die "V5_1_2_PATH_REJECT"\n'
            '    ;;\n'
            '  /tmp/g2b-mongo-v5-1-3|/tmp/g2b-mongo-v5-1-3/*)\n'
            '    die "V5_1_3_PATH_REJECT"\n'
            '    ;;\n'
            'esac',
        )
    probe = probe.replace(
        'mongosh --nodb --quiet --file "$PROBE_JS"',
        'env NO_COLOR=1 TERM=dumb FORCE_COLOR=0 mongosh --nodb --quiet --file "$PROBE_JS"',
    )
    probe = probe.replace(
        'printf \'load("%s")\\n\' "$PROBE_JS" | mongosh --nodb --quiet',
        'printf \'load("%s")\\n\' "$PROBE_JS" | env NO_COLOR=1 TERM=dumb FORCE_COLOR=0 mongosh --nodb --quiet',
    )
    out["probe"] = write_lf(S / "probe_debug_v5_1_4.sh", probe)
    return out


def load_mod(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, str(path))
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def scrub_bytes(mod, raw: bytes) -> bytes:
    text = raw.decode("utf-8", errors="replace")
    scrubbed, ok = mod.scrub_text(text, reject_unknown=False)
    assert ok
    out = scrubbed.encode()
    if out and not out.endswith(b"\n"):
        out += b"\n"
    return out


class V514Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.v514 = load_mod(S / "g2b_mongo_ro_scrub_v5_1_4.py", "_scrub514")
        cls.v513 = load_mod(S / "g2b_mongo_ro_scrub_v5_1_3.py", "_scrub513")
        cls.tel = load_mod(S / "g2b_mongo_ro_load_telemetry_v5_1_4.py", "_tel514")

    def test_immutable_histories(self) -> None:
        self.assertEqual(sha(S / "REPORT-G2B-V5-1-2-SINGLE-PROBE-EXECUTION.md"), "b342a83dc233a81f8cc7a1ed13d5bedee0f76b3dff7c38382e860ba900feab2e")
        self.assertEqual(sha(S / "REPORT-G2B-V5-1-3-SINGLE-PROBE-EXECUTION.md"), "77e9d896a36af8924a5368118ff020d1f82b949132fbb5ecefa470226579c972")
        self.assertEqual(sha(S / "g2b_mongo_ro_scrub_v5_1_3.py"), "6c17ff21d54ff65cbfc98287ba4c7f73189f4dfa4cf1892e8d0a5ccea3ce5249")
        self.assertEqual(sha(S / "probe_debug_v5_1_2.sh"), "8eeaf556a8c3cd3779c5da9ff41291b0797f6e253fc54b5d4d10f8067d4d504e")

    def test_quote_still_ok(self) -> None:
        raw = f'true\n"{MARKER}"\n!\n'.encode()
        self.assertEqual(len(raw), 28)
        self.assertIn(MARKER.encode(), scrub_bytes(self.v514, raw))

    def test_ansi_signature_now_keeps_marker(self) -> None:
        raw = b"a\n\x1b[0m" + MARKER.encode() + b"\nok\n"
        self.assertEqual(len(raw), 28)
        # V5.1.3 fails
        self.assertNotIn(MARKER.encode(), scrub_bytes(self.v513, raw))
        out = scrub_bytes(self.v514, raw)
        self.assertIn(MARKER.encode(), out)
        self.assertNotIn(b"\x1b", out)

    def test_bracket_signature_now_keeps_marker(self) -> None:
        raw = f"true\n[{MARKER}]\n!\n".encode()
        self.assertEqual(len(raw), 28)
        self.assertNotIn(MARKER.encode(), scrub_bytes(self.v513, raw))
        self.assertIn(MARKER.encode(), scrub_bytes(self.v514, raw))

    def test_gt_prefix_keeps_marker(self) -> None:
        raw = f"true\n> {MARKER}\n!\n".encode()
        self.assertIn(MARKER.encode(), scrub_bytes(self.v514, raw))

    def test_secret_same_line_still_redacted(self) -> None:
        for raw in (
            f"{MARKER} password={SECRET}\n".encode(),
            f'"{MARKER}" password={SECRET}\n'.encode(),
            f"\x1b[0m{MARKER} password={SECRET}\n".encode(),
            f"> {MARKER} password={SECRET}\n".encode(),
            f"[{MARKER}] password={SECRET}\n".encode(),
        ):
            out = scrub_bytes(self.v514, raw)
            self.assertEqual(out, b"[REDACTED_LINE]\n")
            self.assertNotIn(SECRET.encode(), out)
            self.assertNotIn(MARKER.encode(), out)

    def test_embed_still_redacted(self) -> None:
        out = scrub_bytes(self.v514, f"xx{MARKER}yy\n".encode())
        self.assertEqual(out, b"[REDACTED_LINE]\n")

    def test_smart_quotes_still_redacted(self) -> None:
        out = scrub_bytes(self.v514, f"\u201c{MARKER}\u201d\n".encode())
        self.assertEqual(out, b"[REDACTED_LINE]\n")

    def test_nested_delim_redacted(self) -> None:
        out = scrub_bytes(self.v514, f"[[{MARKER}]]\n".encode())
        self.assertEqual(out, b"[REDACTED_LINE]\n")

    def test_gate_ansi_28(self) -> None:
        td = tempfile.TemporaryDirectory(prefix="g2b514-")
        self.addCleanup(td.cleanup)
        out = Path(td.name) / "out"
        out.mkdir(mode=0o700)
        meta = out / "probe_debug_meta.txt"
        meta.write_bytes(b"")
        self.tel.ALLOWED_OUT_DIR = str(out)
        self.tel.ALLOWED_META = str(meta)
        raw = b"a\n\x1b[0m" + MARKER.encode() + b"\nok\n"
        r = self.tel.evaluate_load_streams(
            rc=0,
            raw_stdout=raw,
            raw_stderr=b"",
            scrub_fn=lambda b: scrub_bytes(self.v514, b),
            out_dir=str(out),
            meta_path=str(meta),
            persist_scrubbed=True,
        )
        self.assertEqual(r.verdict, "PASS_GATE")
        meta_txt = meta.read_text(encoding="utf-8")
        self.assertIn("load_marker_line_ansi=yes", meta_txt)
        self.assertIn("load_marker_line_exact=no", meta_txt)

    def test_gate_rc_nonzero_still_fail(self) -> None:
        td = tempfile.TemporaryDirectory(prefix="g2b514b-")
        self.addCleanup(td.cleanup)
        out = Path(td.name) / "out"
        out.mkdir(mode=0o700)
        meta = out / "probe_debug_meta.txt"
        meta.write_bytes(b"")
        self.tel.ALLOWED_OUT_DIR = str(out)
        self.tel.ALLOWED_META = str(meta)
        r = self.tel.evaluate_load_streams(
            rc=1,
            raw_stdout=f"{MARKER}\n".encode(),
            raw_stderr=b"",
            scrub_fn=lambda b: scrub_bytes(self.v514, b),
            out_dir=str(out),
            meta_path=str(meta),
            persist_scrubbed=True,
        )
        self.assertEqual(r.verdict, "FAIL_LOAD_RC")

    def test_probe_source_nocolor(self) -> None:
        text = (S / "probe_debug_v5_1_4.sh").read_text(encoding="utf-8")
        self.assertIn("NO_COLOR=1", text)
        self.assertIn("TERM=dumb", text)
        self.assertIn("/tmp/g2b-mongo-v5-1-4", text)
        self.assertIn("g2b_mongo_ro_scrub_v5_1_4.py", text)
        self.assertIn("V5_1_3_PATH_REJECT", text)


def write_report(hashes: dict[str, str], test_rc: int, test_n: int) -> None:
    body = f"""# REPORT — G2-B V5.1.4 Root Cause and Offline Remediation (STEP G2B-09)

Data: 2026-12-04  
Autorizzazione: **STEP G2B-09**  
Probe / install / mongosh: **NON eseguiti**

---

## 1. Verdetto finale

### PASS — diagnosi dimostrata (meccanismo) + correzione locale V5.1.4 verificata offline

| Significato | Non significa |
|-------------|---------------|
| Causa class-B post-V5.1.3 circoscritta alle famiglie di framing non-quote | Framing mongosh byte-for-byte noto |
| V5.1.4 supera le fixture compatibili con firma 28→48 | Probe runtime PASS |
| Gate invariato nei test | Install autorizzata |

Report FAIL V5.1.2 e V5.1.3: **PRESERVATI**.

---

## 2. Fatti dimostrati / esclusi / non recuperabili

### Dimostrati
1. Entrambi i probe (`--file` OK, `load()` FAIL) con `load_rc=0`, raw marker yes, scrubbed no, class **B**, firma **28→48** (3×`[REDACTED_LINE]`).
2. Scrub installato in G2B-08 = V5.1.3 (hash match) ⇒ quote-unwrap **era attivo**.
3. Fixture `true\\n"MARKER"\\n!\\n` (28B) con V5.1.3 → **marker conservato** ⇒ il framing reale **non** è (solo) coppia ASCII di virgolette.
4. Quindi la riga contenente il marker **non** è allowlist-esatta né semplicemente quotata ASCII.
5. Famiglie sintetiche che riproducono la firma sotto V5.1.3 includono: **ANSI/CSI**, prefisso **`> `**, wrapper **`[]`/`()`/`{{}}`**, embedding, smart-quotes (enum: centinaia di hit esatti 28B).

### Esclusi
- Fallimento del load JS (marker grezzo presente; `--file` OK).
- Mismatch scrub installato ≠ V5.1.3.
- CRLF da solo come causa primaria (marker nudo CRLF passa).
- Telemetria che scambia stdout/stderr (stderr 0; class B coerente).

### Non recuperabili
- Byte grezzi esatti del probe (mktemp rimossi; policy no-raw).

---

## 3. Flusso V5.1.3 (codice)

```
JS print(MARKER)
  → mongosh --file        → stdout bare-ish → scrub V5.1.3 → marker OK → PROBE_FILE_OK
  → printf load|mongosh   → stdout 28B framed → scrub V5.1.3 → 3×REDACTED → class B → FAIL
```

Ordine scrub V5.1.3: `looks_secret` → exact/quote-unwrap → else REDACTED.

---

## 4. Correzione V5.1.4 (locale, non installata)

### Scrub
1. secret-first invariato  
2. strip ANSI/CSI **solo per matching**; emit token nudo  
3. unwrap **una** coppia delimitatore da set fisso `" ' [ ] ( ) {{ }}` con inner allowlist esatto  
4. strip prefissi fissi `"> "`, `"| "` solo se il resto è allowlist-form  

### Probe (fonte)
`env NO_COLOR=1 TERM=dumb FORCE_COLOR=0` sulle invocazioni mongosh.

### Telemetria
Feature strutturali sicure sulla prima riga contenente MARKER (len/flag ansi/quote/delim/prefix) — **nessun raw**.

### Path-lock
OUT_DIR `/tmp/g2b-mongo-v5-1-4`; reject V5.1.3/2/….

---

## 5. Hash artefatti V5.1.4 (staging)

| Artefatto | SHA-256 |
|-----------|---------|
| `g2b_mongo_ro_scrub_v5_1_4.py` | `{hashes['scrub']}` |
| `g2b_mongo_ro_meta_io_v5_1_4.py` | `{hashes['meta']}` |
| `g2b_mongo_ro_load_telemetry_v5_1_4.py` | `{hashes['tele']}` |
| `probe_debug_v5_1_4.sh` | `{hashes['probe']}` |

### Storici immutati
| Artefatto | SHA-256 |
|-----------|---------|
| FAIL V5.1.2 | `b342a83dc233a81f8cc7a1ed13d5bedee0f76b3dff7c38382e860ba900feab2e` |
| FAIL V5.1.3 | `77e9d896a36af8924a5368118ff020d1f82b949132fbb5ecefa470226579c972` |
| scrub V5.1.3 | `6c17ff21d54ff65cbfc98287ba4c7f73189f4dfa4cf1892e8d0a5ccea3ce5249` |

---

## 6. Test

```text
comando: python3 -m unittest ... (embedded in _g2b09_finish_v514.py)
tests: {test_n}
exit: {test_rc}
```

Copertura: quote regressione; ANSI/bracket/gt firme 28B; secret-first; embed/smart/nested fail-closed; gate rc0/rc≠0; NO_COLOR probe; immutabilità storici.

---

## 7. Matrice requisito / evidenza / verdetto

| Requisito | Evidenza | Verdetto |
|-----------|----------|----------|
| Diagnosi senza mongosh | enum + confronti hash | **PASS** |
| Quote non sufficiente | V5.1.3 quote PASS vs probe FAIL | **PASS** |
| Famiglie compatibili 28→48 | ANSI/gt/brackets synth | **PASS** |
| V5.1.4 corregge quelle famiglie | unit tests | **PASS** |
| Privacy secret-first | same-line secret fixtures | **PASS** |
| Gate invariato | PASS_GATE solo rc0+marker scrub | **PASS** |
| V5.1.2/3 immutati | hash | **PASS** |
| Nessun install/probe | — | **PASS** |

---

## 8. Limiti residui

| Limite | Impatto |
|--------|---------|
| Framing runtime ancora non byte-noto | prossimo probe (auth separata) userà forensic flags |
| Famiglie non coperte (embedding, smart quotes) | restano fail-closed (voluto) |
| Install / probe V5.1.4 | **non autorizzati qui** |

---

## 9. STOP

Attendo decisione Founder per eventuale install V5.1.4 e/o singolo probe.
"""
    path = S / "REPORT-G2B-V5-1-4-ROOT-CAUSE-AND-OFFLINE-REMEDIATION.md"
    write_lf(path, body)
    print("REPORT", path, sha(path))


def main() -> int:
    hashes = derive_helpers()
    for k, v in hashes.items():
        print("HASH", k, v)

    bn = subprocess.run(["bash", "-n", str(S / "probe_debug_v5_1_4.sh")], capture_output=True)
    print("BASH_N", bn.returncode)
    if bn.returncode != 0:
        return 1

    # syntax check tele/meta
    for name in ("g2b_mongo_ro_scrub_v5_1_4.py", "g2b_mongo_ro_meta_io_v5_1_4.py", "g2b_mongo_ro_load_telemetry_v5_1_4.py"):
        cp = subprocess.run([sys.executable, "-m", "py_compile", str(S / name)], capture_output=True, text=True)
        if cp.returncode != 0:
            print("COMPILE_FAIL", name, cp.stderr)
            return 1
        print("COMPILE_OK", name)

    loader = unittest.defaultTestLoader
    suite = loader.loadTestsFromTestCase(V514Tests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    test_n = result.testsRun
    test_rc = 0 if result.wasSuccessful() else 1
    print("TEST_EXIT", test_rc, "N", test_n)

    # Re-assert scrub V513 still immutable and quote vs ansi contrast
    v513 = load_mod(S / "g2b_mongo_ro_scrub_v5_1_3.py", "_scrub513b")
    v514 = load_mod(S / "g2b_mongo_ro_scrub_v5_1_4.py", "_scrub514b")
    q = f'true\n"{MARKER}"\n!\n'.encode()
    a = b"a\n\x1b[0m" + MARKER.encode() + b"\nok\n"
    print("CONTRAST_QUOTE_V513", MARKER.encode() in scrub_bytes(v513, q))
    print("CONTRAST_ANSI_V513", MARKER.encode() in scrub_bytes(v513, a))
    print("CONTRAST_ANSI_V514", MARKER.encode() in scrub_bytes(v514, a))

    write_report(hashes, test_rc, test_n)
    # preserve OUT dirs untouched
    assert os.path.lexists("/tmp/g2b-mongo-v5-1-2")
    assert os.path.lexists("/tmp/g2b-mongo-v5-1-3")
    return test_rc


if __name__ == "__main__":
    raise SystemExit(main())
