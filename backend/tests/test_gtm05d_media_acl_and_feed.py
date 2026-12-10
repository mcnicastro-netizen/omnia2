"""GTM-05D — media ACL on listing paths + feed visibility SoT alignment."""
from __future__ import annotations

import asyncio
import inspect
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from apps.immoweb import media as media_mod
from apps.immoweb.feed import _list_active_properties
from shared.db.public_visibility import brand_site_filter, portal_listing_filter


def _run(coro):
    return asyncio.run(coro)


def test_property_id_parsed_from_media_path():
    assert media_mod._property_id_from_media_path("omnia/properties/prop-1/a.jpg") == "prop-1"
    assert media_mod._property_id_from_media_path("omnia/private/u1/x.jpg") is None
    assert media_mod._property_id_from_media_path("other/x.jpg") is None


def test_user_in_agency_active_and_list():
    assert media_mod._user_in_agency(
        {"id": "u1", "active_agency_id": "agA", "agency_ids": ["agA"]}, "agA"
    )
    assert media_mod._user_in_agency(
        {"id": "u1", "role": "super_admin", "agency_ids": []}, "agX"
    )
    assert not media_mod._user_in_agency(
        {"id": "u1", "active_agency_id": "agB", "agency_ids": ["agB"]}, "agA"
    )
    assert not media_mod._user_in_agency(None, "agA")


def test_authorize_property_media_allows_portal_public():
    path = "omnia/properties/p-pub/cover.jpg"
    req = MagicMock()
    db = MagicMock()
    db.properties.find_one = AsyncMock(return_value={"id": "p-pub"})

    async def _go():
        with patch.object(media_mod.Database, "get_raw", return_value=db):
            await media_mod._authorize_property_media(path, req)

    _run(_go())
    args, _kwargs = db.properties.find_one.await_args_list[0]
    assert args[0] == portal_listing_filter({"id": "p-pub"})


def test_authorize_property_media_denies_anon_private():
    path = "omnia/properties/p-priv/cover.jpg"
    req = MagicMock()
    db = MagicMock()
    db.properties.find_one = AsyncMock(
        side_effect=[
            None,
            {"id": "p-priv", "agency_id": "agA"},
        ]
    )

    async def _go():
        with patch.object(media_mod.Database, "get_raw", return_value=db), patch.object(
            media_mod, "get_optional_user", AsyncMock(return_value=None)
        ):
            with pytest.raises(HTTPException) as ei:
                await media_mod._authorize_property_media(path, req)
            assert ei.value.status_code == 404

    _run(_go())


def test_authorize_property_media_allows_agency_member_on_draft():
    path = "omnia/properties/p-draft/cover.jpg"
    req = MagicMock()
    db = MagicMock()
    db.properties.find_one = AsyncMock(
        side_effect=[
            None,
            {"id": "p-draft", "agency_id": "agA"},
        ]
    )
    user = {"id": "u1", "active_agency_id": "agA", "agency_ids": ["agA"]}

    async def _go():
        with patch.object(media_mod.Database, "get_raw", return_value=db), patch.object(
            media_mod, "get_optional_user", AsyncMock(return_value=user)
        ):
            await media_mod._authorize_property_media(path, req)

    _run(_go())


def test_authorize_property_media_denies_cross_agency():
    path = "omnia/properties/p-a/cover.jpg"
    req = MagicMock()
    db = MagicMock()
    db.properties.find_one = AsyncMock(
        side_effect=[
            None,
            {"id": "p-a", "agency_id": "agA"},
        ]
    )
    user = {"id": "uB", "active_agency_id": "agB", "agency_ids": ["agB"]}

    async def _go():
        with patch.object(media_mod.Database, "get_raw", return_value=db), patch.object(
            media_mod, "get_optional_user", AsyncMock(return_value=user)
        ):
            with pytest.raises(HTTPException) as ei:
                await media_mod._authorize_property_media(path, req)
            assert ei.value.status_code == 404

    _run(_go())


def test_feed_list_uses_brand_site_filter():
    db = MagicMock()
    cursor = MagicMock()
    cursor.sort = MagicMock(return_value=cursor)
    cursor.to_list = AsyncMock(return_value=[])
    db.properties.find = MagicMock(return_value=cursor)

    async def _go():
        with patch("apps.immoweb.feed.Database.get", return_value=db):
            await _list_active_properties("ag-demo")

    _run(_go())
    args, _kwargs = db.properties.find.call_args
    assert args[0] == brand_site_filter("ag-demo")


def test_publishing_feed_source_uses_brand_filter():
    from pathlib import Path

    src = Path(__file__).resolve().parents[1].joinpath("apps/immoweb/publishing.py").read_text(
        encoding="utf-8"
    )
    # portals_feed body must use brand_site_filter, not bare status=active only
    assert "async def portals_feed" in src
    assert "brand_site_filter(agency" in src or 'brand_site_filter(agency["id"])' in src
    assert 'with_not_trashed({"agency_id": agency["id"], "status": "active"})' not in src
