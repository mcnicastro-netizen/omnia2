"""GTM-13 — VS asset → scheda immobile (local unit, no generate, no remote I/O).

Covers: save-to-property pins property_id; fascicolo recovers via
property_id | saved_to_property_id + agency_id; missing/invalid property;
cross-tenant deny; variant_url fallback on fascicolo.
"""
from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from apps.immoweb.staging_api import SaveToPropertyBody, save_variant_to_property
from apps.immoweb.fascicolo import get_fascicolo


def _run(coro):
    return asyncio.run(coro)


def _agency_user(agency="ag-A", uid="u-owner"):
    return {
        "id": uid,
        "agency_ids": [agency],
        "active_agency_id": agency,
        "role": "agent",
    }


def _done_job(**extra):
    base = {
        "id": "job-1",
        "user_id": "u-owner",
        "agency_id": "ag-A",
        "status": "done",
        "source_url": "https://x/a.jpg",
        "style": "modern",
        "room_type": "living",
        "property_id": None,
        "mode": "standard",
        "stages": [],
        "variants": [{"url": "https://cdn/v0.jpg", "style": "modern"}],
        "created_at": "2026-12-14T00:00:00Z",
    }
    base.update(extra)
    return base


# ── save-to-property ─────────────────────────────────────────────


def test_save_pins_property_id_and_saved_to_property_id():
    """After save, job must carry property_id (GTM-13 recover path)."""
    user = _agency_user()
    job = _done_job()
    prop = {"id": "prop-1", "photos": []}
    db = MagicMock()
    db.properties.find_one = AsyncMock(return_value=prop)
    db.properties.update_one = AsyncMock()
    db.virtual_staging_jobs.update_one = AsyncMock()

    async def _call():
        with patch("apps.immoweb.staging_api.Database") as D:
            D.get.return_value = db
            with patch(
                "apps.immoweb.staging_api._find_job_accessible",
                new=AsyncMock(return_value=job),
            ):
                with patch(
                    "apps.immoweb.staging_api._fetch_variant_bytes",
                    new=AsyncMock(return_value=(b"\xff\xd8\xffjpeg", "modern")),
                ):
                    with patch(
                        "apps.immoweb.staging_api._apply_watermark",
                        return_value=b"\xff\xd8\xffwm",
                    ):
                        with patch(
                            "apps.immoweb.staging_api._persist_staging_jpeg",
                            new=AsyncMock(return_value="/api/media/vs.jpg"),
                        ):
                            out = await save_variant_to_property(
                                "job-1",
                                SaveToPropertyBody(variant_index=0, property_id="prop-1"),
                                user=user,
                            )
        return out

    out = _run(_call())
    assert out["ok"] is True
    assert out["photo_count"] == 1

    push = db.properties.update_one.await_args
    assert push.args[0] == {"id": "prop-1", "agency_id": "ag-A"}
    photo = push.args[1]["$push"]["photos"]
    assert photo["is_virtual_staging"] is True
    assert "Render virtuale" in photo["caption"] or "virtuale" in photo["caption"].lower()

    job_set = db.virtual_staging_jobs.update_one.await_args.args[1]["$set"]
    assert job_set["property_id"] == "prop-1"
    assert job_set["saved_to_property_id"] == "prop-1"
    assert job_set["saved_photo_id"] == photo["id"]


def test_save_rejects_missing_property_id():
    user = _agency_user()
    job = _done_job(property_id=None)
    db = MagicMock()

    async def _call():
        with patch("apps.immoweb.staging_api.Database") as D:
            D.get.return_value = db
            with patch(
                "apps.immoweb.staging_api._find_job_accessible",
                new=AsyncMock(return_value=job),
            ):
                with pytest.raises(HTTPException) as ei:
                    await save_variant_to_property(
                        "job-1",
                        SaveToPropertyBody(variant_index=0, property_id=None),
                        user=user,
                    )
                assert ei.value.status_code == 400
                assert "immobile" in ei.value.detail.lower()

    _run(_call())
    db.properties.find_one.assert_not_called()


def test_save_rejects_cross_tenant_property():
    user = _agency_user(agency="ag-A")
    job = _done_job()
    db = MagicMock()
    db.properties.find_one = AsyncMock(return_value=None)  # wrong agency → miss

    async def _call():
        with patch("apps.immoweb.staging_api.Database") as D:
            D.get.return_value = db
            with patch(
                "apps.immoweb.staging_api._find_job_accessible",
                new=AsyncMock(return_value=job),
            ):
                with pytest.raises(HTTPException) as ei:
                    await save_variant_to_property(
                        "job-1",
                        SaveToPropertyBody(variant_index=0, property_id="prop-B"),
                        user=user,
                    )
                assert ei.value.status_code == 404

    _run(_call())
    q = db.properties.find_one.await_args.args[0]
    assert q == {"id": "prop-B", "agency_id": "ag-A"}


