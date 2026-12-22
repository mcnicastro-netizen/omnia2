"""PRE-GTM-ENV-01 — Bash LF integrity unit tests (no stack, no network)."""
from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CHECK_PATH = ROOT / "scripts" / "check_bash_lf.py"


def _load_check():
    spec = importlib.util.spec_from_file_location("check_bash_lf", CHECK_PATH)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def test_policy_files_are_lf_bytes():
    for rel in (".gitattributes", ".editorconfig", "scripts/check_bash_lf.py"):
        data = (ROOT / rel).read_bytes()
        assert b"\r" not in data, f"{rel} contains CR"


def test_gitattributes_declares_sh_eol_lf():
    text = (ROOT / ".gitattributes").read_text(encoding="utf-8")
    assert "*.sh" in text and "eol=lf" in text
    assert "*.bash" in text and "eol=lf" in text


def test_editorconfig_declares_sh_lf():
    text = (ROOT / ".editorconfig").read_text(encoding="utf-8")
    assert "[*.{sh,bash}]" in text
    assert "end_of_line = lf" in text


def test_check_attr_eol_lf_on_omnia_stack():
    out = subprocess.check_output(
        ["git", "check-attr", "eol", "text", "--", "scripts/omnia-stack.sh"],
        cwd=ROOT,
        text=True,
    )
    assert "eol: lf" in out
    assert "text: set" in out


def test_detector_rejects_crlf_fixture(tmp_path: Path):
    mod = _load_check()
    bad = tmp_path / "bad.sh"
    bad.write_bytes(b"#!/bin/bash\r\nset -e\r\n")
    assert mod.file_has_cr(bad) is True
    assert mod.check_paths([bad]) == [str(bad)]


def test_detector_accepts_lf_fixture(tmp_path: Path):
    mod = _load_check()
    good = tmp_path / "good.sh"
    good.write_bytes(b"#!/bin/bash\nset -e\n")
    assert mod.file_has_cr(good) is False
    assert mod.check_paths([good]) == []


def test_cli_fails_on_crlf_fixture(tmp_path: Path, monkeypatch):
    """Simulate a tracked tree by monkeypatching tracked_bash_scripts."""
    mod = _load_check()
    bad = tmp_path / "x.sh"
    bad.write_bytes(b"#!/bin/bash\r\necho hi\r\n")
    monkeypatch.setattr(mod, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(mod, "tracked_bash_scripts", lambda _root: [bad])
    assert mod.main([]) == 1


def test_cli_passes_on_lf_fixture(tmp_path: Path, monkeypatch):
    mod = _load_check()
    good = tmp_path / "y.sh"
    good.write_bytes(b"#!/bin/bash\necho hi\n")
    monkeypatch.setattr(mod, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(mod, "tracked_bash_scripts", lambda _root: [good])
    assert mod.main([]) == 0


@pytest.mark.parametrize(
    "rel",
    [
        "scripts/omnia-stack.sh",
        "scripts/check_bash_lf.py",
        ".gitattributes",
        ".editorconfig",
    ],
)
def test_indispensable_structural_files_lf_on_disk(rel: str):
    data = (ROOT / rel).read_bytes()
    assert b"\r" not in data, f"{rel} still has CR after structural fix"
