#!/usr/bin/env python3
"""Static non-invasive checks for V4 install / probe / meta_io sources.

LAYER A — TEXTUAL: presence / absence of strings in whole-file text.
LAYER B — STRUCTURAL: relations inside extracted function bodies / flag+open pairing.
LAYER C — INFO / NOT PROVEN: documented limits; NEVER counted as PASS or verified.

Does NOT execute helpers, runner, or suite.
Does NOT write, create, modify, or delete any file (stdout only).
Does NOT prove runtime filesystem semantics.
"""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

ROOT = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")

# (layer, name, evidence, verdict)  verdict in {PASS, FAIL, INFO}
results: list[tuple[str, str, str, str]] = []


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def record(layer: str, name: str, ok: bool | None, evidence: str) -> None:
    """ok True->PASS, False->FAIL, None->INFO (not a verification)."""
    if ok is None:
        verdict = "INFO"
    elif ok:
        verdict = "PASS"
    else:
        verdict = "FAIL"
    results.append((layer, name, evidence, verdict))


def extract_function(src: str, func_name: str) -> str | None:
    """Extract a top-level `def func_name(...):` body until next top-level def/class."""
    pat = re.compile(
        rf"^def {re.escape(func_name)}\s*\(.*?\):\n(.*?)(?=^def |^class |\Z)",
        re.M | re.S,
    )
    m = pat.search(src)
    if not m:
        return None
    return m.group(0)


def open_call_uses_flags(func_body: str, required_flags: list[str]) -> bool:
    """
    True iff there is an os.open(...) whose argument expression mentions each required flag.
    Avoids whole-file presence: flags must appear in the same open call region.
    """
    for m in re.finditer(r"os\.open\s*\((.*?)\)", func_body, re.S):
        args = m.group(1)
        if all(flag in args for flag in required_flags):
            return True
    # Also accept flags assembled into a variable used by os.open in the same function
    # Pattern: flags = ... O_APPEND ... O_NOFOLLOW ... ; os.open(..., flags)
    if "os.open" in func_body:
        # Find assignments to flags / sflags / dflags near opens
        for var in ("flags", "sflags", "dflags"):
            assign_hits = list(
                re.finditer(rf"{var}\s*=\s*([^\n]+(?:\n\s+[^\n]+)*)", func_body)
            )
            open_hits = list(re.finditer(rf"os\.open\s*\([^)]*{var}", func_body))
            for oh in open_hits:
                # use the last assignment before this open
                prior = [a for a in assign_hits if a.start() < oh.start()]
                if not prior:
                    continue
                expr = prior[-1].group(0)
                # include following lines that continue with |= 
                start = prior[-1].start()
                chunk = func_body[start : oh.start()]
                if all(flag in chunk for flag in required_flags):
                    return True
    return False


