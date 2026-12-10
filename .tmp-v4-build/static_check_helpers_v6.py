#!/usr/bin/env python3
"""Static checker V6 — conservative OpenSite-versioned analysis for G2-B helpers.

Fixes V5 false-PASS classes:
  P0-A FD identity per open (no name-only inheritance across reopen)
  P0-B operation order (close-before-IO fails)
  P0-C path-conservative must vs conditional ops
  P0-D cleanup association
  P0-E unsupported forms → UNVERIFIED (never PASS)
  P0-F ELOOP via errno.ELOOP and getattr(errno,\"ELOOP\",...)

Verdicts: PASS | FAIL | UNVERIFIED | INFO
Exit: 0 all critical PASS; 1 critical FAIL; 2 critical UNVERIFIED / incomplete

Does NOT execute install/probe/meta_io/runner/suite.
Does NOT modify targets (stdout only).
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

# (layer, name, evidence, verdict, critical: bool)
results: list[tuple[str, str, str, str, bool]] = []

# Controls whose FAIL/UNVERIFIED block overall PASS / force non-zero exit
CRITICAL_NAMES = {
    "required_files_present",
    "install_read_source_secure",
    "install_read_open_nofollow",
    "install_open_excl_nofollow",
    "install_write_all_loop",
    "meta_append_open_append_and_nofollow",
    "meta_init_meta_excl_nofollow",
    "meta_init_dir_exclusive",
    "meta_stage_dep_secure",
    "meta_require_flags_fail_closed",
    "probe_no_bash_meta_path_write",
    "probe_uses_staged_not_src_for_mongosh",
    "probe_meta_io_command_sequence",
}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def record(layer: str, name: str, verdict: str, evidence: str, *, critical: bool = False) -> None:
    if verdict not in ("PASS", "FAIL", "UNVERIFIED", "INFO"):
        raise ValueError(verdict)
    if name in CRITICAL_NAMES:
        critical = True
    results.append((layer, name, evidence, verdict, critical))


# ---------------------------------------------------------------------------
# AST helpers
# ---------------------------------------------------------------------------


def attr_chain(node: ast.AST) -> str | None:
    parts: list[str] = []
    cur: ast.AST | None = node
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if isinstance(cur, ast.Name):
        parts.append(cur.id)
        return ".".join(reversed(parts))
    return None


def flag_names_in_expr(node: ast.AST) -> set[str] | None:
    if isinstance(node, ast.Attribute):
        chain = attr_chain(node)
        if chain and chain.startswith("os.O_"):
            return {chain.split(".")[-1]}
        return None
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        left = flag_names_in_expr(node.left)
        right = flag_names_in_expr(node.right)
        if left is None or right is None:
            return None
        return left | right
    if isinstance(node, ast.Constant):
        return set()
    if isinstance(node, ast.Name):
        return None
    return None


def is_hasattr_os_flag(test: ast.AST, flag: str) -> bool:
    if not isinstance(test, ast.Call):
        return False
    if not (isinstance(test.func, ast.Name) and test.func.id == "hasattr"):
        return False
    if len(test.args) != 2:
        return False
    if not (isinstance(test.args[0], ast.Name) and test.args[0].id == "os"):
        return False
    a1 = test.args[1]
    return isinstance(a1, ast.Constant) and a1.value == flag


def is_os_open_attr(func: ast.AST) -> bool:
    return attr_chain(func) == "os.open"


@dataclass
class FlagState:
    unconditional: set[str] = field(default_factory=set)
    hasattr_guarded: set[str] = field(default_factory=set)
    unsupported: bool = False
    reason: str = ""

    def clone(self) -> "FlagState":
        return FlagState(set(self.unconditional), set(self.hasattr_guarded), self.unsupported, self.reason)


@dataclass
class OpenRec:
    oid: int
    unc: set[str]
    guarded: set[str]
    unsupported: bool
    reason: str
    mode: bool
    lineno: int
    # (op, seq, must) must=False ⇒ only conditional / non-guaranteed
    ops: list[tuple[str, int, bool]] = field(default_factory=list)
    eloop: bool = False
    eexist: bool = False
    has_isreg: bool = False
    has_identity: bool = False
    has_size: bool = False

    def must_ops(self) -> list[tuple[str, int]]:
        return [(n, s) for n, s, m in self.ops if m]

    def all_op_names(self) -> set[str]:
        return {n for n, _, _ in self.ops}


@dataclass
class Binding:
    """Variable → current open identity (or unverifiable)."""

    oid: int | None = None
    unverifiable: bool = False
    reason: str = ""


@dataclass
class FuncAnalysis:
    opens: dict[int, OpenRec] = field(default_factory=dict)
    nested_defs: list[str] = field(default_factory=list)
    global_unsupported: list[str] = field(default_factory=list)
    eloop_any: bool = False
    eexist_any: bool = False
    # function-level checks harvested
    has_isreg: bool = False
    has_identity: bool = False
    has_size: bool = False


def top_functions(tree: ast.Module) -> dict[str, ast.FunctionDef]:
    out: dict[str, ast.FunctionDef] = {}
    for n in tree.body:
        if isinstance(n, ast.FunctionDef):
            out[n.name] = n
    return out


def get_top(tree: ast.Module, name: str) -> ast.FunctionDef | None:
    return top_functions(tree).get(name)


# ---------------------------------------------------------------------------
# Core analyzer
# ---------------------------------------------------------------------------


def analyze_function(func: ast.FunctionDef) -> FuncAnalysis:
    fa = FuncAnalysis()
    for n in ast.walk(func):
        if isinstance(n, ast.FunctionDef) and n is not func:
            fa.nested_defs.append(n.name)

    flag_vars: dict[str, FlagState] = {}
    bindings: dict[str, Binding] = {}
    open_aliases: set[str] = set()  # names assigned from os.open attribute
    next_oid = 1
    seq = 0

    def bump() -> int:
        nonlocal seq
        seq += 1
        return seq

    def eval_flags_from_call(call: ast.Call) -> tuple[set[str], set[str], bool, str, bool]:
        """Returns unc, guarded, unsupported, reason, mode_present."""
        flags_node = None
        mode = len(call.args) >= 3
        if len(call.args) >= 2:
            flags_node = call.args[1]
        for kw in call.keywords:
            if kw.arg == "flags":
                flags_node = kw.value
            if kw.arg == "mode":
                mode = True
        if flags_node is None:
            return set(), set(), True, "open_missing_flags_arg", mode
        direct = flag_names_in_expr(flags_node)
        if direct is not None:
            return direct, set(), False, "", mode
        if isinstance(flags_node, ast.Name):
            st = flag_vars.get(flags_node.id)
            if st is None:
                return set(), set(), True, f"unknown_flags_var:{flags_node.id}", mode
            if st.unsupported:
                return set(), set(), True, st.reason or "flags_unsupported", mode
            return set(st.unconditional), set(st.hasattr_guarded), False, "", mode
        return set(), set(), True, "unsupported_flags_expr", mode

    def bind_open(name: str | None, call: ast.Call, *, via_alias: bool) -> OpenRec:
        nonlocal next_oid
        unc, gdd, uns, reason, mode = eval_flags_from_call(call)
        if via_alias:
            uns = True
            reason = "os_open_alias"
        oid = next_oid
        next_oid += 1
        rec = OpenRec(
            oid=oid,
            unc=unc,
            guarded=gdd,
            unsupported=uns,
            reason=reason,
            mode=mode,
            lineno=getattr(call, "lineno", -1),
        )
        fa.opens[oid] = rec
        if name:
            bindings[name] = Binding(oid=oid)
        rec.ops.append(("OPEN", bump(), True))
        return rec

    def resolve_fd_arg(arg: ast.AST) -> Binding:
        if isinstance(arg, ast.Name):
            b = bindings.get(arg.id)
            if b is None:
                return Binding(unverifiable=True, reason=f"unbound_fd:{arg.id}")
            return b
        return Binding(unverifiable=True, reason="non_name_fd_arg")

    def add_op(b: Binding, op: str, *, must: bool) -> None:
        if b.unverifiable or b.oid is None:
            fa.global_unsupported.append(f"{op}:{b.reason or 'no_oid'}")
            return
        rec = fa.opens.get(b.oid)
        if rec is None:
            return
        # If already closed with a must CLOSE, later I/O is recorded but prove() will FAIL order
        rec.ops.append((op, bump(), must))

    def harvest_checks(stmt: ast.AST, rec: OpenRec | None = None) -> None:
        for n in ast.walk(stmt):
            if isinstance(n, ast.Attribute) and n.attr == "S_ISREG":
                fa.has_isreg = True
                if rec:
                    rec.has_isreg = True
            if isinstance(n, ast.Attribute) and n.attr in ("st_dev", "st_ino"):
                # pair detected loosely
                pass
            if isinstance(n, ast.Attribute) and n.attr == "st_size":
                fa.has_size = True
                if rec:
                    rec.has_size = True
            if isinstance(n, ast.Constant) and n.value in (
                "SRC_IDENTITY_CHANGED",
                "DEP_SRC_IDENTITY_CHANGED",
            ):
                fa.has_identity = True
                if rec:
                    rec.has_identity = True
        # st_dev+st_ino together
        attrs = [n.attr for n in ast.walk(stmt) if isinstance(n, ast.Attribute)]
        if "st_dev" in attrs and "st_ino" in attrs:
            fa.has_identity = True
            if rec:
                rec.has_identity = True

    def note_error_handling(node: ast.AST, rec: OpenRec | None = None) -> None:
        for n in ast.walk(node):
            if isinstance(n, ast.Attribute) and n.attr in ("EEXIST", "ELOOP"):
                if n.attr == "EEXIST":
                    fa.eexist_any = True
                    if rec:
                        rec.eexist = True
                else:
                    fa.eloop_any = True
                    if rec:
                        rec.eloop = True
            if isinstance(n, ast.Name) and n.id == "FileExistsError":
                fa.eexist_any = True
                if rec:
                    rec.eexist = True
            # getattr(errno, "ELOOP", ...)
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "getattr":
                if len(n.args) >= 2 and isinstance(n.args[1], ast.Constant):
                    if n.args[1].value == "ELOOP":
                        fa.eloop_any = True
                        if rec:
                            rec.eloop = True
                    if n.args[1].value == "EEXIST":
                        fa.eexist_any = True
                        if rec:
                            rec.eexist = True

    def handle_call(call: ast.Call, *, must: bool, in_finally: bool) -> None:
        # os.open not in assignment — still record
        if is_os_open_attr(call.func):
            bind_open(None, call, via_alias=False)
            return
        if isinstance(call.func, ast.Name) and call.func.id in open_aliases:
            bind_open(None, call, via_alias=True)
            return

        if not call.args:
            return
        b = resolve_fd_arg(call.args[0])
        chain = attr_chain(call.func)
        if chain == "os.fstat":
            add_op(b, "FSTAT", must=must)
            if b.oid and b.oid in fa.opens:
                harvest_checks(call, fa.opens[b.oid])
        elif chain == "os.read":
            add_op(b, "READ", must=must)
        elif chain == "os.fsync":
            add_op(b, "FSYNC", must=must)
        elif chain == "os.close":
            add_op(b, "CLOSE_FINALLY" if in_finally else "CLOSE", must=must)
        elif isinstance(call.func, ast.Name) and call.func.id == "write_all":
            add_op(b, "WRITE_ALL", must=must)

    def assign_flags(name: str, value: ast.AST) -> None:
        names = flag_names_in_expr(value)
        if names is not None:
            flag_vars[name] = FlagState(unconditional=set(names))
            return
        if isinstance(value, ast.Name) and value.id in flag_vars:
            flag_vars[name] = flag_vars[value.id].clone()
            return
        # unknown
        flag_vars[name] = FlagState(unsupported=True, reason="flags_alias_or_unknown")

    def handle_stmt(stmt: ast.stmt, *, must: bool, in_finally: bool) -> bool:
        """Return True if control-flow ends (return/raise)."""
        harvest_checks(stmt)
        note_error_handling(stmt)

        if isinstance(stmt, ast.FunctionDef):
            return False

        if isinstance(stmt, (ast.Return, ast.Raise)):
            return True

        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
            t = stmt.targets[0]
            tname = t.id if isinstance(t, ast.Name) else None
            val = stmt.value
            # opener = os.open
            if tname and isinstance(val, ast.Attribute) and attr_chain(val) == "os.open":
                open_aliases.add(tname)
            # fd = os.open(...)
            if tname and isinstance(val, ast.Call) and is_os_open_attr(val.func):
                bind_open(tname, val, via_alias=False)
                note_error_handling(stmt)  # nearby handlers later
            elif tname and isinstance(val, ast.Call) and isinstance(val.func, ast.Name) and val.func.id in open_aliases:
                bind_open(tname, val, via_alias=True)
            elif tname and isinstance(val, ast.Call) and not is_os_open_attr(val.func):
                chain = attr_chain(val.func)
                if chain and chain.startswith("os."):
                    # e.g. _ = os.read(fd, n) — operation, not a hidden open
                    handle_call(val, must=must, in_finally=in_finally)
                elif isinstance(val.func, ast.Name) and val.func.id == "write_all":
                    handle_call(val, must=must, in_finally=in_finally)
                else:
                    # helper / indirect — FD from unknown open
                    bindings[tname] = Binding(unverifiable=True, reason="fd_from_unsupported_call")
                    fa.global_unsupported.append("hidden_or_indirect_open")
            elif tname and isinstance(val, ast.Name):
                # alias FD: x = fd → unverifiable (P0-E)
                src = bindings.get(val.id)
                if src and not src.unverifiable and src.oid is not None:
                    bindings[tname] = Binding(unverifiable=True, reason=f"fd_alias_of:{val.id}")
                elif val.id in flag_vars:
                    flag_vars[tname] = flag_vars[val.id].clone()
                elif tname in bindings:
                    # name = other_name that is not a known FD/flags → break FD binding
                    bindings[tname] = Binding(unverifiable=True, reason="fd_reassigned_name")
            elif tname and tname in bindings and not (
                isinstance(val, ast.Call)
                and (is_os_open_attr(val.func) or (isinstance(val.func, ast.Name) and val.func.id in open_aliases))
            ):
                # fd = <non-open> (e.g. constant) — break inheritance
                bindings[tname] = Binding(unverifiable=True, reason="fd_reassigned_non_open")
            elif tname and tname in ("flags", "sflags", "dflags"):
                assign_flags(tname, val)
            elif tname and flag_names_in_expr(val) is not None:
                assign_flags(tname, val)
            # Do not re-handle os.open here (already bind_open). Other calls OK.
            if isinstance(val, ast.Call) and not (
                is_os_open_attr(val.func)
                or (isinstance(val.func, ast.Name) and val.func.id in open_aliases)
            ):
                handle_call(val, must=must, in_finally=in_finally)
            return False

        if isinstance(stmt, ast.AugAssign) and isinstance(stmt.op, ast.BitOr):
            tname = stmt.target.id if isinstance(stmt.target, ast.Name) else None
            if tname:
                base = flag_vars.get(tname, FlagState())
                names = flag_names_in_expr(stmt.value)
                if names is None:
                    base.unsupported = True
                    base.reason = "aug_flags_unsupported"
                else:
                    base.unconditional |= names
                flag_vars[tname] = base
            return False

        if isinstance(stmt, ast.If):
            # hasattr guard
            gflag = None
            for cand in ("O_NOFOLLOW", "O_CLOEXEC", "O_EXCL"):
                if is_hasattr_os_flag(stmt.test, cand):
                    gflag = cand
                    break
            const_bool = None
            if isinstance(stmt.test, ast.Constant) and isinstance(stmt.test.value, bool):
                const_bool = stmt.test.value

            if gflag:
                saved_flags = {k: v.clone() for k, v in flag_vars.items()}
                for s in stmt.body:
                    if isinstance(s, ast.AugAssign) and isinstance(s.op, ast.BitOr):
                        tname = s.target.id if isinstance(s.target, ast.Name) else None
                        if tname:
                            base = flag_vars.get(tname, FlagState())
                            names = flag_names_in_expr(s.value) or set()
                            base.hasattr_guarded |= names
                            # ensure not counted unconditional via aug in guard
                            base.unconditional -= names
                            flag_vars[tname] = base
                        continue
                    if handle_stmt(s, must=must, in_finally=in_finally):
                        break
                # hasattr false path does not add guarded flags — OK leave as guarded only
                return False

            if const_bool is False:
                for s in stmt.orelse:
                    if handle_stmt(s, must=must, in_finally=in_finally):
                        break
                return False
            if const_bool is True:
                for s in stmt.body:
                    if handle_stmt(s, must=must, in_finally=in_finally):
                        break
                return False

            # opaque if: body ops are conditional (must=False); intersection of flags only
            saved_flags = {k: v.clone() for k, v in flag_vars.items()}
            saved_bind = {k: Binding(b.oid, b.unverifiable, b.reason) for k, b in bindings.items()}
            for s in stmt.body:
                if handle_stmt(s, must=False, in_finally=in_finally):
                    break
            after_body_flags = {k: v.clone() for k, v in flag_vars.items()}
            # restore binds for else analysis from saved — conservative: keep post-body
            # bindings (reopens inside if are sticky) but flags intersect
            flag_vars.clear()
            flag_vars.update({k: v.clone() for k, v in saved_flags.items()})
            for s in stmt.orelse:
                if handle_stmt(s, must=False, in_finally=in_finally):
                    break
            after_else_flags = {k: v.clone() for k, v in flag_vars.items()}
            merged: dict[str, FlagState] = {}
            keys = set(saved_flags) | set(after_body_flags) | set(after_else_flags)
            for k in keys:
                base = saved_flags.get(k, FlagState())
                a = after_body_flags.get(k, FlagState())
                b = after_else_flags.get(k, FlagState())
                m = FlagState()
                if stmt.orelse:
                    m.unconditional = a.unconditional & b.unconditional
                else:
                    m.unconditional = base.unconditional & a.unconditional
                m.hasattr_guarded = set(base.hasattr_guarded) | set(a.hasattr_guarded)
                m.unsupported = base.unsupported or a.unsupported or b.unsupported
                merged[k] = m
            flag_vars.clear()
            flag_vars.update(merged)
            return False

        if isinstance(stmt, ast.Try):
            # Body: must ops (structured try) — still subject to exceptions; close in finally is must
            for s in stmt.body:
                if handle_stmt(s, must=must, in_finally=False):
                    break
            for h in stmt.handlers:
                note_error_handling(h)
                for s in h.body:
                    if handle_stmt(s, must=False, in_finally=False):
                        break
            for s in stmt.orelse:
                if handle_stmt(s, must=must, in_finally=False):
                    break
            for s in stmt.finalbody:
                if handle_stmt(s, must=True, in_finally=True):
                    break
            return False

        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
            handle_call(stmt.value, must=must, in_finally=in_finally)
            return False

        # generic
        for n in ast.walk(stmt):
            if isinstance(n, ast.Call):
                handle_call(n, must=must, in_finally=in_finally)
        return False

    for stmt in func.body:
        if handle_stmt(stmt, must=True, in_finally=False):
            break

    # Propagate function-level identity/isreg onto opens that have FSTAT
    for rec in fa.opens.values():
        if "FSTAT" in rec.all_op_names():
            if fa.has_isreg:
                rec.has_isreg = True
            if fa.has_identity:
                rec.has_identity = True
            if fa.has_size:
                rec.has_size = True
        # error handlers often wrap the open assign — attach function-level eloop/eexist
        if fa.eloop_any:
            rec.eloop = True
        if fa.eexist_any:
            rec.eexist = True

    return fa


# ---------------------------------------------------------------------------
# Proof helpers
# ---------------------------------------------------------------------------


def _order_ok(rec: OpenRec, required: list[str]) -> str:
    """Return PASS/FAIL/UNVERIFIED for required must-ops in order on this OpenRec."""
    if rec.unsupported:
        return "UNVERIFIED"
    must = rec.must_ops()
    # Build timeline of all ops (must and conditional) for close-before-IO detection
    all_ops = list(rec.ops)
    # Close before required I/O?
    close_seqs = [s for n, s, _ in all_ops if n in ("CLOSE", "CLOSE_FINALLY")]
    for req in required:
        if req == "OPEN":
            continue
        req_must = [(n, s) for n, s, m in rec.ops if n == req and m]
        req_any = [(n, s) for n, s, m in rec.ops if n == req]
        if not req_any:
            return "FAIL"
        if not req_must:
            return "UNVERIFIED"  # only conditional
        # earliest must occurrence
        s0 = min(s for _, s in req_must)
        for cs in close_seqs:
            if cs < s0 and req in ("READ", "WRITE_ALL", "FSYNC", "FSTAT"):
                return "FAIL"
    # relative order among required
    positions: list[int] = []
    for req in required:
        if req == "OPEN":
            positions.append(min(s for n, s, _ in rec.ops if n == "OPEN"))
            continue
        req_must = [s for n, s, m in rec.ops if n == req and m]
        if not req_must:
            return "UNVERIFIED"
        positions.append(min(req_must))
    if positions != sorted(positions):
        return "FAIL"
    return "PASS"


def open_has_flags(rec: OpenRec, required: Iterable[str], *, allow_hasattr: bool) -> bool:
    have = set(rec.unc)
    if allow_hasattr:
        have |= set(rec.guarded)
    return all(r in have for r in required)


def find_proof_open(
    fa: FuncAnalysis,
    required_flags: list[str],
    required_ops: list[str],
    *,
    allow_hasattr: bool,
) -> tuple[str, OpenRec | None, str]:
    """
    Find a single OpenRec that proves flags+ops.
    Never merges across opens. Returns (verdict, rec, evidence).
    FAIL on a concrete open beats incidental UNVERIFIED from unbound names.
    """
    if not fa.opens:
        if fa.global_unsupported:
            return "UNVERIFIED", None, ",".join(fa.global_unsupported[:3])
        return "FAIL", None, "no_opens"

    saw_pass = False
    saw_unver = False
    saw_fail = False
    pass_rec: OpenRec | None = None
    unver_rec: OpenRec | None = None

    only_unsupported_opens = all(r.unsupported for r in fa.opens.values())
    if only_unsupported_opens:
        reasons = {r.reason for r in fa.opens.values() if r.reason}
        return "UNVERIFIED", None, "unsupported:" + ",".join(sorted(reasons) or {"open"})

    for rec in fa.opens.values():
        if rec.unsupported:
            saw_unver = True
            continue
        if required_flags and not open_has_flags(rec, required_flags, allow_hasattr=allow_hasattr):
            saw_fail = True
            continue
        ordv = _order_ok(rec, ["OPEN"] + required_ops)
        if ordv == "PASS":
            saw_pass = True
            pass_rec = rec
        elif ordv == "UNVERIFIED":
            saw_unver = True
            unver_rec = rec
        else:
            saw_fail = True

    if saw_pass and pass_rec:
        return "PASS", pass_rec, f"oid={pass_rec.oid} L{pass_rec.lineno}"

    # Explicit FD alias / hidden open → UNVERIFIED (never PASS). Plain unbound wrong-fd → FAIL.
    alias_or_hidden = any(
        any(k in g for k in ("fd_alias_of", "fd_from_unsupported", "hidden_or_indirect", "os_open_alias"))
        for g in fa.global_unsupported
    )
    if alias_or_hidden and not saw_pass:
        return "UNVERIFIED", None, "fd_alias_or_unsupported_binding:" + ",".join(fa.global_unsupported[:3])

    # Prefer FAIL when some open was evaluable but did not satisfy (wrong fd, missing ops, order)
    if saw_fail and not saw_unver:
        return "FAIL", None, "no_open_satisfies_flags_and_ops"
    if saw_fail and saw_unver:
        return "FAIL", None, "no_open_satisfies_flags_and_ops"
    if saw_unver:
        return "UNVERIFIED", unver_rec, (
            f"oid={unver_rec.oid} conditional_or_unsupported" if unver_rec else "unverifiable"
        )
    return "FAIL", None, "no_open_satisfies_flags_and_ops"


def prove_open_flags(src: str, func_name: str, required: list[str], *, allow_hasattr: bool = False) -> str:
    tree = ast.parse(src)
    fn = get_top(tree, func_name)
    if fn is None:
        return "FAIL"
    fa = analyze_function(fn)
    if not fa.opens:
        if fa.global_unsupported:
            return "UNVERIFIED"
        return "FAIL"
    # Prefer an open that has the flags; do not merge
    saw_unver = False
    for rec in fa.opens.values():
        if rec.unsupported:
            saw_unver = True
            continue
        if open_has_flags(rec, required, allow_hasattr=allow_hasattr):
            return "PASS"
    if saw_unver:
        return "UNVERIFIED"
    return "FAIL"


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
    tree = ast.parse(src)
    fn = get_top(tree, func_name)
    if fn is None:
        return "FAIL"
    fa = analyze_function(fn)
    ops: list[str] = []
    if need_fstat:
        ops.append("FSTAT")
    if need_read:
        ops.append("READ")
    if need_write_all:
        ops.append("WRITE_ALL")
    if need_fsync:
        ops.append("FSYNC")
    if need_close_finally:
        ops.append("CLOSE_FINALLY")
    v, _, _ = find_proof_open(fa, [], ops, allow_hasattr=True)
    return v


def nofollow_classification(src: str, func_name: str) -> str:
    tree = ast.parse(src)
    fn = get_top(tree, func_name)
    if fn is None:
        return "ABSENT"
    fa = analyze_function(fn)
    if not fa.opens:
        return "ABSENT"
    # Look at opens that are not unsupported alias
    for rec in fa.opens.values():
        if rec.unsupported:
            return "UNVERIFIED"
        if "O_NOFOLLOW" in rec.unc:
            return "UNCONDITIONAL"
        if "O_NOFOLLOW" in rec.guarded:
            return "HASATTR_GUARDED"
    return "ABSENT"


def function_has_eloop(src: str, func_name: str) -> bool:
    tree = ast.parse(src)
    fn = get_top(tree, func_name)
    if fn is None:
        return False
    return analyze_function(fn).eloop_any


# ---------------------------------------------------------------------------
# write_all
# ---------------------------------------------------------------------------


def analyze_write_all(func: ast.FunctionDef) -> dict[str, bool]:
    has_while = has_os_write = has_offset = has_short = has_nonpos = False
    src = ast.unparse(func) if hasattr(ast, "unparse") else ""
    for n in ast.walk(func):
        if isinstance(n, ast.While):
            has_while = True
        if isinstance(n, ast.Call) and attr_chain(n.func) == "os.write":
            has_os_write = True
        if isinstance(n, ast.Name) and n.id == "offset":
            has_offset = True
        if isinstance(n, ast.Compare):
            for op, comp in zip(n.ops, n.comparators):
                if isinstance(comp, ast.Constant) and comp.value == 0:
                    if isinstance(op, (ast.Eq, ast.LtE, ast.Lt)):
                        has_short = True
                        has_nonpos = True
    if "WRITE_SHORT" in src or "TARGET_WRITE_SHORT" in src:
        has_short = has_nonpos = True
    return {
        "while": has_while,
        "os_write": has_os_write,
        "offset": has_offset,
        "short": has_short,
        "nonpos": has_nonpos,
    }


# ---------------------------------------------------------------------------
# Checks on real V4 sources
# ---------------------------------------------------------------------------


def check_install(it: str) -> None:
    tree = ast.parse(it)
    fn = get_top(tree, "read_source_secure")
    if fn is None:
        record("B", "install_read_source_secure", "FAIL", "missing", critical=True)
        record("B", "install_read_open_nofollow", "FAIL", "missing", critical=True)
    else:
        fa = analyze_function(fn)
        v, rec, ev = find_proof_open(
            fa, ["O_RDONLY"], ["FSTAT", "READ", "CLOSE_FINALLY"], allow_hasattr=True
        )
        if v == "PASS" and rec and (fa.has_identity or (rec and rec.has_identity)) and (
            fa.has_isreg or (rec and rec.has_isreg)
        ) and (fa.has_size or (rec and rec.has_size)):
            record("B", "install_read_source_secure", "PASS", ev, critical=True)
        elif v == "PASS" and rec:
            # structural chain ok but identity/isreg/size
            if not (fa.has_identity and fa.has_isreg and fa.has_size):
                record(
                    "B",
                    "install_read_source_secure",
                    "FAIL",
                    f"{ev} id={fa.has_identity} isreg={fa.has_isreg} size={fa.has_size}",
                    critical=True,
                )
            else:
                record("B", "install_read_source_secure", "PASS", ev, critical=True)
        else:
            record("B", "install_read_source_secure", v, ev, critical=True)

        # NOFOLLOW
        nf_pass = False
        nf_guarded = False
        nf_unver = False
        for rec in fa.opens.values():
            if rec.unsupported:
                nf_unver = True
                continue
            if "O_NOFOLLOW" in rec.unc:
                nf_pass = True
            if "O_NOFOLLOW" in rec.guarded:
                nf_guarded = True
        if nf_pass:
            record("B", "install_read_open_nofollow", "PASS", "unconditional O_NOFOLLOW", critical=True)
            record("B", "install_read_nofollow_fallback_info", "INFO", "unconditional — no soft fallback")
        elif nf_guarded:
            record(
                "B",
                "install_read_open_nofollow",
                "PASS",
                "O_NOFOLLOW under hasattr, passed to open",
                critical=True,
            )
            record(
                "B",
                "install_read_nofollow_fallback_info",
                "INFO",
                "NOT EQUIVALENT: soft degrade without O_NOFOLLOW on platform",
            )
        elif nf_unver:
            record("B", "install_read_open_nofollow", "UNVERIFIED", "unsupported open form", critical=True)
        else:
            record("B", "install_read_open_nofollow", "FAIL", "O_NOFOLLOW not on open flags", critical=True)

    fn = get_top(tree, "open_excl_write")
    if fn is None:
        record("B", "install_open_excl_nofollow", "FAIL", "missing", critical=True)
    else:
        fa = analyze_function(fn)
        v, rec, ev = find_proof_open(
            fa,
            ["O_WRONLY", "O_CREAT", "O_EXCL"],
            ["FSTAT", "WRITE_ALL", "FSYNC", "CLOSE_FINALLY"],
            allow_hasattr=True,
        )
        nf_ok = False
        if rec:
            nf_ok = open_has_flags(rec, ["O_NOFOLLOW"], allow_hasattr=True)
        else:
            nf_ok = any(
                open_has_flags(r, ["O_NOFOLLOW"], allow_hasattr=True)
                for r in fa.opens.values()
                if not r.unsupported
            )
        mode_ok = rec.mode if rec else any(r.mode for r in fa.opens.values())
        isreg = fa.has_isreg
        eloop = fa.eloop_any
        eexist = fa.eexist_any
        if v == "PASS" and nf_ok and mode_ok and isreg:
            record(
                "B",
                "install_open_excl_nofollow",
                "PASS",
                f"{ev} nf={nf_ok} mode={mode_ok} eexist={eexist} eloop={eloop}",
                critical=True,
            )
        elif v == "UNVERIFIED":
            record("B", "install_open_excl_nofollow", "UNVERIFIED", ev, critical=True)
        else:
            record(
                "B",
                "install_open_excl_nofollow",
                "FAIL",
                f"v={v} {ev} nf={nf_ok} mode={mode_ok} isreg={isreg} eloop={eloop}",
                critical=True,
            )
        if any("O_NOFOLLOW" in r.guarded and "O_NOFOLLOW" not in r.unc for r in fa.opens.values()):
            record(
                "B",
                "install_excl_nofollow_fallback_info",
                "INFO",
                "NOT EQUIVALENT: hasattr soft degrade",
            )
        # Dedicated ELOOP recognition control (critical for race/symlink handling signal)
        if eloop:
            record("B", "install_open_excl_eloop_handling", "PASS", "ELOOP via Attribute or getattr", critical=True)
        else:
            record("B", "install_open_excl_eloop_handling", "FAIL", "ELOOP handling not recognized", critical=True)

    fn = get_top(tree, "write_all")
    if fn is None:
        record("B", "install_write_all_loop", "FAIL", "missing", critical=True)
    else:
        w = analyze_write_all(fn)
        record(
            "B",
            "install_write_all_loop",
            "PASS" if all(w.values()) else "FAIL",
            str(w),
            critical=True,
        )

    record(
        "A",
        "install_no_overwrite_strings",
        "PASS" if ("TARGET_CONFLICT" in it and "ALREADY_INSTALLED" in it) else "FAIL",
        "conflict strings",
    )
    allow_m = re.search(r"ALLOWED_NAMES\s*=\s*\((.*?)\)", it, re.S)
    record(
        "B",
        "install_allowlist_tuple_contains_meta_io",
        "PASS" if (allow_m and "g2b_mongo_ro_meta_io_v4.py" in allow_m.group(1)) else "FAIL",
        "allowlist tuple",
    )
    record(
        "A",
        "install_dst_tmp",
        "PASS" if 'DST_DIR = Path("/tmp")' in it else "FAIL",
        "DST=/tmp",
    )
    record(
        "A",
        "install_partial_note",
        "PASS" if "NOTE_PARTIAL_WRITE_RISK" in it else "FAIL",
        "partial note",
    )
    record(
        "A",
        "install_no_src_read_bytes",
        "PASS" if "src.read_bytes()" not in it else "FAIL",
        "no read_bytes",
    )
    record(
        "A",
        "install_no_network_imports",
        "PASS"
        if not re.search(r"\b(socket|urllib|requests|httpx|subprocess|os\.system|railway)\b", it)
        else "FAIL",
        "no network",
    )


def check_meta_io(mt: str) -> None:
    tree = ast.parse(mt)
    fn = get_top(tree, "require_flags")
    if fn is None:
        record("B", "meta_require_flags_fail_closed", "FAIL", "missing", critical=True)
    else:
        text = ast.unparse(fn) if hasattr(ast, "unparse") else mt
        ok = "NO_ONOFOLLOW" in text and "NO_OCLOEXEC" in text
        record(
            "B",
            "meta_require_flags_fail_closed",
            "PASS" if ok else "FAIL",
            "fail-closed flags",
            critical=True,
        )

    def chk(fname: str, cname: str, flags: list[str], ops: list[str]) -> None:
        fn = get_top(tree, fname)
        if fn is None:
            record("B", cname, "FAIL", "missing", critical=True)
            return
        fa = analyze_function(fn)
        v, rec, ev = find_proof_open(fa, flags, ops, allow_hasattr=False)
        record("B", cname, v, ev, critical=True)

    chk(
        "cmd_append",
        "meta_append_open_append_and_nofollow",
        ["O_APPEND", "O_NOFOLLOW"],
        ["FSTAT", "WRITE_ALL", "CLOSE_FINALLY"],
    )
    chk(
        "cmd_init_meta",
        "meta_init_meta_excl_nofollow",
        ["O_CREAT", "O_EXCL", "O_NOFOLLOW"],
        ["FSTAT", "CLOSE_FINALLY"],
    )

    fn = get_top(tree, "cmd_init_dir")
    if fn is None:
        record("B", "meta_init_dir_exclusive", "FAIL", "missing", critical=True)
    else:
        has_mkdir = mode700 = has_exists = False
        for n in ast.walk(fn):
            if isinstance(n, ast.Call) and attr_chain(n.func) == "os.mkdir":
                has_mkdir = True
                if len(n.args) >= 2 and isinstance(n.args[1], ast.Constant):
                    if n.args[1].value in (0o700, 448):
                        mode700 = True
            if isinstance(n, ast.Constant) and n.value == "META_DIR_EXISTS":
                has_exists = True
        record(
            "B",
            "meta_init_dir_exclusive",
            "PASS" if (has_mkdir and mode700 and has_exists) else "FAIL",
            f"mkdir={has_mkdir} 0700={mode700} EXISTS={has_exists}",
            critical=True,
        )

    fn = get_top(tree, "cmd_stage_dep")
    if fn is None:
        record("B", "meta_stage_dep_secure", "FAIL", "missing", critical=True)
    else:
        fa = analyze_function(fn)
        src = None
        dst = None
        for rec in fa.opens.values():
            if rec.unsupported:
                continue
            if open_has_flags(rec, ["O_RDONLY", "O_NOFOLLOW"], allow_hasattr=False):
                if _order_ok(rec, ["OPEN", "FSTAT", "READ", "CLOSE_FINALLY"]) == "PASS":
                    src = rec
            if open_has_flags(rec, ["O_CREAT", "O_EXCL", "O_NOFOLLOW"], allow_hasattr=False):
                if _order_ok(rec, ["OPEN", "FSTAT", "WRITE_ALL", "FSYNC", "CLOSE_FINALLY"]) == "PASS":
                    dst = rec
        if src and dst and src.oid != dst.oid and fa.has_identity:
            record(
                "B",
                "meta_stage_dep_secure",
                "PASS",
                f"src_oid={src.oid} dst_oid={dst.oid} identity",
                critical=True,
            )
        elif src and dst and src.oid != dst.oid:
            record(
                "B",
                "meta_stage_dep_secure",
                "FAIL",
                "distinct opens ok but identity not proven",
                critical=True,
            )
        else:
            record(
                "B",
                "meta_stage_dep_secure",
                "FAIL",
                f"src={src.oid if src else None} dst={dst.oid if dst else None}",
                critical=True,
            )

    record(
        "A",
        "meta_no_network",
        "PASS"
        if not re.search(r"\b(socket|urllib|requests|subprocess|railway|mongosh)\b", mt)
        else "FAIL",
        "no remote",
    )
    record(
        "A",
        "meta_paths_fixed",
        "PASS" if ('"/tmp/g2b-mongo-v4"' in mt and "probe_debug_meta.txt" in mt) else "FAIL",
        "paths",
    )


def check_probe(pt: str) -> None:
    record("A", "probe_no_set_x", "PASS" if "set -x" not in pt else "FAIL", "no xtrace")
    record("A", "probe_strict", "PASS" if "set -Eeuo pipefail" in pt else "FAIL", "strict")
    record(
        "B",
        "probe_meta_io_command_sequence",
        "PASS"
        if (
            "meta_io init-dir" in pt
            and "meta_io init-meta" in pt
            and "meta_io stage-dep" in pt
            and "meta_io append" in pt
        )
        else "FAIL",
        "meta_io sequence",
        critical=True,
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
        "no bash meta write",
        critical=True,
    )
    record(
        "B",
        "probe_uses_staged_not_src_for_mongosh",
        "PASS"
        if (
            'mongosh --nodb --quiet --file "$PROBE_JS"' in pt
            and '--file "$PROBE_JS_SRC"' not in pt
            and 'python3 "$SCRUB_PY"' in pt
            and 'python3 "$SCRUB_PY_SRC"' not in pt
        )
        else "FAIL",
        "staged paths",
        critical=True,
    )
    record("A", "probe_nodb", "PASS" if pt.count("--nodb") >= 2 else "FAIL", "nodb")
    record(
        "A",
        "probe_no_runner_agg",
        "PASS" if ("run_v4.sh" not in pt and "agg_v4" not in pt) else "FAIL",
        "no runner",
    )
    pt_code = "\n".join(ln for ln in pt.splitlines() if not ln.strip().startswith("#"))
    record(
        "A",
        "probe_no_railway_uri",
        "PASS" if ("railway" not in pt_code.lower() and "mongodb://" not in pt_code) else "FAIL",
        "no uri",
    )
    record("INFO_DOC", "probe_shell_semantic_limit", "INFO", "textual shell checks only")


def check_deps(st: str, jt: str) -> None:
    record(
        "A",
        "probe_js_marker_only",
        "PASS" if jt.strip() == 'print("G2B_STDIN_PROBE_OK");' else "FAIL",
        "marker",
    )
    record(
        "A",
        "scrub_prudence_markers",
        "PASS" if ("REDACTED_LINE" in st and "reject_unknown" in st) else "FAIL",
        "prudence",
    )
    record(
        "A",
        "scrub_no_universal_claim",
        "PASS" if "universal" not in st.lower() else "FAIL",
        "no universal",
    )


def check_layer_c() -> None:
    record("C", "runtime_fs_races", "INFO", "NOT PROVEN STATICALLY")
    record("C", "mongosh_live_behavior", "INFO", "NOT PROVEN STATICALLY")
    record("C", "secret_absence_universal", "INFO", "NOT PROVEN — prudence only")
    record("C", "production_authorization", "INFO", "NOT IN SCOPE — HOLD")


def compute_exit() -> int:
    crit_verdicts = [v for _, _name, _, v, c in results if c]
    if any(v == "FAIL" for v in crit_verdicts):
        return 1
    if any(v == "UNVERIFIED" for v in crit_verdicts):
        return 2
    if not crit_verdicts:
        return 2
    if all(v == "PASS" for v in crit_verdicts):
        return 0
    return 2


def _emit_summary() -> int:
    print("HASHES")
    for name in (
        "install_lf.py",
        "probe_debug.sh",
        "g2b_mongo_ro_scrub_v4.py",
        "g2b_mongo_ro_stdin_probe_v4.js",
        "g2b_mongo_ro_meta_io_v4.py",
        "static_check_helpers_v4.py",
        "static_check_helpers_v5.py",
        "static_check_helpers_v6.py",
    ):
        p = ROOT / name
        if p.is_file():
            print(f"{sha(p)}  {p}")

    print("MATRIX")
    pass_n = fail_n = info_n = unver_n = 0
    crit_pass = crit_fail = crit_unver = 0
    for layer, name, evidence, verdict, critical in results:
        tag = "CRIT" if critical else "noncrit"
        print(f"{verdict}\t{layer}\t{name}\t{tag}\t{evidence}")
        if verdict == "PASS":
            pass_n += 1
            if critical:
                crit_pass += 1
        elif verdict == "FAIL":
            fail_n += 1
            if critical:
                crit_fail += 1
        elif verdict == "UNVERIFIED":
            unver_n += 1
            if critical:
                crit_unver += 1
        else:
            info_n += 1

    ec = compute_exit()
    print(
        f"SUMMARY\tPASS={pass_n}\tFAIL={fail_n}\tUNVERIFIED={unver_n}\tINFO={info_n}\t"
        f"CRIT_PASS={crit_pass}\tCRIT_FAIL={crit_fail}\tCRIT_UNVERIFIED={crit_unver}\tEXIT={ec}"
    )
    print("NOTE\tEXIT_0=all_critical_PASS EXIT_1=critical_FAIL EXIT_2=critical_UNVERIFIED_or_incomplete")
    print("NOTE\tUNVERIFIED_never_PASS INFO_never_PASS")
    print("NOTE\tOpenSite_identity_no_cross_open_inheritance")
    print("VERDICT_CAP\tPASS_STATICO_CON_LIMITAZIONI_RUNTIME_NON_VERIFICATO")
    return ec


def main() -> int:
    results.clear()
    install = ROOT / "install_lf.py"
    probe = ROOT / "probe_debug.sh"
    scrub = ROOT / "g2b_mongo_ro_scrub_v4.py"
    js = ROOT / "g2b_mongo_ro_stdin_probe_v4.js"
    meta_io = ROOT / "g2b_mongo_ro_meta_io_v4.py"

    missing = [p.name for p in (install, probe, scrub, js, meta_io) if not p.is_file()]
    if missing:
        record("A", "required_files_present", "FAIL", f"missing={missing}", critical=True)
        return _emit_summary()
    record("A", "required_files_present", "PASS", "all present", critical=True)

    try:
        it = install.read_text(encoding="utf-8")
        pt = probe.read_text(encoding="utf-8")
        st = scrub.read_text(encoding="utf-8")
        jt = js.read_text(encoding="utf-8")
        mt = meta_io.read_text(encoding="utf-8")
    except OSError as e:
        record("A", "required_files_present", "FAIL", f"read_error:{e}", critical=True)
        return _emit_summary()

    try:
        check_install(it)
        check_meta_io(mt)
        check_probe(pt)
        check_deps(st, jt)
        check_layer_c()
    except SyntaxError as e:
        record("A", "required_files_present", "UNVERIFIED", f"parse:{e}", critical=True)
        return _emit_summary()

    return _emit_summary()


if __name__ == "__main__":
    raise SystemExit(main())
