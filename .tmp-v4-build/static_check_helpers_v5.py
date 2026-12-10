#!/usr/bin/env python3
"""Static checker V5 — AST-based structural analysis for V4 helpers.

Verdicts:
  PASS       — property demonstrated statically
  FAIL       — property absent or violated
  UNVERIFIED — analyzer cannot prove the property (never promoted to PASS)
  INFO       — out-of-scope / not statically demonstrable control

Does NOT execute install, probe, meta_io, runner, or suite.
Does NOT write/modify any target file (stdout only).
Does NOT prove runtime filesystem semantics.
"""
from __future__ import annotations

import ast
import hashlib
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

ROOT = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")

# (layer, name, evidence, verdict)
results: list[tuple[str, str, str, str]] = []


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def record(layer: str, name: str, verdict: str, evidence: str) -> None:
    if verdict not in ("PASS", "FAIL", "UNVERIFIED", "INFO"):
        raise ValueError(f"bad verdict {verdict}")
    results.append((layer, name, evidence, verdict))


# ---------------------------------------------------------------------------
# AST utilities
# ---------------------------------------------------------------------------


def parse_module(src: str) -> ast.Module:
    return ast.parse(src)


def top_level_functions(tree: ast.AST) -> dict[str, ast.FunctionDef]:
    out: dict[str, ast.FunctionDef] = {}
    if not isinstance(tree, ast.Module):
        return out
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            out[node.name] = node
        elif isinstance(node, ast.AsyncFunctionDef):
            # treat as non-match for sync helpers
            continue
    return out


def get_top_function(tree: ast.AST, name: str) -> ast.FunctionDef | None:
    return top_level_functions(tree).get(name)


def attr_chain(node: ast.AST) -> str | None:
    """Return 'os.O_RDONLY' style name for Attribute chain, else None."""
    parts: list[str] = []
    cur: ast.AST | None = node
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if isinstance(cur, ast.Name):
        parts.append(cur.id)
        return ".".join(reversed(parts))
    return None


def is_os_open_call(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Call)
        and attr_chain(node.func) == "os.open"
    )


def is_os_call(node: ast.AST, name: str) -> bool:
    return isinstance(node, ast.Call) and attr_chain(node.func) == f"os.{name}"


def flag_names_in_expr(node: ast.AST) -> set[str] | None:
    """
    Collect os.O_* flag names in a bitwise-OR expression.
    Returns None if expression contains unsupported constructs.
    """
    if isinstance(node, ast.Attribute):
        chain = attr_chain(node)
        if chain and chain.startswith("os.O_"):
            return {chain.split(".")[-1]}  # O_RDONLY
        return None
    if isinstance(node, ast.Name):
        # bare name — unresolved here
        return None
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        left = flag_names_in_expr(node.left)
        right = flag_names_in_expr(node.right)
        if left is None or right is None:
            return None
        return left | right
    if isinstance(node, ast.Constant):
        # numeric literal — unsupported for flag identity
        return set()
    return None


def is_hasattr_os_flag(test: ast.AST, flag: str) -> bool:
    """True if test is hasattr(os, 'O_NOFOLLOW') style for given flag."""
    if not isinstance(test, ast.Call):
        return False
    if not isinstance(test.func, ast.Name) or test.func.id != "hasattr":
        return False
    if len(test.args) != 2:
        return False
    if not (isinstance(test.args[0], ast.Name) and test.args[0].id == "os"):
        return False
    arg1 = test.args[1]
    if isinstance(arg1, ast.Constant) and arg1.value == flag:
        return True
    return False


@dataclass
class FlagState:
    """Proven unconditional flags and flags only under hasattr guards."""

    unconditional: set[str] = field(default_factory=set)
    hasattr_guarded: set[str] = field(default_factory=set)  # e.g. O_NOFOLLOW
    unsupported: bool = False
    overwritten_clear: bool = False

    def clone(self) -> "FlagState":
        return FlagState(
            set(self.unconditional),
            set(self.hasattr_guarded),
            self.unsupported,
            self.overwritten_clear,
        )


def _apply_assign_flags(state: FlagState, value: ast.AST) -> FlagState:
    names = flag_names_in_expr(value)
    if names is None:
        # may be a Name referring to prior — handled by caller for simple cases
        if isinstance(value, ast.Name):
            # unknown alias — mark unsupported rather than invent
            st = state.clone()
            st.unsupported = True
            return st
        st = state.clone()
        st.unsupported = True
        return st
    st = FlagState()
    st.unconditional = set(names)
    return st


def _apply_augor_flags(state: FlagState, value: ast.AST, guarded: bool, guard_flag: str | None) -> FlagState:
    names = flag_names_in_expr(value)
    st = state.clone()
    if names is None:
        st.unsupported = True
        return st
    if guarded and guard_flag:
        # only add to hasattr_guarded if the names include the guard flag or any
        st.hasattr_guarded |= names
    else:
        st.unconditional |= names
    return st


@dataclass
class OpenSite:
    call: ast.Call
    fd_name: str | None
    flags_unconditional: set[str]
    flags_hasattr_guarded: set[str]
    flags_unsupported: bool
    mode_arg_present: bool
    lineno: int