def main() -> int:
    install = ROOT / "install_lf.py"
    probe = ROOT / "probe_debug.sh"
    scrub = ROOT / "g2b_mongo_ro_scrub_v4.py"
    js = ROOT / "g2b_mongo_ro_stdin_probe_v4.js"
    meta_io = ROOT / "g2b_mongo_ro_meta_io_v4.py"

    missing = [p.name for p in (install, probe, scrub, js, meta_io) if not p.is_file()]
    if missing:
        record("A", "required_files_present", False, f"missing={missing}")
        _emit_summary()
        return 1
    record("A", "required_files_present", True, "install,probe,scrub,js,meta_io present")

    it = install.read_text(encoding="utf-8")
    pt = probe.read_text(encoding="utf-8")
    st = scrub.read_text(encoding="utf-8")
    jt = js.read_text(encoding="utf-8")
    mt = meta_io.read_text(encoding="utf-8")

    # ========== INSTALL ==========
    record(
        "A",
        "install_no_overwrite_strings",
        "TARGET_CONFLICT" in it and "ALREADY_INSTALLED" in it,
        "TARGET_CONFLICT + ALREADY_INSTALLED in install_lf.py",
    )
    record(
        "A",
        "install_allowlist_includes_meta_io",
        "ALLOWED_NAMES" in it and "g2b_mongo_ro_meta_io_v4.py" in it,
        "meta_io name inside install allowlist region expected",
    )
    # Structural: meta_io appears inside ALLOWED_NAMES tuple
    allow_m = re.search(r"ALLOWED_NAMES\s*=\s*\((.*?)\)", it, re.S)
    record(
        "B",
        "install_allowlist_tuple_contains_meta_io",
        bool(allow_m and "g2b_mongo_ro_meta_io_v4.py" in allow_m.group(1)),
        "name inside ALLOWED_NAMES=(...)",
    )
    record("A", "install_dst_tmp", 'DST_DIR = Path("/tmp")' in it, "DST_DIR=/tmp")
    record("A", "install_partial_note", "NOTE_PARTIAL_WRITE_RISK" in it, "partial write note present")

    write_all_body = extract_function(it, "write_all")
    record(
        "B",
        "install_write_all_loop",
        bool(
            write_all_body
            and "os.write" in write_all_body
            and "offset" in write_all_body
            and ("TARGET_WRITE_SHORT" in write_all_body or "WRITE_SHORT" in write_all_body or "n == 0" in write_all_body or "n <= 0" in write_all_body)
            and "while" in write_all_body
        ),
        "write_all contains while + os.write + short-write handling",
    )

    read_sec = extract_function(it, "read_source_secure")
    record(
        "B",
        "install_read_source_secure",
        bool(
            read_sec
            and open_call_uses_flags(read_sec, ["O_RDONLY"])
            and "O_NOFOLLOW" in read_sec
            and "fstat" in read_sec
            and "SRC_IDENTITY_CHANGED" in read_sec
            and "os.read" in read_sec
        ),
        "read_source_secure: open O_RDONLY(+NOFOLLOW), fstat, identity, os.read",
    )
    # O_NOFOLLOW must be on the open path in read_source_secure
    record(
        "B",
        "install_read_open_nofollow",
        bool(read_sec and open_call_uses_flags(read_sec, ["O_RDONLY"]) and (
            open_call_uses_flags(read_sec, ["O_NOFOLLOW"])
            or ("O_NOFOLLOW" in read_sec and "flags |=" in read_sec and "os.open" in read_sec)
        )),
        "O_NOFOLLOW applied to source open flags in read_source_secure",
    )

    excl_body = extract_function(it, "open_excl_write")
    record(
        "B",
        "install_open_excl_nofollow",
        bool(
            excl_body
            and open_call_uses_flags(excl_body, ["O_CREAT", "O_EXCL"])
            and "O_NOFOLLOW" in excl_body
            and "write_all" in excl_body
        ),
        "open_excl_write: O_CREAT|O_EXCL (+NOFOLLOW) and write_all",
    )
    record("A", "install_no_src_read_bytes", "src.read_bytes()" not in it, "no Path.read_bytes on src")
    record(
        "A",
        "install_no_network_imports",
        not re.search(r"\b(socket|urllib|requests|httpx|subprocess|os\.system|railway)\b", it),
        "no network/subprocess imports in install",
    )

    # ========== META_IO ==========
    record(
        "B",
        "meta_require_flags_fail_closed",
        bool(
            extract_function(mt, "require_flags")
            and "NO_ONOFOLLOW" in extract_function(mt, "require_flags")  # type: ignore
            and "NO_OCLOEXEC" in extract_function(mt, "require_flags")  # type: ignore
        ),
        "require_flags STOPs if O_NOFOLLOW/O_CLOEXEC missing",
    )

    append_body = extract_function(mt, "cmd_append")
    # Critical fix: O_APPEND and O_NOFOLLOW must both appear on the open path inside cmd_append
    record(
        "B",
        "meta_append_open_append_and_nofollow",
        bool(
            append_body
            and open_call_uses_flags(append_body, ["O_APPEND", "O_NOFOLLOW"])
            and "fstat" in append_body
            and "write_all" in append_body
        ),
        "cmd_append os.open uses O_APPEND and O_NOFOLLOW together; fstat+write_all",
    )
    # Explicit negative: presence of O_NOFOLLOW only outside cmd_append is insufficient
    record(
        "B",
        "meta_append_not_just_file_level_nofollow",
        bool(
            append_body
            and "O_NOFOLLOW" in append_body
            and open_call_uses_flags(append_body, ["O_NOFOLLOW"])
        ),
        "O_NOFOLLOW inside cmd_append open path, not merely elsewhere in file",
    )

    init_meta = extract_function(mt, "cmd_init_meta")
    record(
        "B",
        "meta_init_meta_excl_nofollow",
        bool(
            init_meta
            and open_call_uses_flags(init_meta, ["O_CREAT", "O_EXCL", "O_NOFOLLOW"])
        ),
        "cmd_init_meta open uses O_CREAT|O_EXCL|O_NOFOLLOW",
    )
    init_dir = extract_function(mt, "cmd_init_dir")
    record(
        "B",
        "meta_init_dir_exclusive",
        bool(
            init_dir
            and "os.mkdir" in init_dir
            and "META_DIR_EXISTS" in init_dir
            and "0o700" in init_dir
        ),
        "cmd_init_dir: mkdir 0700 + EXISTS stop",
    )
    stage = extract_function(mt, "cmd_stage_dep")
    record(
        "B",
        "meta_stage_dep_secure",
        bool(
            stage
            and open_call_uses_flags(stage, ["O_RDONLY", "O_NOFOLLOW"])
            and open_call_uses_flags(stage, ["O_CREAT", "O_EXCL", "O_NOFOLLOW"])
            and "DEP_SRC_IDENTITY_CHANGED" in stage
        ),
        "stage-dep: src O_RDONLY|NOFOLLOW + dst O_CREAT|EXCL|NOFOLLOW + identity",
    )
    record(
        "A",
        "meta_no_network",
        not re.search(r"\b(socket|urllib|requests|subprocess|railway|mongosh)\b", mt),
        "no remote imports/commands in meta_io",
    )
    record(
        "A",
        "meta_paths_fixed",
        '"/tmp/g2b-mongo-v4"' in mt and "probe_debug_meta.txt" in mt,
        "fixed OUT_DIR/meta path strings",
    )

    # ========== PROBE ==========
    record("A", "probe_no_set_x", "set -x" not in pt, "no xtrace")
    record("A", "probe_strict", "set -Eeuo pipefail" in pt, "strict mode")
    record(
        "A",
        "probe_uses_meta_io_helper",
        "g2b_mongo_ro_meta_io_v4.py" in pt and "meta_io " in pt.replace("meta_io()", " "),
        "probe invokes meta_io helper commands",
    )
    # More precise: calls init-dir / init-meta / append / stage-dep via meta_io
    record(
        "B",
        "probe_meta_io_command_sequence",
        (
            "meta_io init-dir" in pt
            and "meta_io init-meta" in pt
            and "meta_io stage-dep" in pt
            and "meta_append" in pt
            and "meta_io append" in pt
        ),
        "probe uses init-dir, init-meta, stage-dep, append via meta_io",
    )
    record(
        "A",
        "probe_no_bash_meta_path_write",
        '>>"$OUT_META"' not in pt
        and "exec {META_FD}" not in pt
        and ': >"$OUT_META"' not in pt,
        "no bash >> / exec FD / truncate on OUT_META",
    )
    record(
        "B",
        "probe_staged_dep_paths",
        (
            "stdin_probe_staged.js" in pt
            and "scrub_staged.py" in pt
            and 'PROBE_JS=/tmp/g2b-mongo-v4/stdin_probe_staged.js' in pt
            and 'SCRUB_PY=/tmp/g2b-mongo-v4/scrub_staged.py' in pt
            and "stage-dep" in pt
        ),
        "staged paths assigned and stage-dep used before mongosh/scrub",
    )
    # Staged paths used in mongosh/scrub invocations
    record(
        "B",
        "probe_uses_staged_not_src_for_mongosh",
        (
            'mongosh --nodb --quiet --file "$PROBE_JS"' in pt
            and "PROBE_JS_SRC" in pt
            and 'python3 "$SCRUB_PY"' in pt
            and "SCRUB_PY_SRC" in pt
            # Ensure --file does not reference PROBE_JS_SRC
            and '--file "$PROBE_JS_SRC"' not in pt
            and 'python3 "$SCRUB_PY_SRC"' not in pt
        ),
        "mongosh/scrub use staged vars, not *_SRC",
    )
    record("A", "probe_nodb", pt.count("--nodb") >= 2, ">=2 --nodb")
    record("A", "probe_no_runner_agg", "run_v4.sh" not in pt and "agg_v4" not in pt, "no runner/agg")
    pt_code = "\n".join(ln for ln in pt.splitlines() if not ln.strip().startswith("#"))
    record(
        "A",
        "probe_no_railway_uri",
        "railway" not in pt_code.lower() and "mongodb://" not in pt_code,
        "no railway/uri in executable lines",
    )

    # ========== DEPS ==========
    record("A", "probe_js_marker_only", jt.strip() == 'print("G2B_STDIN_PROBE_OK");', "exact marker")
    record(
        "A",
        "scrub_prudence_markers",
        "REDACTED_LINE" in st and "reject_unknown" in st,
        "prudence filter markers",
    )
    record("A", "scrub_no_universal_claim", "universal" not in st.lower(), "no universal claim")

    # ========== LAYER C — INFO only (never PASS) ==========
    record("C", "runtime_fs_races", None, "NOT PROVEN STATICALLY — needs runtime")
    record("C", "mongosh_live_behavior", None, "NOT PROVEN STATICALLY — needs runtime")
    record("C", "secret_absence_universal", None, "NOT PROVEN — scrub is prudence only")
    record("C", "production_authorization", None, "NOT IN SCOPE — HOLD")

    _emit_summary()
    # Exit nonzero only if any FAIL among A/B
    fails = sum(1 for layer, _, _, v in results if v == "FAIL" and layer in ("A", "B"))
    return 0 if fails == 0 else 1


