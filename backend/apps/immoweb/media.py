"""OMNIA · Media (Object Storage passthrough).

Sprint 4 · GAP #1 — Serve i binari caricati su Object Storage (foto + video).
Rotte:
- `GET /api/media/{path:path}` — passthrough con ACL per path listing

D-095 / O1a — path sensibili (fascicolo, modulistica) NON sono serviti qui.
Accesso solo tramite endpoint autenticati (es. fascicolo download).

P-009 — `omnia/private/{user_id}/…` (foto annunci B2C) richiede sessione del
proprietario (o super_admin). Anon → 404 (non rivelare esistenza).

GTM-05D — `omnia/properties/{prop_id}/…` non è più pubblico senza filtro:
  · anon / esterno: solo se il listing passa `portal_listing_filter` (ImmobilCloud)
    oppure (con header Referer brand) la verità pubblica resta comunque
    vincolata a listing pubblico via `portal_listing_filter` come minimo comune;
    accesso CRM: utente autenticato della stessa agency (o super_admin).
Il portale pubblico preferisce `/api/public/property/{pid}/photo/{idx}`.

Il DB conserva SOLO l'url relativa `/api/media/{path}`.
"""
from __future__ import annotations

import logging
import re
from typing import Optional

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response

from shared.auth.dependencies import get_optional_user
from shared.db.connection import Database
from shared.db.public_visibility import portal_listing_filter
from shared.storage import get_object, ObjStoreError

router = APIRouter(prefix="/media", tags=["media"])
logger = logging.getLogger(__name__)

_RANGE_RE = re.compile(r"bytes=(\d*)-(\d*)")

# D-095 — never served on this public passthrough
_BLOCKED_PREFIXES = (
    "omnia/fascicolo/",
    "omnia/modulistica/",
    "omnia/ops-kyc/",
)

# P-009 — owner-scoped private B2C uploads
_B2C_PRIVATE_RE = re.compile(r"^omnia/private/([^/]+)/")

# GTM-05D — agency listing blobs
_PROPERTY_MEDIA_RE = re.compile(r"^omnia/properties/([^/]+)/")


def _normalize_path(path: str) -> str:
    return (path or "").lstrip("/")


def _is_blocked_path(path: str) -> bool:
    return any(path.startswith(prefix) for prefix in _BLOCKED_PREFIXES)


def _b2c_private_owner_id(path: str) -> Optional[str]:
    m = _B2C_PRIVATE_RE.match(path)
    return m.group(1) if m else None


def _property_id_from_media_path(path: str) -> Optional[str]:
    m = _PROPERTY_MEDIA_RE.match(path)
    return m.group(1) if m else None


def _can_read_b2c_private(user: Optional[dict], owner_id: str) -> bool:
    if not user or not owner_id:
        return False
    if user.get("role") == "super_admin":
        return True
    return user.get("id") == owner_id


def _user_in_agency(user: Optional[dict], agency_id: str) -> bool:
    if not user or not agency_id:
        return False
    if user.get("role") == "super_admin":
        return True
    ids = user.get("agency_ids") or []
    active = user.get("active_agency_id")
    if active and active == agency_id:
        return True
    return agency_id in ids


async def _authorize_property_media(path: str, request: Request) -> None:
    """404 unless listing is portal-public OR caller belongs to owning agency."""
    prop_id = _property_id_from_media_path(path)
    if not prop_id:
        return

    db = Database.get_raw()
    # Public ImmobilCloud surface — same SoT as portal photo ACL
    public_hit = await db.properties.find_one(
        portal_listing_filter({"id": prop_id}),
        {"_id": 0, "id": 1},
    )
    if public_hit:
        return

    user = await get_optional_user(request)
    prop = await db.properties.find_one(
        {"id": prop_id},
        {"_id": 0, "id": 1, "agency_id": 1},
    )
    if prop and _user_in_agency(user, prop.get("agency_id") or ""):
        return

    raise HTTPException(status_code=404, detail="not_found")


@router.get("/{path:path}")
async def serve_media(path: str, request: Request) -> Response:
    if not path or ".." in path:
        raise HTTPException(status_code=400, detail="invalid_path")
    path = _normalize_path(path)

    if _is_blocked_path(path):
        # 404: non rivelare esistenza; AuthZ via fascicolo/modulistica download
        raise HTTPException(status_code=404, detail="not_found")

    owner_id = _b2c_private_owner_id(path)
    if owner_id:
        user = await get_optional_user(request)
        if not _can_read_b2c_private(user, owner_id):
            raise HTTPException(status_code=404, detail="not_found")

    if _property_id_from_media_path(path):
        await _authorize_property_media(path, request)

    try:
        data, ct = get_object(path)
    except ObjStoreError as e:
        logger.warning("media miss path=%s err=%s", path, e)
        raise HTTPException(status_code=404, detail="not_found") from e

    size = len(data)
    # Property media: avoid shared CDN cache of formerly-private blobs after revoke
    if owner_id or _property_id_from_media_path(path):
        cache = "private, no-store"
    else:
        cache = "public, max-age=86400"
    headers = {
        "Cache-Control": cache,
        "Accept-Ranges": "bytes",
        "Content-Length": str(size),
    }

    range_header = request.headers.get("range")
    if range_header:
        m = _RANGE_RE.match(range_header.strip())
        if m:
            start_s, end_s = m.group(1), m.group(2)
            start = int(start_s) if start_s else 0
            end = int(end_s) if end_s else size - 1
            if start < 0 or end < start or start >= size:
                raise HTTPException(status_code=416, detail="invalid_range")
            end = min(end, size - 1)
            chunk = data[start : end + 1]
            headers["Content-Length"] = str(len(chunk))
            headers["Content-Range"] = f"bytes {start}-{end}/{size}"
            return Response(content=chunk, status_code=206, media_type=ct, headers=headers)
        raise HTTPException(status_code=416, detail="invalid_range")

    return Response(content=data, media_type=ct, headers=headers)