@dataclass
class FuncAnalysis:
    func: ast.FunctionDef
    opens: list[OpenSite] = field(default_factory=list)
    fstat_fds: set[str] = field(default_factory=set)
    read_fds: set[str] = field(default_factory=set)
    write_all_fds: set[str] = field(default_factory=set)
    fsync_fds: set[str] = field(default_factory=set)
    close_fds: set[str] = field(default_factory=set)
    close_in_finally: set[str] = field(default_factory=set)
    has_isreg_check: bool = False
    has_identity_dev_ino: bool = False
    has_size_check: bool = False
    mentions_eexist: bool = False
    mentions_eloop: bool = False
    nested_defs: list[str] = field(default_factory=list)


def _name_of_target(t: ast.AST) -> str | None:
    return t.id if isinstance(t, ast.Name) else None


def analyze_function(func: ast.FunctionDef) -> FuncAnalysis:
    """Linear + simple if/try analysis of flag state and fd uses."""
    fa = FuncAnalysis(func=func)
    # nested defs (adversarial: must not confuse)
    for node in ast.walk(func):
        if isinstance(node, ast.FunctionDef) and node is not func:
            fa.nested_defs.append(node.name)

    # flag states keyed by variable name
    flag_vars: dict[str, FlagState] = {}

    def eval_open_flags(call: ast.Call) -> tuple[set[str], set[str], bool]:
        if len(call.args) < 2:
            return set(), set(), True
        flags_arg = call.args[1]
        # Direct expression
        direct = flag_names_in_expr(flags_arg)
        if direct is not None:
            return direct, set(), False
        # Variable reference
        if isinstance(flags_arg, ast.Name):
            st = flag_vars.get(flags_arg.id)
            if st is None:
                return set(), set(), True
            return set(st.unconditional), set(st.hasattr_guarded), st.unsupported
        return set(), set(), True

    def handle_stmt(stmt: ast.stmt, in_finally: bool = False) -> None:
        nonlocal flag_vars

        # Always harvest structural checks (S_ISREG, st_dev/ino, sizes) from this stmt
        _note_checks(stmt, fa)

        if isinstance(stmt, ast.FunctionDef):
            # skip nested function bodies for open/fd of outer
            return

        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
            tname = _name_of_target(stmt.targets[0])
            if tname and is_os_open_call(stmt.value):
                call = stmt.value
                unc, gdd, uns = eval_open_flags(call)
                mode_present = len(call.args) >= 3 or any(
                    kw.arg == "mode" for kw in call.keywords if kw.arg
                )
                fa.opens.append(
                    OpenSite(
                        call=call,
                        fd_name=tname,
                        flags_unconditional=unc,
                        flags_hasattr_guarded=gdd,
                        flags_unsupported=uns,
                        mode_arg_present=mode_present,
                        lineno=getattr(call, "lineno", -1),
                    )
                )
            elif tname and tname in ("flags", "sflags", "dflags") or (
                tname and flag_names_in_expr(stmt.value) is not None
            ):
                # treat as flag var if RHS is flag expr or known flag name
                if tname:
                    # overwrite
                    new_st = _apply_assign_flags(FlagState(), stmt.value)
                    if tname in flag_vars and flag_vars[tname].unconditional:
                        new_st.overwritten_clear = True
                    flag_vars[tname] = new_st
            elif tname and isinstance(stmt.value, ast.Name) and stmt.value.id in flag_vars:
                flag_vars[tname] = flag_vars[stmt.value.id].clone()

        if isinstance(stmt, ast.AugAssign) and isinstance(stmt.op, ast.BitOr):
            tname = _name_of_target(stmt.target)
            if tname and tname in flag_vars:
                flag_vars[tname] = _apply_augor_flags(
                    flag_vars[tname], stmt.value, guarded=False, guard_flag=None
                )
            elif tname:
                # create from aug
                st = FlagState()
                flag_vars[tname] = _apply_augor_flags(
                    st, stmt.value, guarded=False, guard_flag=None
                )

        if isinstance(stmt, ast.If):
            # hasattr-guarded flag augmentation
            guarded = False
            gflag = None
            for cand in ("O_NOFOLLOW", "O_CLOEXEC", "O_EXCL"):
                if is_hasattr_os_flag(stmt.test, cand):
                    guarded = True
                    gflag = cand
                    break
            const_bool = None
            if isinstance(stmt.test, ast.Constant) and isinstance(stmt.test.value, bool):
                const_bool = stmt.test.value

            saved = {k: v.clone() for k, v in flag_vars.items()}

            if guarded:
                for s in stmt.body:
                    if isinstance(s, ast.AugAssign) and isinstance(s.op, ast.BitOr):
                        tname = _name_of_target(s.target)
                        if tname:
                            base = flag_vars.get(tname, FlagState())
                            flag_vars[tname] = _apply_augor_flags(
                                base, s.value, guarded=True, guard_flag=gflag
                            )
                        continue
                    if isinstance(s, ast.Assign) and len(s.targets) == 1:
                        tname = _name_of_target(s.targets[0])
                        if tname:
                            handle_stmt(s)
                            if tname in flag_vars and gflag:
                                st = flag_vars[tname]
                                moved = {gflag} & st.unconditional
                                st.unconditional -= moved
                                extra = flag_names_in_expr(s.value) or set()
                                st.hasattr_guarded |= moved | extra
                            continue
                    handle_stmt(s)
                # empty else ⇒ guarded flags stay in hasattr_guarded only (correct)
                if stmt.orelse:
                    after_body = {k: v.clone() for k, v in flag_vars.items()}
                    flag_vars = {k: v.clone() for k, v in saved.items()}
                    for s in stmt.orelse:
                        handle_stmt(s)
                    merged: dict[str, FlagState] = {}
                    for k in set(after_body) | set(flag_vars):
                        a = after_body.get(k, FlagState())
                        b = flag_vars.get(k, FlagState())
                        m = FlagState()
                        m.unconditional = a.unconditional & b.unconditional
                        m.hasattr_guarded = a.hasattr_guarded
                        m.unsupported = a.unsupported or b.unsupported
                        merged[k] = m
                    flag_vars = merged
                return

            # Non-hasattr if: constant False → skip body (unreachable).
            # constant True → apply body.
            # unknown test → do NOT promote body-only flags to unconditional
            # (prevents NEG7-style false PASS on if False / opaque guards).
            if const_bool is False:
                for s in stmt.orelse:
                    handle_stmt(s)
                return
            if const_bool is True:
                for s in stmt.body:
                    handle_stmt(s)
                return

            # opaque condition: analyze body on a copy; keep only intersection
            working = {k: v.clone() for k, v in flag_vars.items()}
            saved_outer = flag_vars
            flag_vars = working
            for s in stmt.body:
                handle_stmt(s)
            after_body = {k: v.clone() for k, v in flag_vars.items()}
            flag_vars = {k: v.clone() for k, v in saved_outer.items()}
            for s in stmt.orelse:
                handle_stmt(s)
            after_else = {k: v.clone() for k, v in flag_vars.items()}
            merged2: dict[str, FlagState] = {}
            for k in set(saved_outer) | set(after_body) | set(after_else):
                base = saved_outer.get(k, FlagState())
                a = after_body.get(k, FlagState())
                b = after_else.get(k, FlagState())
                m = FlagState()
                # flags must appear in BOTH branches (or pre-existing) to be unconditional
                if stmt.orelse:
                    m.unconditional = a.unconditional & b.unconditional
                else:
                    # no else: body-only additions are not proven
                    m.unconditional = base.unconditional & a.unconditional
                # Preserve hasattr-guarded flags across subsequent opaque ifs
                m.hasattr_guarded = set(base.hasattr_guarded)
                m.unsupported = base.unsupported or a.unsupported or b.unsupported
                merged2[k] = m
            flag_vars = merged2
            return

        if isinstance(stmt, ast.Try):
            for s in stmt.body:
                handle_stmt(s)
            for h in stmt.handlers:
                # error handling presence
                for s in h.body:
                    handle_stmt(s)
                # detect EEXIST/ELOOP mentions in handler
                for n in ast.walk(h):
                    if isinstance(n, ast.Attribute) and n.attr in ("EEXIST", "ELOOP"):
                        if n.attr == "EEXIST":
                            fa.mentions_eexist = True
                        else:
                            fa.mentions_eloop = True
                    if isinstance(n, ast.Name) and n.id == "FileExistsError":
                        fa.mentions_eexist = True
            for s in stmt.finalbody:
                handle_stmt(s, in_finally=True)
            for s in stmt.orelse:
                handle_stmt(s)
            return

        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
            _note_call(stmt.value, fa, in_finally)
        if isinstance(stmt, ast.Assign):
            # already handled open; still note calls in value
            for n in ast.walk(stmt.value):
                if isinstance(n, ast.Call):
                    _note_call(n, fa, in_finally)
        # generic walk for calls in other statement types
        if not isinstance(stmt, (ast.Assign, ast.AugAssign, ast.If, ast.Try, ast.FunctionDef)):
            for n in ast.walk(stmt):
                if isinstance(n, ast.Call):
                    _note_call(n, fa, in_finally)

        # identity / size / isreg patterns via walk of this stmt
        _note_checks(stmt, fa)

    def _note_call(call: ast.Call, fa: FuncAnalysis, in_finally: bool) -> None:
        if is_os_open_call(call):
            # open not bound to name (rare)
            if not any(o.call is call for o in fa.opens):
                unc, gdd, uns = eval_open_flags(call)
                mode_present = len(call.args) >= 3
                fa.opens.append(
                    OpenSite(
                        call=call,
                        fd_name=None,
                        flags_unconditional=unc,
                        flags_hasattr_guarded=gdd,
                        flags_unsupported=uns,
                        mode_arg_present=mode_present,
                        lineno=getattr(call, "lineno", -1),
                    )
                )
            return
        if not call.args:
            return
        arg0 = call.args[0]
        fd = arg0.id if isinstance(arg0, ast.Name) else None
        if fd is None:
            return
        chain = attr_chain(call.func)
        if chain == "os.fstat":
            fa.fstat_fds.add(fd)
        elif chain == "os.read":
            fa.read_fds.add(fd)
        elif chain == "os.write":
            pass
        elif chain == "os.fsync":
            fa.fsync_fds.add(fd)
        elif chain == "os.close":
            fa.close_fds.add(fd)
            if in_finally:
                fa.close_in_finally.add(fd)
        elif isinstance(call.func, ast.Name) and call.func.id == "write_all":
            fa.write_all_fds.add(fd)

    def _note_checks(stmt: ast.stmt, fa: FuncAnalysis) -> None:
        text_bits: list[str] = []
        for n in ast.walk(stmt):
            if isinstance(n, ast.Attribute):
                if n.attr in ("st_dev", "st_ino", "st_mode", "st_size"):
                    text_bits.append(n.attr)
                if n.attr == "S_ISREG":
                    fa.has_isreg_check = True
            if isinstance(n, ast.Name) and n.id in ("SRC_IDENTITY_CHANGED", "DEP_SRC_IDENTITY_CHANGED"):
                fa.has_identity_dev_ino = True
            if isinstance(n, ast.Constant) and n.value in (
                "SRC_IDENTITY_CHANGED",
                "DEP_SRC_IDENTITY_CHANGED",
            ):
                fa.has_identity_dev_ino = True
        if "st_dev" in text_bits and "st_ino" in text_bits:
            fa.has_identity_dev_ino = True
        if "st_size" in text_bits:
            fa.has_size_check = True

    for stmt in func.body:
        handle_stmt(stmt)

    return fa