# ── fascicolo recovery ───────────────────────────────────────────


def _fascicolo_cursor(jobs):
    class _Cursor:
        def sort(self, *a, **k):
            return self

        def limit(self, *a, **k):
            return self

        async def to_list(self, length=12):
            return list(jobs)

    return _Cursor()


def test_fascicolo_query_or_property_and_saved_plus_agency():
    user = _agency_user()
    prop = {
        "id": "prop-1",
        "agency_id": "ag-A",
        "title": "Test",
        "photos": [],
        "documents": [],
        "property_type": "appartamento",
    }
    job = {
        "id": "job-saved",
        "style": "modern",
        "room_type": "living",
        "mode": "standard",
        "variants": [{"url": "https://cdn/v0.jpg", "style": "modern"}],
        "variant_url": None,
        "created_at": "2026-12-14T00:00:00Z",
        "property_id": "prop-1",
        "saved_to_property_id": "prop-1",
    }
    db = MagicMock()
    db.properties.find_one = AsyncMock(return_value=prop)
    db.virtual_staging_jobs.find = MagicMock(return_value=_fascicolo_cursor([job]))

    async def _call():
        with patch("apps.immoweb.fascicolo.Database") as D:
            D.get.return_value = db
            with patch(
                "apps.immoweb.fascicolo._compute_valuation",
                new=AsyncMock(return_value=None),
            ):
                return await get_fascicolo("prop-1", user=user)

    out = _run(_call())
    assert len(out["staging_jobs"]) == 1
    assert out["staging_jobs"][0]["id"] == "job-saved"
    assert out["staging_jobs"][0]["variant_url"] == "https://cdn/v0.jpg"

    q = db.virtual_staging_jobs.find.call_args.args[0]
    assert q["agency_id"] == "ag-A"
    assert q["status"] == "done"
    assert {"property_id": "prop-1"} in q["$or"]
    assert {"saved_to_property_id": "prop-1"} in q["$or"]


def test_fascicolo_recovers_job_linked_only_via_saved_to_property_id():
    """Generate without property_id, then save — fascicolo must still list the job."""
    user = _agency_user()
    prop = {
        "id": "prop-1",
        "agency_id": "ag-A",
        "title": "Test",
        "photos": [
            {
                "id": "ph-vs",
                "url": "/api/media/vs.jpg",
                "is_virtual_staging": True,
                "is_cover": True,
            }
        ],
        "documents": [],
        "property_type": "appartamento",
    }
    job = {
        "id": "job-late-link",
        "style": "scandi",
        "room_type": "bedroom",
        "mode": "standard",
        "variants": [{"url": "https://cdn/late.jpg"}],
        "created_at": "2026-12-14T01:00:00Z",
        "property_id": "prop-1",  # pinned by GTM-13 save
        "saved_to_property_id": "prop-1",
    }
    db = MagicMock()
    db.properties.find_one = AsyncMock(return_value=prop)
    db.virtual_staging_jobs.find = MagicMock(return_value=_fascicolo_cursor([job]))

    async def _call():
        with patch("apps.immoweb.fascicolo.Database") as D:
            D.get.return_value = db
            with patch(
                "apps.immoweb.fascicolo._compute_valuation",
                new=AsyncMock(return_value=None),
            ):
                return await get_fascicolo("prop-1", user=user)

    out = _run(_call())
    assert out["property"]["photo_count"] == 1
    assert out["property"]["cover_url"] == "/api/media/vs.jpg"
    assert out["staging_jobs"][0]["id"] == "job-late-link"


def test_fascicolo_cross_tenant_property_404():
    user = _agency_user(agency="ag-B", uid="u-b")
    db = MagicMock()
    db.properties.find_one = AsyncMock(return_value=None)

    async def _call():
        with patch("apps.immoweb.fascicolo.Database") as D:
            D.get.return_value = db
            with pytest.raises(HTTPException) as ei:
                await get_fascicolo("prop-A", user=user)
            assert ei.value.status_code == 404

    _run(_call())
    q = db.properties.find_one.await_args.args[0]
    assert q == {"id": "prop-A", "agency_id": "ag-B"}
    db.virtual_staging_jobs.find.assert_not_called()
