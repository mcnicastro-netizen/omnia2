#!/usr/bin/env python3
"""G2B-09 forensic enum: 28-byte class-B families under V5.1.3 scrub. No mongosh."""
from __future__ import annotations

import importlib.util
import itertools
from pathlib import Path

MARKER = "G2B_STDIN_PROBE_OK"
S = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")


def load_scrub(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, str(path))
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    import sys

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


def signature(mod, raw: bytes) -> tuple[bool, int, int, str]:
    """Return (is_class_b_sig, raw_len, scrub_len, scrub_text)."""
    if MARKER.encode() not in raw:
        return False, len(raw), -1, ""
    out = scrub_bytes(mod, raw)
    if MARKER.encode() in out:
        return False, len(raw), len(out), out.decode()
    if out != b"[REDACTED_LINE]\n[REDACTED_LINE]\n[REDACTED_LINE]\n":
        return False, len(raw), len(out), out.decode()
    return len(raw) == 28, len(raw), len(out), out.decode()


def main() -> int:
    v513 = load_scrub(S / "g2b_mongo_ro_scrub_v5_1_3.py", "_scrub513")
    candidates: list[tuple[str, bytes]] = []

    # Families
    m = MARKER
    wrappers = [
        ("bare", m),
        ("dq", f'"{m}"'),
        ("sq", f"'{m}'"),
        ("ansi0", f"\x1b[0m{m}"),
        ("ansigreen", f"\x1b[32m{m}\x1b[0m"),
        ("ansi_both", f"\x1b[0m{m}\x1b[0m"),
        ("gt", f"> {m}"),
        ("pipe", f"| {m}"),
        ("brackets", f"[{m}]"),
        ("parens", f"({m})"),
        ("braces", f"{{{m}}}"),
        ("smart", f"\u201c{m}\u201d"),
        ("embed", f"x{m}y"),
        ("nulpfx", f"\x00{m}"),
        ("nulsfx", f"{m}\x00"),
        ("bom", f"\ufeff{m}"),
        ("zwsp", f"{m}\u200b"),
        ("cronly", f"{m}\r"),
    ]
    shorts = ["", "a", "ok", "true", "!", "??", "0", "1", "no", "yes", "nil", "und"]

    for wname, wrapped in wrappers:
        for a, b in itertools.product(shorts, shorts):
            lines = [x for x in (a, wrapped, b) if x != ""]
            # need exactly 3 non-empty lines for 3 redacts
            if len(lines) != 3:
                continue
            raw = ("\n".join(lines) + "\n").encode("utf-8")
            if len(raw) != 28:
                continue
            candidates.append((f"{wname}|{a!r}|{b!r}", raw))

    # Also two-newline variants without trailing nl already counted; try no trailing
    for wname, wrapped in wrappers:
        for a, b in itertools.product(shorts, shorts):
            lines = [x for x in (a, wrapped, b) if x != ""]
            if len(lines) != 3:
                continue
            raw = "\n".join(lines).encode("utf-8")
            if len(raw) != 28:
                continue
            candidates.append((f"{wname}-notrail|{a!r}|{b!r}", raw))

    hits = []
    near = []
    for name, raw in candidates:
        ok_sig, nraw, nscrub, _ = signature(v513, raw)
        if ok_sig:
            hits.append((name, raw))
        elif nraw == 28 and nscrub == 48 and MARKER.encode() not in scrub_bytes(v513, raw):
            near.append((name, raw))

    print("CANDIDATES", len(candidates))
    print("EXACT_SIG_HITS", len(hits))
    for name, raw in hits[:40]:
        print("HIT", name, raw)
    print("NEAR", len(near))
    for name, raw in near[:20]:
        print("NEAR", name, raw)

    # Prove quote family does NOT hit under V5.1.3 (correction works for quotes)
    q = f'true\n"{m}"\n!\n'.encode()
    print("QUOTE_28_PASS_V513", MARKER.encode() in scrub_bytes(v513, q), "len", len(q))

    # ANSI family example
    for label, raw in [
        ("ansi_true_bang", f"true\n\x1b[0m{m}\n!\n".encode()),
        ("brack_true_bang", f"true\n[{m}]\n!\n".encode()),
        ("gt_xx_yy", f"xx\n> {m}\nyy\n".encode()),
    ]:
        print(label, "len", len(raw), "sig", signature(v513, raw)[0], "scrub_has", MARKER.encode() in scrub_bytes(v513, raw))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