def open_has_flags(site: OpenSite, required: Iterable[str], *, allow_hasattr: bool = False) -> bool:
    have = set(site.flags_unconditional)
    if allow_hasattr:
        have |= set(site.flags_hasattr_guarded)
    return all(r in have for r in required)


def same_fd_ops(fa: FuncAnalysis, fd: str | None, need_fstat=False, need_read=False,
                need_write_all=False, need_fsync=False, need_close_finally=False) -> bool:
    if not fd:
        return False
    if need_fstat and fd not in fa.fstat_fds:
        return False
    if need_read and fd not in fa.read_fds:
        return False
    if need_write_all and fd not in fa.write_all_fds:
        return False
    if need_fsync and fd not in fa.fsync_fds:
        return False
    if need_close_finally and fd not in fa.close_in_finally:
        return False
    return True


# ---------------------------------------------------------------------------
# write_all structural check
# ---------------------------------------------------------------------------


def analyze_write_all(func: ast.FunctionDef) -> dict[str, bool]:
    has_while = False
    has_os_write = False
    has_offset = False
    has_short = False
    has_nonpos = False
    # walk
    src = ast.unparse(func) if hasattr(ast, "unparse") else ""
    for n in ast.walk(func):
        if isinstance(n, ast.While):
            has_while = True
        if isinstance(n, ast.Call) and attr_chain(n.func) == "os.write":
            has_os_write = True
        if isinstance(n, ast.Name) and n.id == "offset":
            has_offset = True
        if isinstance(n, ast.Compare):
            # n == 0 or n <= 0 or n < 0
            for op, comp in zip(n.ops, n.comparators):
                if isinstance(comp, ast.Constant) and comp.value == 0:
                    if isinstance(op, (ast.Eq, ast.LtE, ast.Lt)):
                        has_short = True
                        if isinstance(op, (ast.LtE, ast.Lt, ast.Eq)):
                            has_nonpos = True
    if "TARGET_WRITE_SHORT" in src or "WRITE_SHORT" in src:
        has_short = True
        has_nonpos = True
    return {
        "while": has_while,
        "os_write": has_os_write,
        "offset": has_offset,
        "short": has_short,
        "nonpos": has_nonpos,
    }


