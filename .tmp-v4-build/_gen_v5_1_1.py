#!/usr/bin/env python3
"""Generate V5.1.1 LF-only artifacts from immutable V5.1 sources (read-only)."""
from __future__ import annotations

from pathlib import Path

BASE = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")


def lf(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if not text.endswith("\n"):
        text += "\n"
    if "\x00" in text or "\r" in text:
        raise SystemExit("CR_OR_NUL_REMAINING")
    return text


def write_lf(name: str, text: str) -> None:
    data = lf(text).encode("utf-8")
    if b"\r" in data:
        raise SystemExit(f"CR_IN_{name}")
    path = BASE / name
    path.write_bytes(data)
    print(f"WROTE {name} bytes={len(data)} cr_count={data.count(bchr)}")


bchr = 13  # avoid escape issues in some shells; overridden below
bchr = ord("\r")


def main() -> None:
    # --- meta_io ---
    meta = (BASE / "g2b_mongo_ro_meta_io_v5_1.py").read_bytes().decode("utf-8")
    meta = lf(meta)
    meta = meta.replace("for probe_debug V5.1.", "for probe_debug V5.1.1.")
    meta = meta.replace(
        "Path-lock: ONLY /tmp/g2b-mongo-v5 ",
        "Path-lock: ONLY /tmp/g2b-mongo-v5-1-1 ",
    )
    old_block = (
        'V4_OUT_DIR = "/tmp/g2b-mongo-v4"\n'
        'V4_PRESERVED = "/tmp/g2b-mongo-v4-preserved"\n'
    )
    new_block = (
        'V4_OUT_DIR = "/tmp/g2b-mongo-v4"\n'
        'V4_PRESERVED = "/tmp/g2b-mongo-v4-preserved"\n'
        'V5_OUT_DIR = "/tmp/g2b-mongo-v5"  # previous generation OUT — reject\n'
    )
    if old_block not in meta:
        raise SystemExit("META_BLOCK_MISSING")
    meta = meta.replace(old_block, new_block)
    meta = meta.replace(
        'ALLOWED_OUT_DIR = "/tmp/g2b-mongo-v5"',
        'ALLOWED_OUT_DIR = "/tmp/g2b-mongo-v5-1-1"',
    )
    meta = meta.replace(
        'ALLOWED_META_PATH = "/tmp/g2b-mongo-v5/probe_debug_meta.txt"',
        'ALLOWED_META_PATH = "/tmp/g2b-mongo-v5-1-1/probe_debug_meta.txt"',
    )
    needle = (
        '    if path == V4_PRESERVED or path.startswith(V4_PRESERVED + "/"):\n'
        '        die("PRESERVED_PATH_REJECT")\n'
    )
    insert = (
        '    if path == V4_PRESERVED or path.startswith(V4_PRESERVED + "/"):\n'
        '        die("PRESERVED_PATH_REJECT")\n'
        '    if path == V5_OUT_DIR or path.startswith(V5_OUT_DIR + "/"):\n'
        '        die("V5_PATH_REJECT")\n'
    )
    if needle not in meta:
        raise SystemExit("META_REJECT_NEEDLE_MISSING")
    meta = meta.replace(needle, insert, 1)
    write_lf("g2b_mongo_ro_meta_io_v5_1_1.py", meta)

    # --- telemetry ---
    tel = (BASE / "g2b_mongo_ro_load_telemetry_v5_1.py").read_bytes().decode("utf-8")
    tel = lf(tel)
    tel = tel.replace("gate V5.1", "gate V5.1.1")
    tel = tel.replace(
        "ALLOWED_OUT_DIR is /tmp/g2b-mongo-v5 only",
        "ALLOWED_OUT_DIR is /tmp/g2b-mongo-v5-1-1 only",
    )
    tel = tel.replace(
        'ALLOWED_OUT_DIR = "/tmp/g2b-mongo-v5"',
        'ALLOWED_OUT_DIR = "/tmp/g2b-mongo-v5-1-1"',
    )
    tel = tel.replace(
        'ALLOWED_META = "/tmp/g2b-mongo-v5/probe_debug_meta.txt"',
        'ALLOWED_META = "/tmp/g2b-mongo-v5-1-1/probe_debug_meta.txt"',
    )
    old_t = (
        'V4_OUT_DIR = "/tmp/g2b-mongo-v4"\n'
        'V4_PRESERVED = "/tmp/g2b-mongo-v4-preserved"\n'
    )
    new_t = (
        'V4_OUT_DIR = "/tmp/g2b-mongo-v4"\n'
        'V4_PRESERVED = "/tmp/g2b-mongo-v4-preserved"\n'
        'V5_OUT_DIR = "/tmp/g2b-mongo-v5"  # previous generation OUT — reject\n'
    )
    if old_t not in tel:
        raise SystemExit("TEL_BLOCK_MISSING")
    tel = tel.replace(old_t, new_t)
    needle2 = (
        '    if path == V4_PRESERVED or path.startswith(V4_PRESERVED + "/"):\n'
        '        raise TelemetryError("PRESERVED_PATH_REJECT")\n'
    )
    insert2 = (
        '    if path == V4_PRESERVED or path.startswith(V4_PRESERVED + "/"):\n'
        '        raise TelemetryError("PRESERVED_PATH_REJECT")\n'
        '    if path == V5_OUT_DIR or path.startswith(V5_OUT_DIR + "/"):\n'
        '        raise TelemetryError("V5_PATH_REJECT")\n'
    )
    if needle2 not in tel:
        raise SystemExit("TEL_REJECT_NEEDLE_MISSING")
    tel = tel.replace(needle2, insert2)
    tel = tel.replace(
        'description="G2-B load telemetry V5.1"',
        'description="G2-B load telemetry V5.1.1"',
    )
    tel = tel.replace("_g2b_scrub_v5_1_dep", "_g2b_scrub_v5_1_1_dep")
    write_lf("g2b_mongo_ro_load_telemetry_v5_1_1.py", tel)

    # --- probe shell ---
    sh = (BASE / "probe_debug_v5_1.sh").read_bytes().decode("utf-8")
    sh = lf(sh)
    sh = sh.replace("V5.1 local mongosh", "V5.1.1 local mongosh")
    sh = sh.replace(
        "path-locked to /tmp/g2b-mongo-v5.",
        "path-locked to /tmp/g2b-mongo-v5-1-1.",
    )
    sh = sh.replace(
        "g2b_mongo_ro_meta_io_v5_1.py",
        "g2b_mongo_ro_meta_io_v5_1_1.py",
    )
    sh = sh.replace(
        "g2b_mongo_ro_load_telemetry_v5_1.py",
        "g2b_mongo_ro_load_telemetry_v5_1_1.py",
    )
    # Order: slash paths first, then exact OUT_DIR assignment / comparison
    sh = sh.replace("/tmp/g2b-mongo-v5/", "/tmp/g2b-mongo-v5-1-1/")
    sh = sh.replace("OUT_DIR=/tmp/g2b-mongo-v5\n", "OUT_DIR=/tmp/g2b-mongo-v5-1-1\n")
    sh = sh.replace(
        '[[ "$OUT_DIR" == "/tmp/g2b-mongo-v5" ]]',
        '[[ "$OUT_DIR" == "/tmp/g2b-mongo-v5-1-1" ]]',
    )
    sh = sh.replace(
        'OUT_META=/tmp/g2b-mongo-v5/probe_debug_meta.txt',
        'OUT_META=/tmp/g2b-mongo-v5-1-1/probe_debug_meta.txt',
    )
    old_case = (
        'case "$OUT_DIR" in\n'
        "  /tmp/g2b-mongo-v4|/tmp/g2b-mongo-v4/*|/tmp/g2b-mongo-v4-preserved|/tmp/g2b-mongo-v4-preserved/*)\n"
        '    die "V4_PATH_REJECT"\n'
        "    ;;\n"
        "esac"
    )
    new_case = (
        'case "$OUT_DIR" in\n'
        "  /tmp/g2b-mongo-v4|/tmp/g2b-mongo-v4/*|/tmp/g2b-mongo-v4-preserved|/tmp/g2b-mongo-v4-preserved/*)\n"
        '    die "V4_PATH_REJECT"\n'
        "    ;;\n"
        "  /tmp/g2b-mongo-v5|/tmp/g2b-mongo-v5/*)\n"
        '    die "V5_PATH_REJECT"\n'
        "    ;;\n"
        "esac"
    )
    if old_case not in sh:
        raise SystemExit("PROBE_CASE_MISSING")
    sh = sh.replace(old_case, new_case)
    # Guard: no leftover bare /tmp/g2b-mongo-v5 without -1-1 (except reject case)
    leftovers = []
    for i, line in enumerate(sh.splitlines(), 1):
        if "/tmp/g2b-mongo-v5" in line and "/tmp/g2b-mongo-v5-1-1" not in line:
            if "V5_PATH_REJECT" in line or line.strip().startswith(
                "/tmp/g2b-mongo-v5|/tmp/g2b-mongo-v5/*)"
            ):
                continue
            leftovers.append((i, line))
    if leftovers:
        raise SystemExit(f"PROBE_LEFTOVER_V5_PATHS={leftovers}")
    write_lf("probe_debug_v5_1_1.sh", sh)

    print("GENERATION_CORE_OK")


if __name__ == "__main__":
    main()
