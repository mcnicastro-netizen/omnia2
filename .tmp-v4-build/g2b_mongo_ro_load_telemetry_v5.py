#!/usr/bin/env python3
"""G2-B load-branch telemetry + gate V5 (fail-closed).

Library + CLI for isolated fixture tests and probe_debug_v5.sh.

Does NOT invoke mongosh. Never persists raw mongosh streams.
Distinguishes residual root-cause classes A/B/C via raw-vs-scrubbed
boolean markers and byte counts only (no raw content logging).
"""
from __future__ import annotations

import argparse
import errno
import os
import re
import stat
import sys
from dataclasses import dataclass
from typing import Callable

MARKER = "G2B_STDIN_PROBE_OK"
MARKER_BYTES = MARKER.encode("utf-8")

ALLOWED_SCRUB_NAMES = frozenset({"load_stdout.scrub", "load_stderr.scrub"})
PRODUCTION_OUT_DIR = "/tmp/g2b-mongo-v4"
PRODUCTION_META = "/tmp/g2b-mongo-v4/probe_debug_meta.txt"

# Telemetry lines: key=value with tightly constrained values only.
_TELEMETRY_LINE = re.compile(
    r"^(load_rc=-?[0-9]+|"
    r"load_raw_stdout_bytes=[0-9]+|"
    r"load_raw_stderr_bytes=[0-9]+|"
    r"load_stdout_scrubbed_bytes=[0-9]+|"
    r"load_stderr_scrubbed_bytes=[0-9]+|"
    r"load_marker_raw_stdout=(yes|no)|"
    r"load_marker_raw_stderr=(yes|no)|"
    r"load_marker_stdout=(yes|no)|"
    r"load_marker_stderr=(yes|no)|"
    r"load_root_cause_class=(A|B|C|OK|OTHER)|"
    r"load_acquire_ok=(yes|no)|"
    r"load_scrub_ok=(yes|no)|"
    r"load_diag_persist=(yes|no|skip)|"
    r"load_verdict=[A-Z0-9_]+)$"
)


class TelemetryError(Exception):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def yn(flag: bool) -> str:
    return "yes" if flag else "no"


def marker_present(data: bytes) -> bool:
    """Substring search equivalent to grep -q; works for LF and CRLF framing."""
    return MARKER_BYTES in data


def classify_root_cause(
    *,
    marker_raw_stdout: bool,
    marker_raw_stderr: bool,
    marker_stdout: bool,
    marker_stderr: bool,
) -> str:
    if marker_stdout:
        return "OK"
    # C: marker only on stderr (scrubbed or raw)
    if (marker_stderr or marker_raw_stderr) and not marker_stdout:
        return "C"
    # B: present in raw stdout, absent after scrub
    if marker_raw_stdout and not marker_stdout:
        return "B"
    # A: absent already in raw stdout (and not a stderr-only case)
    if not marker_raw_stdout and not marker_stdout:
        return "A"
    return "OTHER"


@dataclass(frozen=True)
class EvalResult:
    verdict: str
    root_cause_class: str
    load_rc: int
    load_raw_stdout_bytes: int
    load_raw_stderr_bytes: int
    load_stdout_scrubbed_bytes: int
    load_stderr_scrubbed_bytes: int
    load_marker_raw_stdout: str
    load_marker_raw_stderr: str
    load_marker_stdout: str
    load_marker_stderr: str
    load_acquire_ok: str
    load_scrub_ok: str
    load_diag_persist: str
    scrubbed_stdout: bytes
    scrubbed_stderr: bytes

    def telemetry_lines(self) -> list[str]:
        lines = [
            f"load_rc={self.load_rc}",
            f"load_raw_stdout_bytes={self.load_raw_stdout_bytes}",
            f"load_raw_stderr_bytes={self.load_raw_stderr_bytes}",
            f"load_stdout_scrubbed_bytes={self.load_stdout_scrubbed_bytes}",
            f"load_stderr_scrubbed_bytes={self.load_stderr_scrubbed_bytes}",
            f"load_marker_raw_stdout={self.load_marker_raw_stdout}",
            f"load_marker_raw_stderr={self.load_marker_raw_stderr}",
            f"load_marker_stdout={self.load_marker_stdout}",
            f"load_marker_stderr={self.load_marker_stderr}",
            f"load_root_cause_class={self.root_cause_class}",
            f"load_acquire_ok={self.load_acquire_ok}",
            f"load_scrub_ok={self.load_scrub_ok}",
            f"load_diag_persist={self.load_diag_persist}",
            f"load_verdict={self.verdict}",
        ]
        for line in lines:
            if not _TELEMETRY_LINE.match(line):
                raise TelemetryError("TELEMETRY_LINE_INVALID")
        return lines