# ---------------------------------------------------------------------------
# High-level checks against real V4 sources
# ---------------------------------------------------------------------------


def check_install(it: str) -> None:
    tree = parse_module(it)
    # --- read_source_secure ---
    fn = get_top_function(tree, "read_source_secure")
    if fn is None:
        record("B", "install_read_source_secure", "FAIL", "top-level function missing")
        record("B", "install_read_open_nofollow", "FAIL", "function missing")
        record("B", "install_read_nofollow_fallback_info", "INFO", "N/A — function missing")
    else:
        fa = analyze_function(fn)
        if not fa.opens:
            record("B", "install_read_source_secure", "FAIL", "no os.open in function")
            record("B", "install_read_open_nofollow", "FAIL", "no os.open")
        else:
            site = fa.opens[0]
            if site.flags_unsupported:
                record(
                    "B",
                    "install_read_source_secure",
                    "UNVERIFIED",
                    f"flag expression unsupported at L{site.lineno}",
                )
            else:
                ok_rdonly = open_has_flags(site, ["O_RDONLY"], allow_hasattr=True)
                ok_fd = same_fd_ops(
                    fa, site.fd_name, need_fstat=True, need_read=True, need_close_finally=True
                )
                ok_id = fa.has_identity_dev_ino and fa.has_isreg_check
                ok_size = fa.has_size_check
                if ok_rdonly and ok_fd and ok_id and ok_size:
                    record(
                        "B",
                        "install_read_source_secure",
                        "PASS",
                        f"fd={site.fd_name} O_RDONLY fstat+read+close_finally identity+size L{site.lineno}",
                    )
                else:
                    record(
                        "B",
                        "install_read_source_secure",
                        "FAIL",
                        f"rdonly={ok_rdonly} fd_ops={ok_fd} id={ok_id} size={ok_size} unc={sorted(site.flags_unconditional)} g={sorted(site.flags_hasattr_guarded)}",
                    )

            # O_NOFOLLOW: unconditional vs hasattr-guarded
            unc_nf = "O_NOFOLLOW" in site.flags_unconditional
            g_nf = "O_NOFOLLOW" in site.flags_hasattr_guarded
            if unc_nf:
                record(
                    "B",
                    "install_read_open_nofollow",
                    "PASS",
                    "O_NOFOLLOW unconditionally in open flags",
                )
                record(
                    "B",
                    "install_read_nofollow_fallback_info",
                    "INFO",
                    "unconditional O_NOFOLLOW — no soft fallback path",
                )
            elif g_nf:
                record(
                    "B",
                    "install_read_open_nofollow",
                    "PASS",
                    "O_NOFOLLOW added under hasattr(os,'O_NOFOLLOW') and passed to os.open",
                )
                record(
                    "B",
                    "install_read_nofollow_fallback_info",
                    "INFO",
                    "NOT EQUIVALENT: without O_NOFOLLOW platform, open proceeds without NOFOLLOW",
                )
            else:
                record(
                    "B",
                    "install_read_open_nofollow",
                    "FAIL",
                    "O_NOFOLLOW not proven in flags passed to os.open",
                )
                record(
                    "B",
                    "install_read_nofollow_fallback_info",
                    "INFO",
                    "no O_NOFOLLOW path detected",
                )

    # --- open_excl_write ---
    fn = get_top_function(tree, "open_excl_write")
    if fn is None:
        record("B", "install_open_excl_nofollow", "FAIL", "function missing")
    else:
        fa = analyze_function(fn)
        if not fa.opens:
            record("B", "install_open_excl_nofollow", "FAIL", "no os.open")
        else:
            site = fa.opens[0]
            need = ["O_WRONLY", "O_CREAT", "O_EXCL"]
            ok_flags = open_has_flags(site, need, allow_hasattr=True)
            ok_nf = open_has_flags(site, ["O_NOFOLLOW"], allow_hasattr=True)
            ok_fd = same_fd_ops(
                fa,
                site.fd_name,
                need_fstat=True,
                need_write_all=True,
                need_fsync=True,
                need_close_finally=True,
            )
            ok_err = fa.mentions_eexist  # FileExistsError / EEXIST
            # ELOOP optional but expected
            if site.flags_unsupported:
                record("B", "install_open_excl_nofollow", "UNVERIFIED", "flags unsupported")
            elif ok_flags and ok_nf and ok_fd and site.mode_arg_present and fa.has_isreg_check:
                record(
                    "B",
                    "install_open_excl_nofollow",
                    "PASS",
                    f"fd={site.fd_name} CREAT|EXCL|WRONLY|+NOFOLLOW mode fstat write_all fsync close errEEXIST={ok_err} eloop={fa.mentions_eloop}",
                )
            else:
                record(
                    "B",
                    "install_open_excl_nofollow",
                    "FAIL",
                    f"flags={ok_flags} nf={ok_nf} fd={ok_fd} mode={site.mode_arg_present} isreg={fa.has_isreg_check} unc={sorted(site.flags_unconditional)} g={sorted(site.flags_hasattr_guarded)}",
                )
            if "O_NOFOLLOW" in site.flags_hasattr_guarded and "O_NOFOLLOW" not in site.flags_unconditional:
                record(
                    "B",
                    "install_excl_nofollow_fallback_info",
                    "INFO",
                    "NOT EQUIVALENT: O_NOFOLLOW only under hasattr — soft degrade possible",
                )

    # --- write_all ---
    fn = get_top_function(tree, "write_all")
    if fn is None:
        record("B", "install_write_all_loop", "FAIL", "missing")
    else:
        w = analyze_write_all(fn)
        if all(w.values()):
            record("B", "install_write_all_loop", "PASS", f"write_all structural {w}")
        else:
            record("B", "install_write_all_loop", "FAIL", f"write_all incomplete {w}")

    # textual / allowlist Layer A (same intent as V4)
    record(
        "A",
        "install_no_overwrite_strings",
        "PASS" if ("TARGET_CONFLICT" in it and "ALREADY_INSTALLED" in it) else "FAIL",
        "TARGET_CONFLICT + ALREADY_INSTALLED",
    )
    allow_m = re.search(r"ALLOWED_NAMES\s*=\s*\((.*?)\)", it, re.S)
    record(
        "B",
        "install_allowlist_tuple_contains_meta_io",
        "PASS" if (allow_m and "g2b_mongo_ro_meta_io_v4.py" in allow_m.group(1)) else "FAIL",
        "meta_io inside ALLOWED_NAMES",
    )
    record(
        "A",
        "install_allowlist_includes_meta_io",
        "PASS" if ("ALLOWED_NAMES" in it and "g2b_mongo_ro_meta_io_v4.py" in it) else "FAIL",
        "textual allowlist mention",
    )
    record(
        "A",
        "install_dst_tmp",
        "PASS" if 'DST_DIR = Path("/tmp")' in it else "FAIL",
        "DST_DIR=/tmp",
    )
    record(
        "A",
        "install_partial_note",
        "PASS" if "NOTE_PARTIAL_WRITE_RISK" in it else "FAIL",
        "partial write note",
    )
    record(
        "A",
        "install_no_src_read_bytes",
        "PASS" if "src.read_bytes()" not in it else "FAIL",
        "no Path.read_bytes on src",
    )
    record(
        "A",
        "install_no_network_imports",
        "PASS"
        if not re.search(r"\b(socket|urllib|requests|httpx|subprocess|os\.system|railway)\b", it)
        else "FAIL",
        "no network/subprocess",
    )


