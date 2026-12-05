#!/usr/bin/env python3
"""G2B-39R verification only — no file mutations of acquire/run_once/report."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

ST = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
ACQ = ST / "_g2b22_acquire_once.py"
RUN = ST / "_g2b22_run_once.sh"
REP = ST / "REPORT-G2B-39-IPV6-FAIL-CLOSED-IMPLEMENTATION.md"

OLD_ACQ = "a93257b52cd293b0be22b5b6cd5dd0c1192a1e404028cdd8af362ee70237cd0f"
OLD_RUN = "ba6acba43fc96906aa39fcb012bc0b83d4871123d6d0ed2fcea81b5861d5421a"
NEW_RUN_DECLARED = "35da8f2f2fc9f9bb60b837c4d5c13fec09d8a54ec9d08eda50481a6b46f9c5fe"

AUTH_EXPECTED = (
    "OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-22 — ACQUISIZIONE CONTROLLATA DI SOLE "
    "AGGREGAZIONI READ-ONLY SU MONGODB RAILWAY PRODUCTION — DATABASE omnia — "
    "SOLO CONTEGGI, INDICI E METADATI — NESSUNA LETTURA DOCUMENTI, NESSUNA "
    "SCRITTURA, NESSUN DUMP/RESTORE, NESSUNA MODIFICA O DEPLOY"
)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> None:
    acq_sha = sha(ACQ)
    run_sha = sha(RUN)
    run_txt = RUN.read_text(encoding="utf-8")
    rep_txt = REP.read_text(encoding="utf-8")

    m = re.search(r'^EXPECTED_ACQUIRE_SHA="([0-9a-f]{64})"', run_txt, re.M)
    pin = m.group(1) if m else None
    pin_match = pin == acq_sha

    recon = re.sub(
        r'^EXPECTED_ACQUIRE_SHA="[0-9a-f]{64}"$',
        f'EXPECTED_ACQUIRE_SHA="{OLD_ACQ}"',
        run_txt,
        count=1,
        flags=re.M,
    )
    recon_sha = hashlib.sha256(recon.encode("utf-8")).hexdigest()
    only_pin = recon_sha == OLD_RUN

    diffs = []
    for i, (x, y) in enumerate(zip(recon.splitlines(), run_txt.splitlines()), 1):
        if x != y:
            diffs.append((i, x, y))
    if len(recon.splitlines()) != len(run_txt.splitlines()):
        diffs.append(("len", len(recon.splitlines()), len(run_txt.splitlines())))

    am = re.search(r"export G2B22_LIVE_AUTH='([^']*)'", run_txt)
    auth_val = am.group(1) if am else None
    auth_ok = auth_val == AUTH_EXPECTED

    report_docs = all(
        s in rep_txt
        for s in [
            "EXPECTED_ACQUIRE_SHA",
            OLD_RUN,
            NEW_RUN_DECLARED,
            "solo pin",
            "_g2b22_run_once.sh",
        ]
    )
    # Explicit out-of-scope language in chat/report body
    report_notes_pin_update = "Pin run_once" in rep_txt or "solo pin" in rep_txt

    verdict = (
        pin_match
        and only_pin
        and len(diffs) == 1
        and auth_ok
        and report_docs
        and run_sha == NEW_RUN_DECLARED
    )

    print("ACQUIRE_SHA", acq_sha)
    print("RUN_ONCE_SHA", run_sha)
    print("PIN_VALUE", pin)
    print("PIN_MATCH", pin_match)
    print("RECON_SHA_WITH_OLD_PIN", recon_sha)
    print("ONLY_PIN_VS_G2B39_BASELINE", only_pin)
    print("DIFF_LINES", len(diffs))
    for d in diffs:
        print("DIFF_LINE", d[0])
        print("DIFF_OLD", d[1])
        print("DIFF_NEW", d[2])
    print("AUTH_OK", auth_ok)
    print("REPORT_DOCS_PIN_SHA", report_docs)
    print("REPORT_NOTES_PIN", report_notes_pin_update)
    print("REPORT_SHA", sha(REP))
    print("VERDICT", "PASS" if verdict else "FAIL")


if __name__ == "__main__":
    main()