def require_flags() -> None:
    for name in ("O_NOFOLLOW", "O_CLOEXEC", "O_EXCL"):
        if not hasattr(os, name):
            raise TelemetryError(f"NO_{name}")


def _reject_traversal(path: str) -> None:
    if ".." in path.split(os.sep) or ".." in path.split("/"):
        raise TelemetryError("PATH_TRAVERSAL")
    if "\x00" in path:
        raise TelemetryError("PATH_NUL")


def validate_out_dir(out_dir: str, *, production: bool) -> str:
    _reject_traversal(out_dir)
    if production and out_dir != PRODUCTION_OUT_DIR:
        raise TelemetryError("OUT_DIR_REJECT")
    if not os.path.isabs(out_dir):
        raise TelemetryError("OUT_DIR_NOT_ABS")
    try:
        st = os.lstat(out_dir)
    except FileNotFoundError as e:
        raise TelemetryError("OUT_DIR_MISSING") from e
    except OSError as e:
        raise TelemetryError("OUT_DIR_LSTAT_FAIL") from e
    if stat.S_ISLNK(st.st_mode):
        raise TelemetryError("OUT_DIR_SYMLINK")
    if not stat.S_ISDIR(st.st_mode):
        raise TelemetryError("OUT_DIR_NOT_DIR")
    real = os.path.realpath(out_dir)
    if production and real != PRODUCTION_OUT_DIR:
        raise TelemetryError("OUT_DIR_REALPATH_REJECT")
    return real


def validate_meta_path(meta_path: str, out_dir_real: str, *, production: bool) -> str:
    _reject_traversal(meta_path)
    if not os.path.isabs(meta_path):
        raise TelemetryError("META_NOT_ABS")
    if production and meta_path != PRODUCTION_META:
        raise TelemetryError("META_PATH_REJECT")
    real = os.path.realpath(meta_path)
    prefix = out_dir_real.rstrip(os.sep) + os.sep
    if not real.startswith(prefix):
        raise TelemetryError("META_OUTSIDE_OUT_DIR")
    if os.path.basename(real) != "probe_debug_meta.txt":
        raise TelemetryError("META_NAME_REJECT")
    return real


def read_regular_file(path: str) -> bytes:
    require_flags()
    _reject_traversal(path)
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC
    try:
        fd = os.open(path, flags)
    except OSError as e:
        if e.errno == getattr(errno, "ELOOP", -1):
            raise TelemetryError("ACQUIRE_SYMLINK") from e
        raise TelemetryError("ACQUIRE_OPEN_FAIL") from e
    try:
        st1 = os.fstat(fd)
        if not stat.S_ISREG(st1.st_mode):
            raise TelemetryError("ACQUIRE_NOT_REGULAR")
        chunks: list[bytes] = []
        total = 0
        while True:
            block = os.read(fd, 1024 * 1024)
            if block == b"":
                break
            chunks.append(block)
            total += len(block)
            if total > st1.st_size + 1024 * 1024:
                raise TelemetryError("ACQUIRE_SIZE_ANOMALY")
        data = b"".join(chunks)
        st2 = os.fstat(fd)
        if (st1.st_dev, st1.st_ino) != (st2.st_dev, st2.st_ino):
            raise TelemetryError("ACQUIRE_IDENTITY_CHANGED")
        if len(data) != st2.st_size:
            raise TelemetryError("ACQUIRE_SIZE_CHANGED")
        return data
    finally:
        os.close(fd)


def write_all(fd: int, data: bytes) -> None:
    view = memoryview(data)
    offset = 0
    while offset < len(data):
        try:
            n = os.write(fd, view[offset:])
        except OSError as e:
            raise TelemetryError("WRITE_FAILED") from e
        if n <= 0:
            raise TelemetryError("WRITE_SHORT")
        offset += n


def append_meta_line(meta_path: str, line: str) -> None:
    require_flags()
    if "\n" in line or "\r" in line:
        raise TelemetryError("META_LINE_INVALID")
    if not _TELEMETRY_LINE.match(line):
        raise TelemetryError("META_LINE_REJECT")
    flags = os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW | os.O_CLOEXEC
    try:
        fd = os.open(meta_path, flags)
    except OSError as e:
        if e.errno == getattr(errno, "ELOOP", -1):
            raise TelemetryError("META_SYMLINK") from e
        raise TelemetryError("META_OPEN_FAIL") from e
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise TelemetryError("META_NOT_REGULAR")
        write_all(fd, (line + "\n").encode("utf-8"))
        os.fsync(fd)
    finally:
        os.close(fd)


