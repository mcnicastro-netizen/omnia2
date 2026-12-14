"""O-P06 — agency-wide VS job ACL (local unit, no staging I/O, no generate)."""
from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from apps.immoweb.staging_api import (
    _find_job_accessible,
    _job_access_query,
    _job_to_out,
    get_job,
    list_history,
)


def _run(coro):
    return asyncio.run(coro)


def test_job_access_query_owner_only_without_agency():
    q = _job_access_query({"id": "u1", "agency_ids": []}, "job-1")
    assert q == {"id": "job-1", "user_id": "u1"}


def test_job_access_query_agency_or_owner():
    user = {"id": "u-agent", "agency_ids": ["ag-A"], "active_agency_id": "ag-A"}
    q = _job_access_query(user, "job-1")
    assert q["id"] == "job-1"
    assert {"user_id": "u-agent"} in q["$or"]
    assert {"agency_id": "ag-A"} in q["$or"]


def test_history_query_agency_scoped():
    user = {"id": "u-agent", "agency_ids": ["ag-A"], "active_agency_id": "ag-A"}
    q = _job_access_query(user)
    assert "id" not in q
    assert {"agency_id": "ag-A"} in q["$or"]


def test_find_job_accessible_returns_agency_peer_job():
    user = {"id": "u-peer", "agency_ids": ["ag-A"], "active_agency_id": "ag-A"}
    db = MagicMock()
    db.virtual_staging_jobs.find_one = AsyncMock(
        return_value={
            "id": "job-owner",
            "user_id": "u-owner",
            "agency_id": "ag-A",
            "status": "done",
            "source_url": "https://x/a.jpg",
            "style": "modern",
            "room_type": "living",
            "property_id": "prop-1",
            "stages": [],
            "variants": [{"url": "https://cdn/v0.jpg", "style": "modern"}],
            "created_at": "2026-12-10T00:00:00Z",
        }
    )
    doc = _run(_find_job_accessible(db, "job-owner", user))
    assert doc and doc["id"] == "job-owner"
    called = db.virtual_staging_jobs.find_one.await_args.args[0]
    assert called["id"] == "job-owner"
    assert {"agency_id": "ag-A"} in called["$or"]


def test_get_job_404_for_foreign_agency():
    user = {"id": "u-b", "agency_ids": ["ag-B"], "active_agency_id": "ag-B"}
    db = MagicMock()
    db.virtual_staging_jobs.find_one = AsyncMock(return_value=None)

    async def _call():
        with patch("apps.immoweb.staging_api.Database") as D:
            D.get.return_value = db
            with pytest.raises(HTTPException) as ei:
                await get_job("job-a", user=user)
            assert ei.value.status_code == 404

    _run(_call())


def test_list_history_uses_agency_scope():
    user = {"id": "u-peer", "agency_ids": ["ag-A"], "active_agency_id": "ag-A"}
    job = {
        "id": "job-1",
        "user_id": "u-owner",
        "agency_id": "ag-A",
        "status": "done",
        "source_url": "https://x/a.jpg",
        "style": "modern",
        "room_type": "living",
        "property_id": None,
        "stages": [],
        "variants": [{"url": "https://cdn/v0.jpg", "style": "modern"}],
        "created_at": "2026-12-10T00:00:00Z",
    }

    class _Cursor:
        def sort(self, *a, **k):
            return self

        def limit(self, *a, **k):
            return self

        async def to_list(self, length=100):
            return [job]

    db = MagicMock()
    db.virtual_staging_jobs.find = MagicMock(return_value=_Cursor())

    async def _call():
        with patch("apps.immoweb.staging_api.Database") as D:
            D.get.return_value = db
            out = await list_history(user=user, limit=50)
            assert out["count"] == 1
            assert out["items"][0]["id"] == "job-1"
            assert out["items"][0]["variant_url"] == "https://cdn/v0.jpg"
            q = db.virtual_staging_jobs.find.call_args.args[0]
            assert {"agency_id": "ag-A"} in q["$or"]

    _run(_call())


def test_variant_url_fallback_still_ok():
    o = _job_to_out(
        {
            "id": "j",
            "status": "done",
            "source_url": "http://x",
            "style": "modern",
            "room_type": "living",
            "property_id": None,
            "stages": [],
            "variants": [{"url": "https://cdn/v0.jpg", "style": "modern"}],
            "created_at": "2026-01-01T00:00:00Z",
        }
    )
    assert o.variant_url == "https://cdn/v0.jpg"