def check_meta_io(mt: str) -> None:
    tree = parse_module(mt)
    # require_flags fail-closed
    fn = get_top_function(tree, "require_flags")
    if fn is None:
        record("B", "meta_require_flags_fail_closed", "FAIL", "missing")
    else:
        text = ast.unparse(fn) if hasattr(ast, "unparse") else mt
        ok = "NO_ONOFOLLOW" in text and "NO_OCLOEXEC" in text
        record(
            "B",
            "meta_require_flags_fail_closed",
            "PASS" if ok else "FAIL",
            "STOP if O_NOFOLLOW/O_CLOEXEC missing",
        )

    def check_open_func(fname: str, control: str, required: list[str], **fd_needs) -> None:
        fn = get_top_function(tree, fname)
        if fn is None:
            record("B", control, "FAIL", "missing function")
            return
        fa = analyze_function(fn)
        if not fa.opens:
            record("B", control, "FAIL", "no os.open")
            return
        # pick open matching required flags best
        best = None
        for site in fa.opens:
            if open_has_flags(site, required, allow_hasattr=False):
                best = site
                break
        if best is None:
            # try any
            best = fa.opens[0]
        if best.flags_unsupported:
            record("B", control, "UNVERIFIED", "unsupported flag expr")
            return
        ok_flags = open_has_flags(best, required, allow_hasattr=False)
        ok_fd = same_fd_ops(fa, best.fd_name, **fd_needs) if fd_needs else True
        if ok_flags and ok_fd:
            record(
                "B",
                control,
                "PASS",
                f"{fname} fd={best.fd_name} flags={sorted(required)} L{best.lineno}",
            )
        else:
            record(
                "B",
                control,
                "FAIL",
                f"flags={ok_flags} fd_ops={ok_fd} unc={sorted(best.flags_unconditional)}",
            )

    check_open_func(
        "cmd_append",
        "meta_append_open_append_and_nofollow",
        ["O_APPEND", "O_NOFOLLOW"],
        need_fstat=True,
        need_write_all=True,
        need_close_finally=True,
    )
    # Explicit: O_NOFOLLOW on append open path
    fn = get_top_function(tree, "cmd_append")
    if fn:
        fa = analyze_function(fn)
        ok = any(open_has_flags(s, ["O_NOFOLLOW"], allow_hasattr=False) for s in fa.opens)
        record(
            "B",
            "meta_append_not_just_file_level_nofollow",
            "PASS" if ok else "FAIL",
            "O_NOFOLLOW on cmd_append os.open flags",
        )

    check_open_func(
        "cmd_init_meta",
        "meta_init_meta_excl_nofollow",
        ["O_CREAT", "O_EXCL", "O_NOFOLLOW"],
        need_fstat=True,
        need_close_finally=True,
    )

    fn = get_top_function(tree, "cmd_init_dir")
    if fn is None:
        record("B", "meta_init_dir_exclusive", "FAIL", "missing")
    else:
        has_mkdir = False
        mode_700 = False
        for n in ast.walk(fn):
            if isinstance(n, ast.Call) and attr_chain(n.func) == "os.mkdir":
                has_mkdir = True
                if len(n.args) >= 2 and isinstance(n.args[1], ast.Constant):
                    # 0o700 == 448 decimal; accept either form
                    if n.args[1].value in (0o700, 448):
                        mode_700 = True
        # EXISTS stop: die("META_DIR_EXISTS") present in function
        has_exists = False
        for n in ast.walk(fn):
            if isinstance(n, ast.Constant) and n.value == "META_DIR_EXISTS":
                has_exists = True
            if isinstance(n, ast.Call):
                for a in n.args:
                    if isinstance(a, ast.Constant) and a.value == "META_DIR_EXISTS":
                        has_exists = True
        ok = has_mkdir and mode_700 and has_exists
        record(
            "B",
            "meta_init_dir_exclusive",
            "PASS" if ok else "FAIL",
            f"mkdir={has_mkdir} mode0700={mode_700} EXISTS={has_exists}",
        )

    # stage-dep: two opens
    fn = get_top_function(tree, "cmd_stage_dep")
    if fn is None:
        record("B", "meta_stage_dep_secure", "FAIL", "missing")
    else:
        fa = analyze_function(fn)
        src_ok = any(open_has_flags(s, ["O_RDONLY", "O_NOFOLLOW"]) for s in fa.opens)
        dst_ok = any(open_has_flags(s, ["O_CREAT", "O_EXCL", "O_NOFOLLOW"]) for s in fa.opens)
        # distinct fds preferred
        fds = [s.fd_name for s in fa.opens if s.fd_name]
        distinct = len(set(fds)) >= 2 if len(fds) >= 2 else False
        id_ok = fa.has_identity_dev_ino
        if src_ok and dst_ok and distinct and id_ok:
            record(
                "B",
                "meta_stage_dep_secure",
                "PASS",
                f"src+dst opens distinct_fds={distinct} identity",
            )
        elif src_ok and dst_ok and id_ok:
            record(
                "B",
                "meta_stage_dep_secure",
                "UNVERIFIED",
                "flags ok but distinct fd binding not proven",
            )
        else:
            record(
                "B",
                "meta_stage_dep_secure",
                "FAIL",
                f"src={src_ok} dst={dst_ok} distinct={distinct} id={id_ok}",
            )

    record(
        "A",
        "meta_no_network",
        "PASS"
        if not re.search(r"\b(socket|urllib|requests|subprocess|railway|mongosh)\b", mt)
        else "FAIL",
        "no remote imports/commands",
    )
    record(
        "A",
        "meta_paths_fixed",
        "PASS" if ('"/tmp/g2b-mongo-v4"' in mt and "probe_debug_meta.txt" in mt) else "FAIL",
        "fixed OUT_DIR/meta path strings",
    )


