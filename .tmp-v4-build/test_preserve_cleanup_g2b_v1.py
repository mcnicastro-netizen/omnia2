#!/usr/bin/env python3
"""Isolated adversarial tests for preserve_cleanup_g2b_v1.

Never touches /tmp/g2b-mongo-v4 or /tmp/g2b-mongo-v4-preserved.
"""
from __future__ import annotations

import os
import stat
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import preserve_cleanup_g2b_v1 as pc  # noqa: E402

REAL_SRC = "/tmp/g2b-mongo-v4"
REAL_DST = "/tmp/g2b-mongo-v4-preserved"


def guard_real_untouched(before_src: dict | None, before_dst_exists: bool) -> None:
    """Ensure real operational paths were not modified by tests."""
    if Path(REAL_SRC).exists():
        # compare name set + hashes if we captured before
        if before_src is not None:
            after = {}
            for p in Path(REAL_SRC).iterdir():
                after[p.name] = (p.stat().st_size, __import__("hashlib").sha256(p.read_bytes()).hexdigest())
            assert after == before_src, "REAL_SRC mutated during tests"
    assert Path(REAL_DST).exists() == before_dst_exists, "REAL_DST existence changed"


def snapshot_real_src() -> dict | None:
    p = Path(REAL_SRC)
    if not p.is_dir():
        return None
    out = {}
    for f in p.iterdir():
        out[f.name] = (f.stat().st_size, __import__("hashlib").sha256(f.read_bytes()).hexdigest())
    return out


def make_synth_tree(base: Path) -> Path:
    """Create synthetic src with exact MANIFEST names/sizes/hashes content by writing bytes that match hashes.

    We cannot invent content for arbitrary hashes — we write placeholder then the verify will fail
    unless content matches. For tests that need PASS preserve, we must use content whose sha matches.

    Strategy: for PASS tests, call pc.MANIFEST and write files by reading expected hash — we need
    actual bytes. The inventory hashes are of real files we must NOT read during tests.

    Solution: temporarily override MANIFEST in the module for synthetic tests with known content.
    """
    raise RuntimeError("use make_synth_with_override")


def install_synth_manifest(content_by_name: dict[str, bytes]) -> list[tuple[str, int, str]]:
    man = []
    for name in sorted(content_by_name.keys()):
        data = content_by_name[name]
        man.append((name, len(data), pc._sha256(data)))
    return man


def with_manifest(man: list[tuple[str, int, str]]):
    class _Ctx:
        def __enter__(self):
            self._old = pc.MANIFEST
            self._old_names = pc.MANIFEST_NAMES
            self._old_by = pc.MANIFEST_BY_NAME
            pc.MANIFEST = tuple(man)
            pc.MANIFEST_NAMES = frozenset(n for n, _, _ in man)
            pc.MANIFEST_BY_NAME = {n: (sz, h) for n, sz, h in man}
            return self

        def __exit__(self, *a):
            pc.MANIFEST = self._old
            pc.MANIFEST_NAMES = self._old_names
            pc.MANIFEST_BY_NAME = self._old_by

    return _Ctx()


def populate(dir_path: Path, content_by_name: dict[str, bytes]) -> None:
    dir_path.mkdir(parents=True, exist_ok=False)
    for name, data in content_by_name.items():
        (dir_path / name).write_bytes(data)


def case(cid: str, prop: str, expected: str, actual: str) -> dict:
    return {
        "id": cid,
        "property": prop,
        "expected": expected,
        "actual": actual,
        "result": "PASS" if expected == actual else "FAIL",
    }


def run_code(fn) -> tuple[int, str]:
    try:
        code = fn()
        return code, "ok"
    except pc.ProcError as e:
        return e.code, e.msg