def persist_scrubbed_file(out_dir_real: str, name: str, data: bytes) -> None:
    require_flags()
    if name not in ALLOWED_SCRUB_NAMES:
        raise TelemetryError("DIAG_NAME_REJECT")
    dest = os.path.join(out_dir_real, name)
    _reject_traversal(dest)
    real_dest_parent = os.path.realpath(out_dir_real)
    # Pre-check: refuse if path exists (file or symlink)
    try:
        os.lstat(dest)
        raise TelemetryError("DIAG_EXISTS")
    except FileNotFoundError:
        pass
    except TelemetryError:
        raise
    except OSError as e:
        raise TelemetryError("DIAG_LSTAT_FAIL") from e

    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC
    try:
        fd = os.open(dest, flags, 0o600)
    except FileExistsError as e:
        raise TelemetryError("DIAG_EXISTS") from e
    except OSError as e:
        if e.errno in (errno.EEXIST, getattr(errno, "ELOOP", -1)):
            raise TelemetryError("DIAG_EXISTS_OR_SYMLINK") from e
        raise TelemetryError("DIAG_OPEN_FAIL") from e
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise TelemetryError("DIAG_NOT_REGULAR")
        write_all(fd, data)
        os.fsync(fd)
        st2 = os.fstat(fd)
        if st2.st_size != len(data):
            raise TelemetryError("DIAG_SIZE_MISMATCH")
        # identity: still same inode
        if (st.st_dev, st.st_ino) != (st2.st_dev, st2.st_ino):
            raise TelemetryError("DIAG_IDENTITY_CHANGED")
    finally:
        os.close(fd)
    # path must remain under out_dir
    real_dest = os.path.realpath(dest)
    prefix = real_dest_parent.rstrip(os.sep) + os.sep
    if not real_dest.startswith(prefix):
        raise TelemetryError("DIAG_OUTSIDE_OUT_DIR")


def default_scrub_fn_from_module(scrub_py_path: str) -> Callable[[bytes], bytes]:
    """Load scrub_text from a scrubber .py path without executing main()."""
    import importlib.util

    _reject_traversal(scrub_py_path)
    spec = importlib.util.spec_from_file_location("_g2b_scrub_v5_dep", scrub_py_path)
    if spec is None or spec.loader is None:
        raise TelemetryError("SCRUB_LOAD_FAIL")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "scrub_text"):
        raise TelemetryError("SCRUB_API_MISSING")

    def _scrub(raw: bytes) -> bytes:
        try:
            text = raw.decode("utf-8", errors="replace")
        except Exception as e:
            raise TelemetryError("SCRUB_DECODE_FAIL") from e
        scrubbed, ok = mod.scrub_text(text, reject_unknown=False)
        if not ok:
            raise TelemetryError("SCRUB_REJECT")
        out = scrubbed.encode("utf-8")
        if out and not out.endswith(b"\n"):
            out += b"\n"
        return out

    return _scrub


