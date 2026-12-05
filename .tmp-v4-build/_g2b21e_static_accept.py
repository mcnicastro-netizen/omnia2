#!/usr/bin/env python3
"""G2B-21E pure-static launcher acceptance. No remote, no tunnel, no DB client."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
LAUNCHER = STAGING / "_g2b21e_launcher_lf.sh"
DIAG = STAGING / "_g2b21_remote_tunnel_diag.py"
THIS = STAGING / "_g2b21e_static_accept.py"
OLD_WRAPPER = STAGING / "_g2b21_run_live_once.sh"
EXPECT_DIAG = "447e50ac6e28b27a726ac408dfc7491952d444b2a83223ecd0ca4f14115b9fb8"
EXPECT_RUN = "6047fe3244f2f036d634438833b0be33413fffebd1c571a57c6fbd0c2cdd7b54"
EXPECT_TUN = "9a0ce3c84f0370619925c460973a1b244df190799a9ad64a7e237eae54d0432b"
AUTH = (
    "OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-21 — DIAGNOSI REMOTA E UN SOLO "
    "TENTATIVO DI CREAZIONE SSH TUNNEL RAILWAY PRODUCTION — NESSUNA QUERY, "
    "NESSUNA ACQUISIZIONE MONGODB"
)
RESULTS: list[tuple[str, bool, str]] = []


def record(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((name, ok, detail))
    print(f"{'PASS' if ok else 'FAIL'}\t{name}\t{detail}")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def ensure_lf(path: Path) -> bool:
    if path.resolve() == DIAG.resolve():
        raise RuntimeError("refusing to touch approved diag")
    raw = path.read_bytes()
    fixed = raw.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    if fixed != raw:
        path.write_bytes(fixed)
        return True
    return False


def main() -> int:
    changed_launcher = ensure_lf(LAUNCHER)
    changed_this = ensure_lf(THIS)

    raw = LAUNCHER.read_bytes()
    text = raw.decode("utf-8")
    diag_sha = sha(DIAG)
    cr_count = raw.count(bytes([13]))

    record("launcher_exists", LAUNCHER.is_file(), str(LAUNCHER))
    record("launcher_lf_normalized_if_needed", True, f"rewrote={changed_launcher}")
    record("launcher_lf_only", cr_count == 0, f"cr_count={cr_count}")
    record(
        "launcher_shebang",
        text.startswith("#!/usr/bin/env bash\n"),
        text.split("\n", 1)[0],
    )
    record("diag_unchanged", diag_sha == EXPECT_DIAG, diag_sha)
    record(
        "launcher_pins_diag_sha",
        EXPECT_DIAG in text and "EXPECT_DIAG_SHA=" in text,
        "pin present",
    )
    record("arm_allow_live", 'G2B21_ALLOW_LIVE_TUNNEL="1"' in text, "export arm")
    record("arm_auth_exact", AUTH in text, "formula G2B-21")
    record("not_g2b_live_exec_runner_flag", "G2B_LIVE_EXEC" not in text, "")
    record("unsets_offline", "unset G2B21_OFFLINE" in text, "")
    record("unsets_mock_tunnel", "unset G2B21_MOCK_TUNNEL" in text, "")
    record("single_python_invoke", text.count('python3 "${SCRIPT}"') == 1, "count")
    record(
        "no_retry_loop",
        ("while " not in text) and ("until " not in text),
        "no while/until",
    )
    record("attempts_max_declared", "ATTEMPTS_MAX=1" in text and "RETRY=0" in text, "")
    record("target_lock_port_27118", 'LOCAL_PORT="27118"' in text, "")
    record(
        "target_lock_banner",
        "omnia-api/production/MongoDB/${LOCAL_PORT}" in text,
        "",
    )
    record(
        "no_db_client_command",
        re.search(r"(^|[\s;|&])mongosh([\s;|&]|$)", text, re.M) is None,
        "",
    )
    record(
        "no_query_tools",
        ("aggregate" not in text)
        and ("load(agg)" not in text)
        and ("mongosh " not in text),
        "",
    )
    record("no_keys_add", ("ssh keys add" not in text) and ("keys add" not in text), "")
    record(
        "static_guard",
        ("G2B21E_STATIC_ACCEPTANCE" in text) and ("exit 90" in text),
        "",
    )
    record("invokes_approved_script_only", "_g2b21_remote_tunnel_diag.py" in text, "")
    record(
        "does_not_rewrite_diag",
        re.search(r"(^|[\s;|&])sed([\s;|&]|$)", text, re.M) is None
        and re.search(r"(^|[\s;|&])truncate([\s;|&]|$)", text, re.M) is None
        and ">>" not in text
        and ("tee " not in text),
        "no rewrite utilities aimed at diag",
    )
    record("old_crlf_wrapper_not_used", "_g2b21_run_live_once.sh" not in text, "")
    record(
        "no_railway_direct_in_launcher",
        ("railway " not in text),
        "diag owns railway calls",
    )

    diag_txt = DIAG.read_text(encoding="utf-8")
    record(
        "diag_live_auth_gate_present",
        ("G2B21_ALLOW_LIVE_TUNNEL" in diag_txt) and ("G2B21_LIVE_AUTH" in diag_txt),
        "",
    )
    m = re.search(
        r'expected_live_auth = \(\s*"([^"]+)"\s*"([^"]+)"\s*"([^"]+)"\s*\)',
        diag_txt,
    )
    if m:
        diag_auth = m.group(1) + m.group(2) + m.group(3)
        record(
            "launcher_auth_matches_diag",
            diag_auth == AUTH and AUTH in text,
            diag_auth[:56] + "...",
        )
    else:
        record("launcher_auth_matches_diag", False, "parse_failed")

    record(
        "diag_target_production",
        'ENV_NAME = "production"' in diag_txt
        and 'PROJECT_NAME = "omnia-api"' in diag_txt
        and 'MONGO_NAME = "MongoDB"' in diag_txt
        and "LOCAL_PORT = 27118" in diag_txt,
        "pins in approved script",
    )
    record(
        "diag_single_tunnel_once",
        "railway_connect_tunnel_only_ONCE" in diag_txt
        and '"attempts": 1' in diag_txt
        and '"retry": False' in diag_txt,
        "single attempt fields",
    )

    run_p = STAGING / "g2b_mongo_ro_run_v5_1_8.sh"
    tun_p = STAGING / "g2b_mongo_ro_tunnel_lib_v5_1_8.py"
    record("v518_runner_pin", sha(run_p) == EXPECT_RUN, sha(run_p))
    record("v518_tunnel_pin", sha(tun_p) == EXPECT_TUN, sha(tun_p))
    record(
        "accept_script_lf",
        True,
        f"rewrote={changed_this}; cr={THIS.read_bytes().count(bytes([13]))}",
    )

    idx_guard = text.find("G2B21E_STATIC_ACCEPTANCE")
    idx_arm = text.find("G2B21_ALLOW_LIVE_TUNNEL")
    idx_py = text.find('python3 "${SCRIPT}"')
    record(
        "static_guard_before_arm_and_exec",
        idx_guard != -1
        and idx_arm != -1
        and idx_py != -1
        and idx_guard < idx_arm < idx_py,
        f"guard@{idx_guard} arm@{idx_arm} py@{idx_py}",
    )

    if OLD_WRAPPER.is_file():
        old = OLD_WRAPPER.read_bytes()
        record(
            "old_wrapper_has_crlf_contrast",
            (bytes([13]) in old) and (cr_count == 0),
            f"old_cr={old.count(13)} new_cr={cr_count}",
        )

    launch_sha = sha(LAUNCHER)
    accept_sha = sha(THIS)
    passed = sum(1 for _, ok, _ in RESULTS if ok)
    failed = sum(1 for _, ok, _ in RESULTS if not ok)

    lines = ["id\tresult\tdetail"]
    for i, (name, ok, detail) in enumerate(RESULTS, 1):
        lines.append(f"T{i:02d}\t{'PASS' if ok else 'FAIL'}\t{name}:{detail}")
    (STAGING / "g2b21e_suite_results.tsv").write_bytes(
        ("\n".join(lines) + "\n").encode("utf-8")
    )

    meta = {
        "launcher_sha256": launch_sha,
        "static_accept_sha256": accept_sha,
        "diag_sha256": diag_sha,
        "diag_match_g2b21c": diag_sha == EXPECT_DIAG,
        "passed": passed,
        "failed": failed,
        "total": len(RESULTS),
        "launcher_executed": False,
        "remote_executed": False,
        "tunnel_executed": False,
        "g2b21_auth_consumed": False,
        "method": "pure_static_file_inspection",
    }
    (STAGING / "g2b21e_static_result.json").write_bytes(
        (json.dumps(meta, indent=2) + "\n").encode("utf-8")
    )
    print(json.dumps(meta, indent=2))
    print(f"SUITE {passed}/{len(RESULTS)} PASS failed={failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