def _emit_summary() -> None:
    print("HASHES")
    for name in (
        "install_lf.py",
        "probe_debug.sh",
        "g2b_mongo_ro_scrub_v4.py",
        "g2b_mongo_ro_stdin_probe_v4.js",
        "g2b_mongo_ro_meta_io_v4.py",
        "static_check_helpers_v4.py",
    ):
        p = ROOT / name
        if p.is_file():
            print(f"{sha(p)}  {p}")

    print("MATRIX")
    pass_n = fail_n = info_n = 0
    for layer, name, evidence, verdict in results:
        print(f"{verdict}\t{layer}\t{name}\t{evidence}")
        if verdict == "PASS":
            pass_n += 1
        elif verdict == "FAIL":
            fail_n += 1
        else:
            info_n += 1

    verified = pass_n + fail_n  # INFO excluded from verified count
    print(f"SUMMARY\tPASS={pass_n}\tFAIL={fail_n}\tINFO={info_n}\tVERIFIED_CONTROLS={verified}")
    print("NOTE\tA=textual B=structural_relation C=INFO_not_proven")
    print("NOTE\tINFO_items_do_not_count_as_PASS_or_verified_controls")
    print("NOTE\tsubstring_alone_insufficient_for_B_open_flag_pairing_required")
    print("VERDICT_CAP\tPASS_STATICO_CON_LIMITAZIONI_RUNTIME_NON_VERIFICATO")


if __name__ == "__main__":
    raise SystemExit(main())