def evaluate_load_streams(
    *,
    rc: int,
    raw_stdout: bytes,
    raw_stderr: bytes,
    scrub_fn: Callable[[bytes], bytes],
    out_dir: str | None = None,
    meta_path: str | None = None,
    production: bool = False,
    persist_scrubbed: bool = True,
    meta_append_fn: Callable[[str], None] | None = None,
) -> EvalResult:
    """Full load-branch post-capture evaluation.

    Gate: PASS only if rc==0 AND marker in scrubbed stdout.
    Marker only on stderr => FAIL (never PASS).
    Telemetry write failures raise TelemetryError (STOP) — never convert FAIL to PASS.
    """
    acquire_ok = True
    m_raw_out = marker_present(raw_stdout)
    m_raw_err = marker_present(raw_stderr)

    try:
        scrubbed_out = scrub_fn(raw_stdout)
        scrubbed_err = scrub_fn(raw_stderr)
        scrub_ok = True
    except TelemetryError:
        raise
    except Exception as e:
        raise TelemetryError("SCRUB_FAIL") from e

    m_out = marker_present(scrubbed_out)
    m_err = marker_present(scrubbed_err)
    root = classify_root_cause(
        marker_raw_stdout=m_raw_out,
        marker_raw_stderr=m_raw_err,
        marker_stdout=m_out,
        marker_stderr=m_err,
    )

    if rc != 0:
        verdict = "FAIL_LOAD_RC"
    elif m_out:
        verdict = "PASS_GATE"
    else:
        verdict = "FAIL_LOAD_MARKER"

    diag_persist = "skip"
    if persist_scrubbed:
        if out_dir is None:
            raise TelemetryError("OUT_DIR_REQUIRED")
        out_real = validate_out_dir(out_dir, production=production)
        try:
            persist_scrubbed_file(out_real, "load_stdout.scrub", scrubbed_out)
            persist_scrubbed_file(out_real, "load_stderr.scrub", scrubbed_err)
            diag_persist = "yes"
        except TelemetryError:
            # Fail-closed: cannot silently skip when persist requested
            raise

    result = EvalResult(
        verdict=verdict,
        root_cause_class=root if verdict != "PASS_GATE" else "OK",
        load_rc=rc,
        load_raw_stdout_bytes=len(raw_stdout),
        load_raw_stderr_bytes=len(raw_stderr),
        load_stdout_scrubbed_bytes=len(scrubbed_out),
        load_stderr_scrubbed_bytes=len(scrubbed_err),
        load_marker_raw_stdout=yn(m_raw_out),
        load_marker_raw_stderr=yn(m_raw_err),
        load_marker_stdout=yn(m_out),
        load_marker_stderr=yn(m_err),
        load_acquire_ok=yn(acquire_ok),
        load_scrub_ok=yn(scrub_ok),
        load_diag_persist=diag_persist,
        scrubbed_stdout=scrubbed_out,
        scrubbed_stderr=scrubbed_err,
    )

    # Meta append — failures are STOP, and must not flip verdict to PASS
    lines = result.telemetry_lines()
    if meta_append_fn is not None:
        for line in lines:
            meta_append_fn(line)
    elif meta_path is not None:
        if out_dir is None:
            raise TelemetryError("OUT_DIR_REQUIRED")
        out_real = validate_out_dir(out_dir, production=production)
        meta_real = validate_meta_path(meta_path, out_real, production=production)
        for line in lines:
            append_meta_line(meta_real, line)

    return result


def emit_probe_messages(verdict: str) -> int:
    """Print allowlisted probe messages; return process exit code."""
    if verdict == "PASS_GATE":
        print("PROBE_LOAD_OK")
        return 0
    if verdict == "FAIL_LOAD_RC":
        print("FAIL:PROBE_LOAD_RC")
        print("STOP:PROBE_LOAD_FAIL")
        return 1
    if verdict == "FAIL_LOAD_MARKER":
        print("FAIL:PROBE_LOAD_MARKER")
        print("STOP:PROBE_LOAD_FAIL")
        return 1
    print(f"STOP:{verdict}")
    return 1


def cmd_evaluate(args: argparse.Namespace) -> int:
    production = bool(args.production)
    try:
        raw_out = read_regular_file(args.raw_stdout)
        raw_err = read_regular_file(args.raw_stderr)
    except TelemetryError as e:
        print(f"STOP:{e.code}")
        return 1

    try:
        scrub_fn = default_scrub_fn_from_module(args.scrub_py)
    except TelemetryError as e:
        print(f"STOP:{e.code}")
        return 1

    try:
        result = evaluate_load_streams(
            rc=int(args.rc),
            raw_stdout=raw_out,
            raw_stderr=raw_err,
            scrub_fn=scrub_fn,
            out_dir=args.out_dir,
            meta_path=args.meta,
            production=production,
            persist_scrubbed=not args.no_persist_scrubbed,
        )
    except TelemetryError as e:
        print(f"STOP:{e.code}")
        return 1

    return emit_probe_messages(result.verdict)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="G2-B load telemetry V5")
    sub = p.add_subparsers(dest="cmd", required=True)
    ev = sub.add_parser("evaluate", help="Evaluate captured load streams")
    ev.add_argument("--rc", required=True)
    ev.add_argument("--raw-stdout", required=True)
    ev.add_argument("--raw-stderr", required=True)
    ev.add_argument("--scrub-py", required=True)
    ev.add_argument("--out-dir", required=True)
    ev.add_argument("--meta", required=True)
    ev.add_argument("--production", action="store_true")
    ev.add_argument("--no-persist-scrubbed", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.cmd == "evaluate":
        return cmd_evaluate(args)
    print("STOP:USAGE")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