def check_probe(pt: str) -> None:
    record("A", "probe_no_set_x", "PASS" if "set -x" not in pt else "FAIL", "no xtrace")
    record(
        "A",
        "probe_strict",
        "PASS" if "set -Eeuo pipefail" in pt else "FAIL",
        "strict mode",
    )
    record(
        "A",
        "probe_uses_meta_io_helper",
        "PASS"
        if ("g2b_mongo_ro_meta_io_v4.py" in pt and "meta_io " in pt.replace("meta_io()", " "))
        else "FAIL",
        "helper invoked",
    )
    record(
        "B",
        "probe_meta_io_command_sequence",
        "PASS"
        if (
            "meta_io init-dir" in pt
            and "meta_io init-meta" in pt
            and "meta_io stage-dep" in pt
            and "meta_append" in pt
            and "meta_io append" in pt
        )
        else "FAIL",
        "init-dir/meta/stage-dep/append",
    )
    record(
        "A",
        "probe_no_bash_meta_path_write",
        "PASS"
        if (
            '>>"$OUT_META"' not in pt
            and "exec {META_FD}" not in pt
            and ': >"$OUT_META"' not in pt
        )
        else "FAIL",
        "no bash >> / exec FD / truncate on OUT_META",
    )
    record(
        "B",
        "probe_staged_dep_paths",
        "PASS"
        if (
            "stdin_probe_staged.js" in pt
            and "scrub_staged.py" in pt
            and 'PROBE_JS=/tmp/g2b-mongo-v4/stdin_probe_staged.js' in pt
            and 'SCRUB_PY=/tmp/g2b-mongo-v4/scrub_staged.py' in pt
            and "stage-dep" in pt
        )
        else "FAIL",
        "staged paths + stage-dep",
    )
    record(
        "B",
        "probe_uses_staged_not_src_for_mongosh",
        "PASS"
        if (
            'mongosh --nodb --quiet --file "$PROBE_JS"' in pt
            and "PROBE_JS_SRC" in pt
            and 'python3 "$SCRUB_PY"' in pt
            and "SCRUB_PY_SRC" in pt
            and '--file "$PROBE_JS_SRC"' not in pt
            and 'python3 "$SCRUB_PY_SRC"' not in pt
        )
        else "FAIL",
        "mongosh/scrub use staged vars",
    )
    record("A", "probe_nodb", "PASS" if pt.count("--nodb") >= 2 else "FAIL", ">=2 --nodb")
    record(
        "A",
        "probe_no_runner_agg",
        "PASS" if ("run_v4.sh" not in pt and "agg_v4" not in pt) else "FAIL",
        "no runner/agg",
    )
    pt_code = "\n".join(ln for ln in pt.splitlines() if not ln.strip().startswith("#"))
    record(
        "A",
        "probe_no_railway_uri",
        "PASS"
        if ("railway" not in pt_code.lower() and "mongodb://" not in pt_code)
        else "FAIL",
        "no railway/uri in executable lines",
    )
    record(
        "INFO_DOC",
        "probe_shell_semantic_limit",
        "INFO",
        "shell checks are structured textual — not a bash semantic proof",
    )


