"""PRE-GTM-ENV-04 — retirement readiness invariants (no network, no migration).

Documents code-level contracts required before Emergent storage can be retired.
Does not call integrations.emergentagent.com and does not change runtime defaults.
"""
from __future__ import annotations

import inspect
from pathlib import Path

import pytest

from shared.storage import objstore


def test_default_backend_is_local(monkeypatch):
    monkeypatch.delenv("STORAGE_BACKEND", raising=False)
    assert objstore._backend() == "local"


def test_path_identity_is_backend_agnostic():
    """DB stores /api/media/{path}; path is the same key for local and emergent."""
    src = Path(objstore.__file__).read_text(encoding="utf-8")
    assert 'STORAGE_URL = "https://integrations.emergentagent.com/objstore' in src
    # Both put and get strip leading slash then branch on backend — same path key.
    assert "path = path.lstrip" in inspect.getsource(objstore.put_object)
    assert "path = path.lstrip" in inspect.getsource(objstore.get_object)


def test_no_dual_read_fallback_in_get_object():
    """Local miss must not silently try Emergent (and vice versa)."""
    src = inspect.getsource(objstore.get_object)
    assert "get_object miss" in src
    assert "STORAGE_URL" not in src.split("if _backend() == \"local\":", 1)[1].split(
        "for attempt", 1
    )[0]


def test_emergent_list_is_empty_inventory_gap(monkeypatch, tmp_path):
    """Cannot inventory Emergent blobs via list_object_keys — migration must use Mongo refs."""
    monkeypatch.setenv("STORAGE_BACKEND", "emergent")
    monkeypatch.setenv("LOCAL_STORAGE_ROOT", str(tmp_path))
    assert objstore.list_object_keys("omnia/") == []


def test_emergent_delete_is_noop_documented(monkeypatch, tmp_path, caplog):
    monkeypatch.setenv("STORAGE_BACKEND", "emergent")
    monkeypatch.setenv("LOCAL_STORAGE_ROOT", str(tmp_path))
    # Must not raise; must not call network (no init required for delete no-op path)
    objstore.delete_object("omnia/properties/x/a.jpg")


def test_local_roundtrip_same_path_key(monkeypatch, tmp_path):
    monkeypatch.setenv("STORAGE_BACKEND", "local")
    monkeypatch.setenv("LOCAL_STORAGE_ROOT", str(tmp_path))
    path = "omnia/properties/p-retire/a.jpg"
    objstore.put_object(path, b"hello-retire", "image/jpeg")
    data, ct = objstore.get_object(path)
    assert data == b"hello-retire"
    assert "jpeg" in ct or ct == "application/octet-stream"
    assert (tmp_path / path).is_file()


def test_media_passthrough_uses_get_object_only():
    from apps.immoweb import media as media_mod

    src = inspect.getsource(media_mod.serve_media)
    assert "get_object(path)" in src
    assert "STORAGE_BACKEND" not in src  # backend choice is entirely inside objstore
