#!/usr/bin/env python3
"""Alias entrypoint — SoT is _g2b21e_static_accept.py (G2B-21E)."""
from pathlib import Path
import runpy

runpy.run_path(
    str(Path(__file__).resolve().parent / "_g2b21e_static_accept.py"),
    run_name="__main__",
)
