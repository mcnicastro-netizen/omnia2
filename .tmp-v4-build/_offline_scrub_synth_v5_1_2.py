#!/usr/bin/env python3
"""Offline synthetic reproduction of V5.1.2 scrub/class-B defect.

No mongosh, no probe, no network. Uses scrub_text API only.
"""
from __future__ import annotations

import hashlib
import importlib.util
import os
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
MARKER = "G2B_STDIN_PROBE_OK"
SECRET = "SYNTHETIC_SECRET_001"


def load_scrub(path: Path):
    spec = importlib.util.spec_from_file_location("_scrub_under_test", str(path))
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@dataclass
class Case:
    name: str
    raw: bytes
    stream: str  # stdout|stderr


def scrub_bytes(mod, raw: bytes) -> tuple[bytes, bool]:
    text = raw.decode("utf-8", errors="replace")
    scrubbed, ok = mod.scrub_text(text, reject_unknown=False)
    out = scrubbed.encode("utf-8")
    if out and not out.endswith(b"\n"):
        out += b"\n"
    return out, ok


def classify(raw_out: bytes, scrub_out: bytes, raw_err: bytes = b"", scrub_err: bytes = b"") -> str:
    m_raw_out = MARKER.encode() in raw_out
    m_raw_err = MARKER.encode() in raw_err
    m_out = MARKER.encode() in scrub_out
    m_err = MARKER.encode() in scrub_err
    if m_out:
        return "OK"
    if (m_err or m_raw_err) and not m_out:
        return "C"
    if m_raw_out and not m_out:
        return "B"
    if not m_raw_out and not m_out:
        return "A"
    return "OTHER"


def gate(rc: int, scrub_out: bytes) -> str:
    if rc != 0:
        return "FAIL_LOAD_RC"
    if MARKER.encode() in scrub_out:
        return "PASS_GATE"
    return "FAIL_LOAD_MARKER"


def privacy_leak(scrubbed: bytes) -> bool:
    return SECRET.encode() in scrubbed or b"mongodb://" in scrubbed.lower()


def build_cases() -> list[Case]:
    m = MARKER
    cases = [
        Case("01_marker_alone_lf", f"{m}\n".encode(), "stdout"),
        Case("02_marker_innocuous_surround", f"safe line\n{m}\nsafe line\n".encode(), "stdout"),
        Case("03_marker_adjacent_secret_lines", f"{SECRET}\n{m}\n{SECRET}\n".encode(), "stdout"),
        Case("04_marker_same_line_secret", f"{m} password={SECRET}\n".encode(), "stdout"),
        Case("05_marker_crlf", f"{m}\r\n".encode(), "stdout"),
        Case("06_marker_lf", f"{m}\n".encode(), "stdout"),
        Case("07_marker_spaces_tabs", f"  \t{m}\t  \n".encode(), "stdout"),
        Case("08a_marker_double_quoted", f'"{m}"\n'.encode(), "stdout"),
        Case("08b_marker_single_quoted", f"'{m}'\n".encode(), "stdout"),
        Case("08c_marker_prefix_prompt", f"> {m}\n".encode(), "stdout"),
        Case("08d_marker_js_result_true", f"{m}\ntrue\n".encode(), "stdout"),
        Case("08e_marker_load_true_triple", f"true\n{m}\ntrue\n".encode(), "stdout"),
        Case("08f_quoted_marker_with_true", f'true\n"{m}"\n'.encode(), "stdout"),
        Case("08g_three_noise_with_embedded", f"aa\nxx{m}yy\nbb\n".encode(), "stdout"),
        Case("09_marker_absent", b"safe line\nother\n", "stdout"),
        Case("10_marker_duplicated", f"{m}\n{m}\n".encode(), "stdout"),
        Case("11_marker_on_stderr", f"{m}\n".encode(), "stderr"),
        Case("12a_empty_line", b"\n", "stdout"),
        Case("12b_empty_output", b"", "stdout"),
        # Byte-budget probes matching observed load_raw_stdout_bytes=28
        Case("28_quoted_marker_only", f'"{m}"\n'.encode(), "stdout"),  # 21
        Case("28_true_quoted_marker", f'true\n"{m}"\n'.encode(), "stdout"),  # 5+21=26
        Case("28_true_quoted_marker_nl", f'true\n"{m}"\n\n'.encode(), "stdout"),  # 27
        Case("28_ok_quoted_true", f'ok\n"{m}"\ntrue\n'.encode(), "stdout"),  # 3+21+5=29
        Case("28_a_quoted_b", f'a\n"{m}"\nb\n'.encode(), "stdout"),  # 2+21+2=25
        Case("28_exact_budget_v1", f'x\n"{m}"\nyy\n'.encode(), "stdout"),  # 2+21+3=26
        Case("28_exact_budget_v2", f'xx\n"{m}"\nyy\n'.encode(), "stdout"),  # 3+21+3=27
        Case("28_exact_budget_v3", f'xx\n"{m}"\nyyy\n'.encode(), "stdout"),  # 3+21+4=28 EXACT
        Case("28_exact_budget_v4", f'true\n"{m}"\n!\n'.encode(), "stdout"),  # 5+21+2=28 EXACT
        Case("28_exact_bare_plus", f"{m}\ntrue\n??\n".encode(), "stdout"),  # 19+5+3=27
        Case("28_exact_bare_plus2", f"{m}\ntrue\n???\n".encode(), "stdout"),  # 19+5+4=28 EXACT
        Case("28_ansi_prefix", f"\x1b[0m{m}\n".encode(), "stdout"),
        Case("28_crlf_three", f"a\r\n{m}\r\nb\r\n".encode(), "stdout"),
    ]
    return cases