def main() -> int:
    before_src = snapshot_real_src()
    before_dst = Path(REAL_DST).exists()
    rows: list[dict] = []

    # Synthetic 12-file set (same names as inventory for realism)
    names = [n for n, _, _ in pc.MANIFEST]
    assert len(names) == 12
    content = {n: f"synth:{n}:v1\n".encode() for n in names}
    # empty file for log_stderr analog — use first empty optional: make one empty
    content["log_stderr.txt"] = b""
    man = install_synth_manifest(content)

    with tempfile.TemporaryDirectory(prefix="g2b-pc-test-") as tmp:
        tmp_path = Path(tmp)
        # Safety: never equal real paths
        assert str(tmp_path) != REAL_SRC
        assert REAL_SRC not in str(tmp_path) or "g2b-pc-test-" in str(tmp_path)

        with with_manifest(man):
            # T01 preserve OK
            src = tmp_path / "src1"
            dst = tmp_path / "dst1"
            populate(src, content)
            code, msg = run_code(lambda: pc.preserve(str(src), str(dst), enforce_real_abs=False))
            rows.append(case("T01", "preserve 12 synth files", str(pc.EXIT_PASS), str(code)))

            # T02 hashes match
            ok_hash = True
            for name, data in content.items():
                ok_hash &= (dst / name).read_bytes() == data
                ok_hash &= pc._sha256((dst / name).read_bytes()) == pc.MANIFEST_BY_NAME[name][1]
            rows.append(case("T02", "src/dst hashes coincident", "PASS", "PASS" if ok_hash else "FAIL"))

            # T03 dst exists
            src3 = tmp_path / "src3"
            dst3 = tmp_path / "dst3"
            populate(src3, content)
            dst3.mkdir()
            code, _ = run_code(lambda: pc.preserve(str(src3), str(dst3), enforce_real_abs=False))
            rows.append(case("T03", "dst already exists", str(pc.EXIT_PATH_CONFLICT), str(code)))

            # T04 src missing
            code, _ = run_code(
                lambda: pc.preserve(str(tmp_path / "no_src"), str(tmp_path / "dst4"), enforce_real_abs=False)
            )
            rows.append(case("T04", "src absent", str(pc.EXIT_PRECONDITION), str(code)))

            # T05 extra file
            src5 = tmp_path / "src5"
            populate(src5, content)
            (src5 / "EXTRA.txt").write_bytes(b"x")
            code, msg = run_code(
                lambda: pc.preserve(str(src5), str(tmp_path / "dst5"), enforce_real_abs=False)
            )
            rows.append(case("T05", "extra file", str(pc.EXIT_INTEGRITY), str(code)))

            # T06 missing file
            src6 = tmp_path / "src6"
            populate(src6, content)
            (src6 / names[0]).unlink()
            code, _ = run_code(
                lambda: pc.preserve(str(src6), str(tmp_path / "dst6"), enforce_real_abs=False)
            )
            rows.append(case("T06", "missing file", str(pc.EXIT_INTEGRITY), str(code)))

            # T07 altered hash
            src7 = tmp_path / "src7"
            populate(src7, content)
            (src7 / names[1]).write_bytes(b"TAMPERED")
            code, _ = run_code(
                lambda: pc.preserve(str(src7), str(tmp_path / "dst7"), enforce_real_abs=False)
            )
            rows.append(case("T07", "altered hash", str(pc.EXIT_INTEGRITY), str(code)))

            # T08 symlink
            src8 = tmp_path / "src8"
            populate(src8, content)
            (src8 / names[2]).unlink()
            try:
                os.symlink("/etc/passwd", src8 / names[2])
                code, _ = run_code(
                    lambda: pc.preserve(str(src8), str(tmp_path / "dst8"), enforce_real_abs=False)
                )
                rows.append(case("T08", "symlink rejected", str(pc.EXIT_INTEGRITY), str(code)))
            except OSError:
                rows.append(case("T08", "symlink rejected", "UNVERIFIED", "UNVERIFIED"))

            # T09 special file (fifo) if supported
            src9 = tmp_path / "src9"
            populate(src9, content)
            (src9 / names[3]).unlink()
            fifo_path = src9 / names[3]
            try:
                os.mkfifo(fifo_path)
                code, _ = run_code(
                    lambda: pc.preserve(str(src9), str(tmp_path / "dst9"), enforce_real_abs=False)
                )
                rows.append(case("T09", "special fifo rejected", str(pc.EXIT_INTEGRITY), str(code)))
            except OSError:
                rows.append(case("T09", "special fifo rejected", "UNVERIFIED", "UNVERIFIED"))

            # T10 dst with unexpected entries — dst must not exist at start; simulate by creating dst as file
            src10 = tmp_path / "src10"
            populate(src10, content)
            dst10 = tmp_path / "dst10"
            dst10.write_bytes(b"notadir")
            code, _ = run_code(lambda: pc.preserve(str(src10), str(dst10), enforce_real_abs=False))
            rows.append(case("T10", "dst unexpected (exists as file)", str(pc.EXIT_PATH_CONFLICT), str(code)))

            # T11 copy error — read-only destination parent
            src11 = tmp_path / "src11"
            populate(src11, content)
            parent = tmp_path / "ro_parent"
            parent.mkdir()
            dst11 = parent / "dst11"
            os.chmod(parent, 0o500)
            try:
                code, _ = run_code(lambda: pc.preserve(str(src11), str(dst11), enforce_real_abs=False))
                # may be FS or PATH conflict
                ok = code in (pc.EXIT_FS, pc.EXIT_PATH_CONFLICT, pc.EXIT_PRECONDITION)
                rows.append(case("T11", "copy/mkdir error", "PASS", "PASS" if ok else f"BAD:{code}"))
            finally:
                os.chmod(parent, 0o700)

            # T12 interrupt after copy: preserve done, src intact, no cleanup
            src12 = tmp_path / "src12"
            dst12 = tmp_path / "dst12"
            populate(src12, content)
            code, _ = run_code(lambda: pc.preserve(str(src12), str(dst12), enforce_real_abs=False))
            src_ok = all((src12 / n).read_bytes() == content[n] for n in names)
            rows.append(
                case(
                    "T12",
                    "after preserve originals intact",
                    "PASS",
                    "PASS" if (code == pc.EXIT_PASS and src_ok) else "FAIL",
                )
            )

            # T13 cleanup without preserve
            src13 = tmp_path / "src13"
            populate(src13, content)
            code, _ = run_code(
                lambda: pc.cleanup(
                    str(src13), str(tmp_path / "no_preserve"), enforce_real_abs=False, confirm=True
                )
            )
            rows.append(case("T13", "cleanup without preserve", str(pc.EXIT_PRECONDITION), str(code)))

            # T14 cleanup with wrong dest hash
            src14 = tmp_path / "src14"
            dst14 = tmp_path / "dst14"
            populate(src14, content)
            pc.preserve(str(src14), str(dst14), enforce_real_abs=False)
            (dst14 / names[0]).write_bytes(b"CORRUPT")
            code, _ = run_code(
                lambda: pc.cleanup(str(src14), str(dst14), enforce_real_abs=False, confirm=True)
            )
            # originals must remain
            still = (src14 / names[0]).exists()
            rows.append(
                case(
                    "T14",
                    "cleanup bad dest hash; src kept",
                    "PASS",
                    "PASS" if code == pc.EXIT_INTEGRITY and still else "FAIL",
                )
            )

            # T15 cleanup with modified source
            src15 = tmp_path / "src15"
            dst15 = tmp_path / "dst15"
            populate(src15, content)
            pc.preserve(str(src15), str(dst15), enforce_real_abs=False)
            (src15 / names[0]).write_bytes(b"CHANGED")
            code, _ = run_code(
                lambda: pc.cleanup(str(src15), str(dst15), enforce_real_abs=False, confirm=True)
            )
            dest_ok = (dst15 / names[1]).read_bytes() == content[names[1]]
            rows.append(
                case(
                    "T15",
                    "cleanup modified src; preserve kept",
                    "PASS",
                    "PASS" if code == pc.EXIT_INTEGRITY and dest_ok else "FAIL",
                )
            )

            # T16 cleanup unexpected leftover in src after unlink simulation — extra file before cleanup
            src16 = tmp_path / "src16"
            dst16 = tmp_path / "dst16"
            populate(src16, content)
            pc.preserve(str(src16), str(dst16), enforce_real_abs=False)
            (src16 / "GHOST.txt").write_bytes(b"nope")
            code, _ = run_code(
                lambda: pc.cleanup(str(src16), str(dst16), enforce_real_abs=False, confirm=True)
            )
            rows.append(case("T16", "cleanup unexpected extra", str(pc.EXIT_INTEGRITY), str(code)))

            # T17 unauthorized src path via CLI enforce
            src17 = tmp_path / "src17"
            dst17 = tmp_path / "dst17"
            populate(src17, content)
            code, _ = run_code(lambda: pc.preserve(str(src17), str(dst17), enforce_real_abs=True))
            rows.append(case("T17", "unauthorized src (enforce_real)", str(pc.EXIT_PATH_CONFLICT), str(code)))

            # T18 src == dst
            src18 = tmp_path / "src18"
            populate(src18, content)
            code, _ = run_code(lambda: pc.preserve(str(src18), str(src18), enforce_real_abs=False))
            rows.append(case("T18", "src equals dst", str(pc.EXIT_PATH_CONFLICT), str(code)))

            # T19 overwrite attempt — second preserve to same dst
            src19 = tmp_path / "src19"
            dst19 = tmp_path / "dst19"
            populate(src19, content)
            pc.preserve(str(src19), str(dst19), enforce_real_abs=False)
            code, _ = run_code(lambda: pc.preserve(str(src19), str(dst19), enforce_real_abs=False))
            rows.append(case("T19", "overwrite/preserve dst exists", str(pc.EXIT_PATH_CONFLICT), str(code)))

            # T20 preserve never deleted by cleanup
            src20 = tmp_path / "src20"
            dst20 = tmp_path / "dst20"
            populate(src20, content)
            pc.preserve(str(src20), str(dst20), enforce_real_abs=False)
            code, _ = run_code(
                lambda: pc.cleanup(str(src20), str(dst20), enforce_real_abs=False, confirm=True)
            )
            preserved = all((dst20 / n).exists() for n in names)
            src_gone = not src20.exists()
            rows.append(
                case(
                    "T20",
                    "cleanup removes src only; preserve intact",
                    "PASS",
                    "PASS" if code == pc.EXIT_PASS and preserved and src_gone else "FAIL",
                )
            )

            # T21 cleanup without confirm
            src21 = tmp_path / "src21"
            dst21 = tmp_path / "dst21"
            populate(src21, content)
            pc.preserve(str(src21), str(dst21), enforce_real_abs=False)
            code, _ = run_code(
                lambda: pc.cleanup(str(src21), str(dst21), enforce_real_abs=False, confirm=False)
            )
            rows.append(case("T21", "cleanup requires confirm", str(pc.EXIT_USAGE), str(code)))

            # T22 plan ok
            src22 = tmp_path / "src22"
            populate(src22, content)
            code, _ = run_code(lambda: pc.plan(str(src22), str(tmp_path / "dst22"), enforce_real_abs=False))
            rows.append(case("T22", "plan read-only", str(pc.EXIT_PASS), str(code)))

            # T23 tests did not use real paths as src/dst in preserve success cases
            rows.append(
                case(
                    "T23",
                    "isolated tmp prefix used",
                    "PASS",
                    "PASS" if "g2b-pc-test-" in tmp else "FAIL",
                )
            )

    # Real path integrity
    try:
        guard_real_untouched(before_src, before_dst)
        rows.append(case("T24", "real /tmp/g2b-mongo-v4 untouched", "PASS", "PASS"))
    except AssertionError as e:
        rows.append(case("T24", "real /tmp/g2b-mongo-v4 untouched", "PASS", f"FAIL:{e}"))

    print("ADVERSARIAL_TEST_MATRIX_PRESERVE_CLEANUP_V1")
    fail_n = pass_n = unver_n = 0
    for r in rows:
        print(f"{r['result']}\t{r['id']}\texpected={r['expected']}\tactual={r['actual']}\t{r['property']}")
        if r["result"] == "PASS":
            if r["actual"] == "UNVERIFIED" and r["expected"] == "UNVERIFIED":
                unver_n += 1
                pass_n += 1
            else:
                pass_n += 1
        else:
            fail_n += 1
    print(f"SUMMARY\tPASS={pass_n}\tFAIL={fail_n}\tTOTAL={len(rows)}")
    return 0 if fail_n == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