def check_deps(st: str, jt: str) -> None:
    record(
        "A",
        "probe_js_marker_only",
        "PASS" if jt.strip() == 'print("G2B_STDIN_PROBE_OK");' else "FAIL",
        "exact marker",
    )
    record(
        "A",
        "scrub_prudence_markers",
        "PASS" if ("REDACTED_LINE" in st and "reject_unknown" in st) else "FAIL",
        "prudence markers",
    )
    record(
        "A",
        "scrub_no_universal_claim",
        "PASS" if "universal" not in st.lower() else "FAIL",
        "no universal claim",
    )


def check_layer_c() -> None:
    record("C", "runtime_fs_races", "INFO", "NOT PROVEN STATICALLY — needs runtime")
    record("C", "mongosh_live_behavior", "INFO", "NOT PROVEN STATICALLY — needs runtime")
    record("C", "secret_absence_universal", "INFO", "NOT PROVEN — scrub is prudence only")
    record("C", "production_authorization", "INFO", "NOT IN SCOPE — HOLD")


# ---------------------------------------------------------------------------
# Public API for adversarial unit tests
# ---------------------------------------------------------------------------


def analyze_source_function(src: str, func_name: str) -> FuncAnalysis | None:
    tree = parse_module(src)
    fn = get_top_function(tree, func_name)
    if fn is None:
        return None
    return analyze_function(fn)