def find_exact_28_class_b(mod) -> list[str]:
    """Enumerate small alphabets for 3-line payloads of exact 28 bytes → class B + 3 redacts."""
    hits: list[str] = []
    # Focused candidates around quoted marker framing
    candidates = [
        f'true\n"{MARKER}"\n!\n',
        f'xx\n"{MARKER}"\nyyy\n',
        f'{MARKER}\ntrue\n???\n',
        f'>\n"{MARKER}"\ntrue\n',
        f'1\n"{MARKER}"\ntrue\n',
        f'true\n{MARKER}\ntrue\n',  # bare marker should NOT be class B
        f'"{MARKER}"\ntrue\nx\n',
        f"undefined\n{MARKER}\n",
        f"{MARKER}\r\ntrue\r\n",
        "\x1b[0m" + MARKER + "\ntrue\n",
    ]
    for text in candidates:
        raw = text.encode()
        scrubbed, ok = scrub_bytes(mod, raw)
        cls = classify(raw, scrubbed)
        n_red = scrubbed.decode().count("[REDACTED_LINE]")
        hits.append(
            f"len={len(raw)} class={cls} redacts={n_red} ok={ok} "
            f"marker_scrub={MARKER.encode() in scrubbed} repr={raw!r}"
        )
    return hits


def main() -> int:
    scrub_tmp = Path("/tmp/g2b_mongo_ro_scrub_v4.py")
    scrub_stg = STAGING / "g2b_mongo_ro_scrub_v4.py"
    print("SCRUB_TMP", sha256(scrub_tmp), scrub_tmp.stat().st_size)
    print("SCRUB_STG", sha256(scrub_stg), scrub_stg.stat().st_size)

    mod = load_scrub(scrub_tmp)  # same as probe staged source

    print("=== EXACT28_CANDIDATES ===")
    for line in find_exact_28_class_b(mod):
        print(line)

    print("=== MATRIX ===")
    rows = []
    for case in build_cases():
        raw_out = case.raw if case.stream == "stdout" else b""
        raw_err = case.raw if case.stream == "stderr" else b""
        scrub_out, ok_out = scrub_bytes(mod, raw_out)
        scrub_err, ok_err = scrub_bytes(mod, raw_err)
        cls = classify(raw_out, scrub_out, raw_err, scrub_err)
        g = gate(0, scrub_out)
        leak = privacy_leak(scrub_out) or privacy_leak(scrub_err)
        marker_raw = MARKER.encode() in case.raw
        marker_scrub = MARKER.encode() in (scrub_out if case.stream == "stdout" else scrub_err)
        row = {
            "name": case.name,
            "raw_len": len(case.raw),
            "stream": case.stream,
            "scrub_ok": ok_out and ok_err,
            "scrub_repr": (scrub_out if case.stream == "stdout" else scrub_err).decode("utf-8", "replace"),
            "marker_raw": marker_raw,
            "marker_scrub": marker_scrub,
            "class": cls,
            "gate": g,
            "privacy_leak": leak,
        }
        rows.append(row)
        print(
            f"{case.name}|len={len(case.raw)}|raw_m={marker_raw}|scrub_m={marker_scrub}|"
            f"class={cls}|gate={g}|leak={leak}|scrub={row['scrub_repr']!r}"
        )

    # Telemetry path integration without OUT_DIR operational writes:
    # use tempfile monkeypatch via import of telemetry
    sys.path.insert(0, str(STAGING))
    import g2b_mongo_ro_load_telemetry_v5_1_2 as tel

    def make_scrub_fn(m):
        def _fn(raw: bytes) -> bytes:
            out, ok = scrub_bytes(m, raw)
            if not ok:
                raise tel.TelemetryError("SCRUB_REJECT")
            return out

        return _fn

    scrub_fn = make_scrub_fn(mod)

    print("=== TELEMETRY_SYNTH ===")
    with tempfile.TemporaryDirectory(prefix="g2b-synth-") as td:
        out = Path(td) / "out"
        out.mkdir(mode=0o700)
        meta_path = out / "probe_debug_meta.txt"
        meta_path.write_bytes(b"")
        tel.ALLOWED_OUT_DIR = str(out)
        tel.ALLOWED_META = str(meta_path)
        # class B fixture matching quoted marker + noise totaling 28
        raw = f'true\n"{MARKER}"\n!\n'.encode()
        assert len(raw) == 28, len(raw)
        r = tel.evaluate_load_streams(
            rc=0,
            raw_stdout=raw,
            raw_stderr=b"",
            scrub_fn=scrub_fn,
            out_dir=str(out),
            meta_path=str(meta_path),
            persist_scrubbed=True,
        )
        print("tele_verdict", r.verdict)
        print("tele_class", r.root_cause_class)
        print("tele_marker_raw", r.load_marker_raw_stdout)
        print("tele_marker_out", r.load_marker_stdout)
        print("tele_scrub_bytes", r.load_stdout_scrubbed_bytes)
        print("tele_raw_bytes", r.load_raw_stdout_bytes)
        scrub_file = (out / "load_stdout.scrub").read_text(encoding="utf-8")
        print("tele_scrub_file", repr(scrub_file))
        assert r.root_cause_class == "B"
        assert r.verdict == "FAIL_LOAD_MARKER"
        assert r.load_raw_stdout_bytes == 28
        assert r.load_stdout_scrubbed_bytes == 48
        assert scrub_file == "[REDACTED_LINE]\n[REDACTED_LINE]\n[REDACTED_LINE]\n"
        print("REPRO_MATCH_PROBE_META_SIGNATURE=YES")

    # Bare marker must PASS
    with tempfile.TemporaryDirectory(prefix="g2b-synth-pass-") as td:
        out = Path(td) / "out"
        out.mkdir(mode=0o700)
        meta_path = out / "probe_debug_meta.txt"
        meta_path.write_bytes(b"")
        tel.ALLOWED_OUT_DIR = str(out)
        tel.ALLOWED_META = str(meta_path)
        raw = f"{MARKER}\n".encode()
        r = tel.evaluate_load_streams(
            rc=0,
            raw_stdout=raw,
            raw_stderr=b"",
            scrub_fn=scrub_fn,
            out_dir=str(out),
            meta_path=str(meta_path),
            persist_scrubbed=True,
        )
        print("bare_verdict", r.verdict, r.root_cause_class)
        assert r.verdict == "PASS_GATE"
        assert r.root_cause_class == "OK"

    # Same-line secret must NOT leak and must FAIL gate
    with tempfile.TemporaryDirectory(prefix="g2b-synth-sec-") as td:
        out = Path(td) / "out"
        out.mkdir(mode=0o700)
        meta_path = out / "probe_debug_meta.txt"
        meta_path.write_bytes(b"")
        tel.ALLOWED_OUT_DIR = str(out)
        tel.ALLOWED_META = str(meta_path)
        raw = f"{MARKER} password={SECRET}\n".encode()
        r = tel.evaluate_load_streams(
            rc=0,
            raw_stdout=raw,
            raw_stderr=b"",
            scrub_fn=scrub_fn,
            out_dir=str(out),
            meta_path=str(meta_path),
            persist_scrubbed=True,
        )
        scrub_file = (out / "load_stdout.scrub").read_bytes()
        print("secret_verdict", r.verdict, r.root_cause_class, scrub_file)
        assert SECRET.encode() not in scrub_file
        assert r.verdict == "FAIL_LOAD_MARKER"
        assert r.root_cause_class == "B"

    print("SYNTH_ALL_ASSERTIONS_PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