def prove_open_flags(src: str, func_name: str, required: list[str], *, allow_hasattr: bool = False) -> str:
    """Return PASS/FAIL/UNVERIFIED for required flags on first os.open."""
    fa = analyze_source_function(src, func_name)
    if fa is None or not fa.opens:
        return "FAIL"
    site = fa.opens[0]
    if site.flags_unsupported:
        return "UNVERIFIED"
    return "PASS" if open_has_flags(site, required, allow_hasattr=allow_hasattr) else "FAIL"


def prove_fd_chain(
    src: str,
    func_name: str,
    *,
    need_fstat: bool = False,
    need_read: bool = False,
    need_write_all: bool = False,
    need_fsync: bool = False,
    need_close_finally: bool = False,
) -> str:
    fa = analyze_source_function(src, func_name)
    if fa is None or not fa.opens:
        return "FAIL"
    site = fa.opens[0]
    if same_fd_ops(
        fa,
        site.fd_name,
        need_fstat=need_fstat,
        need_read=need_read,
        need_write_all=need_write_all,
        need_fsync=need_fsync,
        need_close_finally=need_close_finally,
    ):
        return "PASS"
    return "FAIL"


def nofollow_classification(src: str, func_name: str) -> str:
    """
    Returns:
      UNCONDITIONAL | HASATTR_GUARDED | ABSENT | UNVERIFIED
    HASATTR_GUARDED must NOT be treated as equivalent to Linux hard NOFOLLOW.
    """
    fa = analyze_source_function(src, func_name)
    if fa is None or not fa.opens:
        return "ABSENT"
    site = fa.opens[0]
    if site.flags_unsupported:
        return "UNVERIFIED"
    if "O_NOFOLLOW" in site.flags_unconditional:
        return "UNCONDITIONAL"
    if "O_NOFOLLOW" in site.flags_hasattr_guarded:
        return "HASATTR_GUARDED"
    return "ABSENT"


# ---------------------------------------------------------------------------
# CLI main
# ---------------------------------------------------------------------------


def _emit_summary() -> None:
    print("HASHES")
    for name in (
        "install_lf.py",
        "probe_debug.sh",
        "g2b_mongo_ro_scrub_v4.py",
        "g2b_mongo_ro_stdin_probe_v4.js",
        "g2b_mongo_ro_meta_io_v4.py",
        "static_check_helpers_v4.py",
        "static_check_helpers_v5.py",
    ):
        p = ROOT / name
        if p.is_file():
            print(f"{sha(p)}  {p}")

    print("MATRIX")
    pass_n = fail_n = info_n = unver_n = 0
    for layer, name, evidence, verdict in results:
        print(f"{verdict}\t{layer}\t{name}\t{evidence}")
        if verdict == "PASS":
            pass_n += 1
        elif verdict == "FAIL":
            fail_n += 1
        elif verdict == "UNVERIFIED":
            unver_n += 1
        else:
            info_n += 1

    verified = pass_n + fail_n
    print(
        f"SUMMARY\tPASS={pass_n}\tFAIL={fail_n}\tUNVERIFIED={unver_n}\tINFO={info_n}\t"
        f"VERIFIED_CONTROLS={verified}"
    )
    print("NOTE\tA=textual B=structural_AST C=INFO_not_proven")
    print("NOTE\tUNVERIFIED_never_counts_as_PASS")
    print("NOTE\tINFO_items_do_not_count_as_PASS_or_verified_controls")
    print("NOTE\thasattr_O_NOFOLLOW_is_not_equivalent_to_unconditional_Linux_protection")
    print("VERDICT_CAP\tPASS_STATICO_CON_LIMITAZIONI_RUNTIME_NON_VERIFICATO")


def main() -> int:
    install = ROOT / "install_lf.py"
    probe = ROOT / "probe_debug.sh"
    scrub = ROOT / "g2b_mongo_ro_scrub_v4.py"
    js = ROOT / "g2b_mongo_ro_stdin_probe_v4.js"
    meta_io = ROOT / "g2b_mongo_ro_meta_io_v4.py"

    missing = [p.name for p in (install, probe, scrub, js, meta_io) if not p.is_file()]
    if missing:
        record("A", "required_files_present", "FAIL", f"missing={missing}")
        _emit_summary()
        return 1
    record("A", "required_files_present", "PASS", "install,probe,scrub,js,meta_io present")

    it = install.read_text(encoding="utf-8")
    pt = probe.read_text(encoding="utf-8")
    st = scrub.read_text(encoding="utf-8")
    jt = js.read_text(encoding="utf-8")
    mt = meta_io.read_text(encoding="utf-8")

    check_install(it)
    check_meta_io(mt)
    check_probe(pt)
    check_deps(st, jt)
    check_layer_c()

    _emit_summary()
    fails = sum(1 for *_, v in results if v == "FAIL")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
