"""OMNIA — Micro-tour video (M5.S4.3, Sprint 3 · Item #5).

2 modalità:

1. **Ken Burns** (gratuito, sempre disponibile)
   - Zoom + pan su 1..N foto → video 15s H.264 MP4
   - Nessun costo compute esterno, ffmpeg locale
   - Disponibile su portale B2C ImmobilCloud + annunci privati UGC

2. **Sora 2 premium** (12 crediti, riservato al gestionale agenzia)
   - Video AI 15s con generation prompt CRM-aware
   - Costo Sora ~€0.90-1.10, prezzo 12 crediti = €3.60, margine 72%
   - NOTA: integrazione Sora 2 richiede playbook Emergent dedicata → v1 STUB
     con endpoint 501 e TODO in D-063. Ken Burns è completamente funzionante.

Endpoints:
  POST /api/app/videos/kenburns/property/{pid} — genera video da foto del property (auth)
  POST /api/cloud/videos/kenburns/property/{pid} — pubblico per privati listings (M3.S5)
  POST /api/app/videos/sora2/property/{pid}    — stub v1
  GET  /api/app/videos/{video_id}              — status/download
"""
from __future__ import annotations
import asyncio
import io
import logging
import os
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional
from uuid import uuid4

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from shared.auth.dependencies import require_roles, get_optional_user
from shared.db.connection import Database
from apps.billing.plans import CREDIT_COSTS

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/videos", tags=["videos"])
public_router = APIRouter(prefix="/videos", tags=["videos-public"])

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

def _video_root() -> Path:
    """Durable cache dir — never rely on bare /tmp alone (Railway redeploy wipes it).

    Prefer OMNIA_VIDEO_ROOT, else LOCAL_STORAGE_ROOT/omnia_videos_cache (same volume
    as Object Storage local backend), else /tmp fallback for bare local runs.
    """
    raw = (os.environ.get("OMNIA_VIDEO_ROOT") or "").strip()
    if raw:
        root = Path(raw)
    else:
        try:
            from shared.storage.objstore import _local_root
            root = _local_root() / "omnia_videos_cache"
        except Exception:
            root = Path("/tmp/omnia_videos")
    root.mkdir(exist_ok=True, parents=True)
    return root


VIDEO_ROOT = _video_root()
DEFAULT_DURATION_S = 15
DEFAULT_FPS = 30
DEFAULT_W = 1920
DEFAULT_H = 1080
# Upscale canvas slightly above output so pan/crop stays sharp
SCALE_W = 2200
SCALE_H = 1240
MAX_PHOTOS = 8
# Prefer frames with at least this short side when larger shots exist
MIN_PREFERRED_SIDE = 720
WATERMARK_TEXT = "Powered by OMNIA"


def _video_storage_path(video_id: str) -> str:
    return f"omnia/videos/{video_id}.mp4"


def _video_media_url(video_id: str) -> str:
    return f"/api/media/{_video_storage_path(video_id)}"


def _persist_video_mp4(video_id: str, local_path: Path) -> dict:
    """Copy MP4 into Object Storage (Railway volume / .media). Returns DB fields."""
    from shared.storage.objstore import put_object

    data = local_path.read_bytes()
    if len(data) < 500:
        raise RuntimeError("video_file_too_small")
    storage_path = _video_storage_path(video_id)
    put_object(storage_path, data, "video/mp4")
    return {
        "file_path": str(local_path),
        "storage_path": storage_path,
        "download_url": _video_media_url(video_id),
    }


def _video_bytes_available(doc: dict) -> bool:
    """True if local cache or Object Storage still holds the MP4."""
    fp = doc.get("file_path")
    if fp and Path(fp).is_file() and Path(fp).stat().st_size > 500:
        return True
    storage_path = doc.get("storage_path")
    if not storage_path:
        # Legacy rows only had /tmp file_path — try media convention
        vid = doc.get("id")
        if vid:
            storage_path = _video_storage_path(vid)
    if not storage_path:
        return False
    try:
        from shared.storage.objstore import _backend, _local_root, get_object
        if _backend() == "local":
            dest = _local_root() / storage_path.lstrip("/")
            return dest.is_file() and dest.stat().st_size > 500
        binary, _ct = get_object(storage_path)
        return len(binary) > 500
    except Exception:
        return False



def _video_job_filter(
    video_id: str,
    *,
    agency_id: Optional[str] = None,
    property_id: Optional[str] = None,
    agency_key_required: bool = True,
) -> Dict[str, Any]:
    """Atomic scope for video job mutations (tenant or UGC null agency).

    System/background jobs are not HTTP-scoped; they bind to the video's
    creation-time agency_id + property_id so a swapped id cannot retarget
    another tenant's document.
    """
    flt: Dict[str, Any] = {"id": video_id}
    if agency_key_required:
        flt["agency_id"] = agency_id  # may be None for UGC
    if property_id:
        flt["property_id"] = property_id
    return flt


async def _mark_video_expired(
    db,
    video_id: str,
    *,
    agency_id: Optional[str] = None,
    property_id: Optional[str] = None,
) -> None:
    await db.videos.update_one(
        _video_job_filter(video_id, agency_id=agency_id, property_id=property_id),
        {"$set": {
            "status": "failed",
            "error": "video_expired",
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }},
    )


async def hydrate_ready_video(db, doc: Optional[dict]) -> Optional[dict]:
    """If status=ready but bytes are gone (ephemeral /tmp), flip to failed/expired.

    Returns the (possibly updated) doc, or None if missing.
    """
    if not doc:
        return None
    if doc.get("status") != "ready":
        return doc
    if _video_bytes_available(doc):
        # Heal legacy download_url to media path when storage exists
        if doc.get("storage_path") and not (doc.get("download_url") or "").startswith("/api/media/"):
            healed = {
                "download_url": _video_media_url(doc["id"]),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
            await db.videos.update_one(
                _video_job_filter(
                    doc["id"],
                    agency_id=doc.get("agency_id"),
                    property_id=doc.get("property_id"),
                ),
                {"$set": healed},
            )
            doc = {**doc, **healed}
        return doc
    await _mark_video_expired(
        db,
        doc["id"],
        agency_id=doc.get("agency_id"),
        property_id=doc.get("property_id"),
    )
    return {
        **doc,
        "status": "failed",
        "error": "video_expired",
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

class KenBurnsRequest(BaseModel):
    duration_s: int = Field(default=DEFAULT_DURATION_S, ge=5, le=30)
    photo_urls: Optional[List[str]] = None  # if None → use property.photos


class VideoDoc(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    agency_id: Optional[str] = None
    property_id: Optional[str] = None
    mode: Literal["ken_burns", "sora2"]
    status: Literal["pending", "processing", "ready", "failed", "deleted"] = "pending"
    file_path: Optional[str] = None
    download_url: Optional[str] = None
    duration_s: int = DEFAULT_DURATION_S
    photos_count: int = 0
    error: Optional[str] = None
    credits_charged: int = 0
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


# ---------------------------------------------------------------------------
# Ken Burns core (ffmpeg)
# ---------------------------------------------------------------------------

def _api_public_base() -> str:
    """Absolute API origin for workers (Railway sets OMNIA_API_PUBLIC_URL)."""
    return (
        os.environ.get("OMNIA_API_PUBLIC_URL")
        or os.environ.get("PUBLIC_BASE_URL")
        or ""
    ).rstrip("/") or "http://127.0.0.1:8001"


async def _download_photo(url: str, dest: Path) -> bool:
    """Fetch a photo URL to disk. Returns True on success.

    B2C listings store `/api/media/...` Object Storage paths — resolve those
    in-process (HTTP loopback often fails in Railway workers → no_photos_downloaded).
    """
    try:
        if url.startswith("/api/media/"):
            from shared.storage.objstore import ObjStoreError, get_object
            storage_path = url[len("/api/media/"):]
            try:
                binary, _mime = get_object(storage_path)
            except ObjStoreError as e:
                logger.warning("photo objstore miss: %s (%s)", storage_path, e)
                return False
            if len(binary) < 500:
                return False
            dest.write_bytes(binary)
            return True

        if url.startswith("/api/public/property/") or (
            url.startswith("/") and not url.startswith("//")
        ):
            url = _api_public_base() + url

        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
            r = await client.get(url)
        if r.status_code >= 400 or len(r.content) < 500:
            return False
        dest.write_bytes(r.content)
        return True
    except Exception as e:
        logger.warning("photo download failed: %s (%s)", url, e)
        return False


def _image_pixel_score(path: Path) -> tuple[int, int]:
    """Return (pixels, min_side) for ranking; (0,0) if unreadable."""
    try:
        from PIL import Image
        with Image.open(path) as im:
            w, h = im.size
        return (int(w) * int(h), min(int(w), int(h)))
    except Exception:
        return (0, 0)


def _select_best_frames(images: List[Path], *, limit: int = MAX_PHOTOS) -> List[Path]:
    """Prefer sharper / larger shots so Ken Burns does not upscale soft phone thumbs."""
    ranked = sorted(
        ((_image_pixel_score(p), p) for p in images),
        key=lambda t: (t[0][0], t[0][1]),
        reverse=True,
    )
    preferred = [p for (px, mn), p in ranked if mn >= MIN_PREFERRED_SIDE]
    pool = preferred if len(preferred) >= 2 else [p for _, p in ranked]
    return pool[:limit]


def _run_ken_burns_ffmpeg(images: List[Path], out_path: Path, duration_s: int) -> None:
    """Build a video via ffmpeg with slow pan + crossfade (1080p, higher CRF quality).

    Uses lanczos scale and a light pan (3%) so low-res sources are not
    aggressively zoomed into noise. Encode: libx264 preset medium / CRF 18.
    """
    n = len(images)
    fade_dur = 1  # 1s crossfade between images
    # Total effective duration = n*per_image - (n-1)*fade → per_image = (dur + (n-1)*fade) / n
    per_image = max(3, (duration_s + (n - 1) * fade_dur + n - 1) // n)
    fps = DEFAULT_FPS
    out_w, out_h = DEFAULT_W, DEFAULT_H
    scale_w, scale_h = SCALE_W, SCALE_H

    filter_parts = []
    for i in range(n):
        # Gentle pan — 3% (was 5%): less “zoom into grain” on small uploads
        direction = ["e", "w", "n", "s"][i % 4]
        pan_x = {"e": f"'iw*0.03*t/{per_image}'", "w": f"'iw*0.03*(1-t/{per_image})'",
                 "n": "0", "s": "0"}[direction]
        pan_y = {"e": "0", "w": "0",
                 "n": f"'ih*0.03*t/{per_image}'", "s": f"'ih*0.03*(1-t/{per_image})'"}[direction]
        filter_parts.append(
            f"[{i}:v]scale={scale_w}:{scale_h}:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop={out_w}:{out_h}:x={pan_x}:y={pan_y},"
            f"unsharp=5:5:0.4:5:5:0.0,"
            f"setsar=1,fps={fps}[v{i}]"
        )

    # Concat with crossfades between consecutive clips
    if n == 1:
        filter_parts.append("[v0]null[outv]")
    else:
        current = "v0"
        cumulative_offset = per_image - fade_dur
        for i in range(1, n):
            next_out = f"m{i}" if i < n - 1 else "outv"
            filter_parts.append(
                f"[{current}][v{i}]xfade=transition=fade:duration={fade_dur}:offset={cumulative_offset}[{next_out}]"
            )
            current = next_out
            cumulative_offset += per_image - fade_dur

    filter_complex = ";".join(filter_parts)

    cmd = ["ffmpeg", "-y"]
    for img in images:
        cmd.extend(["-loop", "1", "-t", str(per_image), "-i", str(img)])
    cmd.extend([
        "-filter_complex", filter_complex,
        "-map", "[outv]",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-r", str(fps),
        "-t", str(duration_s),
        "-movflags", "+faststart",
        str(out_path),
    ])
    logger.info(
        "running ffmpeg ken burns: images=%d duration=%ds out=%dx%d crf=18",
        n, duration_s, out_w, out_h,
    )
    # 1080p medium preset can take longer than ultrafast 720p
    result = subprocess.run(cmd, capture_output=True, timeout=240)
    if result.returncode != 0:
        stderr_text = result.stderr.decode(errors="replace")
        error_lines = [ln for ln in stderr_text.splitlines()
                       if any(m in ln.lower() for m in ("error", "invalid", "no such", "not found", "failed"))]
        tail = "\n".join(error_lines[-6:]) or stderr_text[-800:]
        raise RuntimeError(f"ffmpeg failed rc={result.returncode}: {tail}")


async def _generate_ken_burns(
    video_id: str,
    property_id: Optional[str],
    photo_urls: List[str],
    duration_s: int,
    db,
    *,
    agency_id: Optional[str] = None,
) -> None:
    """Async task: download photos → pick sharpest → run ffmpeg → update video doc."""
    workdir = Path(tempfile.mkdtemp(prefix=f"kb_{video_id[:8]}_"))
    scope = _video_job_filter(video_id, agency_id=agency_id, property_id=property_id)
    try:
        # Download all candidates (cap above MAX so we can rank by resolution)
        images: List[Path] = []
        for i, url in enumerate(photo_urls[: max(MAX_PHOTOS * 2, MAX_PHOTOS)]):
            dest = workdir / f"img_{i:02d}.jpg"
            if await _download_photo(url, dest):
                images.append(dest)
        if not images:
            await db.videos.update_one(scope, {"$set": {
                "status": "failed", "error": "no_photos_downloaded",
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }})
            return
        images = _select_best_frames(images, limit=MAX_PHOTOS)
        # Render into durable cache, then Object Storage (survives Railway redeploy)
        out_path = _video_root() / f"{video_id}.mp4"
        await db.videos.update_one(scope, {"$set": {"status": "processing"}})
        await asyncio.to_thread(_run_ken_burns_ffmpeg, images, out_path, duration_s)
        persisted = await asyncio.to_thread(_persist_video_mp4, video_id, out_path)
        await db.videos.update_one(scope, {"$set": {
            "status": "ready",
            **persisted,
            "photos_count": len(images),
            "error": None,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }})
    except Exception as e:
        logger.exception("ken burns generation failed")
        await db.videos.update_one(scope, {"$set": {
            "status": "failed",
            "error": f"{type(e).__name__}: {str(e)[:200]}",
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }})
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _load_property(db, pid: str, agency_id: Optional[str] = None) -> dict:
    q: Dict[str, Any] = {"id": pid}
    if agency_id:
        q["agency_id"] = agency_id
    p = await db.properties.find_one(q)
    if not p:
        raise HTTPException(status_code=404, detail="property_not_found")
    return p


def _property_photo_urls(prop: dict, base_url: str) -> List[str]:
    """Prefer stored media/http URLs; fall back to public photo index.

    Media paths (`/api/media/...`) are downloaded via objstore in `_download_photo`.
    Public index URLs need an absolute `base_url` (OMNIA_API_PUBLIC_URL).
    """
    photos = prop.get("photos") or []
    pid = prop["id"]
    base = (base_url or "").rstrip("/")
    urls: List[str] = []
    for i, ph in enumerate(photos):
        raw = (ph.get("url") or "").strip() if isinstance(ph, dict) else ""
        if raw.startswith("/api/media/") or raw.startswith("http://") or raw.startswith("https://"):
            urls.append(raw)
        elif raw.startswith("data:"):
            # Worker cannot stream data-URLs reliably — use public index
            urls.append(f"{base}/api/public/property/{pid}/photo/{i}")
        elif raw:
            urls.append(raw if raw.startswith("http") else f"{base}{raw}" if raw.startswith("/") else raw)
        else:
            urls.append(f"{base}/api/public/property/{pid}/photo/{i}")
    return urls


from shared.auth.tenant import arequire_agency as _agency_id


# ---------------------------------------------------------------------------
# Ken Burns endpoints
# ---------------------------------------------------------------------------

@router.post("/kenburns/property/{pid}", status_code=501)
async def kenburns_from_property_gated(
    pid: str,
    body: KenBurnsRequest,
    user: dict = Depends(require_roles("agent", "agency_admin", "super_admin")),
):
    """D-064 · Ken Burns NON è disponibile nel gestionale agenzia.

    Strategia commerciale: nel gestionale l'agente usa **Sora 2 premium**
    (12 crediti = €3.60, margine 72%). Ken Burns gratuito è riservato al
    portale B2C ImmobilCloud + annunci privati UGC, dove è funzionale a
    riempire il portale di contenuti video senza costi per l'utente finale.

    Ken Burns qui dentro cannibalizzerebbe la revenue Sora 2.
    """
    raise HTTPException(
        status_code=501,
        detail=(
            "kenburns_disabled_in_agency: usa Sora 2 premium (12 crediti) — "
            "Ken Burns è disponibile solo sul portale B2C /api/cloud/videos/..."
        ),
    )


async def enqueue_ken_burns_for_property(
    prop: dict,
    *,
    duration_s: int = DEFAULT_DURATION_S,
    photo_urls: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Shared enqueue for public scheda + B2C owner (Sell flow)."""
    db = Database.get()
    pid = prop.get("id")
    if not pid:
        raise HTTPException(status_code=422, detail="property_id_missing")
    base = _api_public_base()
    urls = photo_urls or _property_photo_urls(prop, base)
    if not urls:
        raise HTTPException(status_code=422, detail="no_photos_available")
    doc = VideoDoc(
        property_id=pid,
        mode="ken_burns",
        status="pending",
        duration_s=duration_s,
        photos_count=len(urls),
    ).model_dump()
    await db.videos.insert_one(doc)
    asyncio.create_task(
        _generate_ken_burns(
            doc["id"],
            pid,
            urls,
            duration_s,
            db,
            agency_id=doc.get("agency_id"),
        )
    )
    return {
        "video_id": doc["id"],
        "status": "pending",
        "poll_url": f"/api/cloud/videos/{doc['id']}",
    }


def _best_effort_purge_video_bytes(doc: dict) -> None:
    """Remove local/cache/objstore MP4 if present (never raise to caller)."""
    try:
        fp = doc.get("file_path")
        if fp:
            p = Path(fp)
            if p.is_file():
                p.unlink(missing_ok=True)
    except Exception:
        logger.debug("purge local video failed id=%s", doc.get("id"), exc_info=True)
    storage_path = doc.get("storage_path")
    if not storage_path and doc.get("id"):
        storage_path = f"omnia/videos/{doc['id']}.mp4"
    if storage_path:
        try:
            from shared.storage.objstore import delete_object
            delete_object(storage_path)
        except Exception:
            logger.debug("purge storage video failed id=%s", doc.get("id"), exc_info=True)


async def soft_delete_owner_ken_burns(db, property_id: str) -> Dict[str, Any]:
    """Owner removes micro-tour from listing: hide from scheda + best-effort purge bytes."""
    now = datetime.now(timezone.utc).isoformat()
    cur = db.videos.find(
        {
            "property_id": property_id,
            "mode": "ken_burns",
            "agency_id": None,
            "status": {"$ne": "deleted"},
        },
        {"_id": 0},
    )
    docs = await cur.to_list(length=50)
    if not docs:
        return {"ok": True, "deleted": 0}
    ids = [d["id"] for d in docs if d.get("id")]
    await db.videos.update_many(
        {
            "id": {"$in": ids},
            "property_id": property_id,
            "agency_id": None,
            "mode": "ken_burns",
        },
        {"$set": {
            "status": "deleted",
            "error": "owner_deleted",
            "deleted_at": now,
            "updated_at": now,
            "download_url": None,
        }},
    )
    for d in docs:
        await asyncio.to_thread(_best_effort_purge_video_bytes, d)
    return {"ok": True, "deleted": len(ids)}


@public_router.post("/kenburns/property/{pid}", status_code=202)
async def kenburns_public(pid: str, body: KenBurnsRequest):
    """Public Ken Burns generation for live private listings (M3.S5 UGC)."""
    db = Database.get()
    prop = await db.properties.find_one({
        "id": pid,
        "is_listed_on_immobilcloud": True,
        "status": "active",
        "visibility": "public",
    })
    if not prop:
        raise HTTPException(status_code=404, detail="property_not_found")
    return await enqueue_ken_burns_for_property(
        prop, duration_s=body.duration_s, photo_urls=body.photo_urls,
    )


@router.get("/{video_id}")
async def video_status(
    video_id: str,
    user: dict = Depends(require_roles("agent", "agency_admin", "super_admin")),
):
    """Agency-auth status: own agency video OR public UGC (agency_id null).

    W3: without active agency the previous optional filter fell back to bare
    ``{id}`` and leaked other tenants' videos.
    """
    db = Database.get()
    aid = await _agency_id(user)
    q = {
        "id": video_id,
        "$or": [{"agency_id": aid}, {"agency_id": None}],
    }
    doc = await db.videos.find_one(q, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="video_not_found")
    return await hydrate_ready_video(db, doc)


@public_router.get("/by-property/{pid}")
async def video_by_property_public(pid: str):
    """Latest playable Ken Burns video for a public listing (if any)."""
    db = Database.get()
    prop = await db.properties.find_one(
        {
            "id": pid,
            "is_listed_on_immobilcloud": True,
            "status": "active",
            "visibility": "public",
        },
        {"_id": 0, "id": 1},
    )
    if not prop:
        raise HTTPException(status_code=404, detail="video_not_found")
    # Walk recent jobs: hydrate flips ready→failed when /tmp bytes are gone
    # so FE gets 404 and can regenerate instead of a black <video>.
    cursor = db.videos.find(
        {"property_id": pid, "mode": "ken_burns"},
        {"_id": 0},
    ).sort("created_at", -1).limit(5)
    async for raw in cursor:
        doc = await hydrate_ready_video(db, raw)
        if doc and doc.get("status") == "ready":
            return doc
    raise HTTPException(status_code=404, detail="video_not_found")


@public_router.get("/{video_id}")
async def video_status_public(video_id: str):
    """Public poll for UGC/private listings videos only (agency_id is null).

    W3: removed fallback that returned any ``status=ready`` video by id
    (including agency-owned Ken Burns / Kling).
    """
    db = Database.get()
    doc = await db.videos.find_one({"id": video_id, "agency_id": None}, {"_id": 0})
    if not doc:
        # Agency video may be public only when its property is a public listing.
        candidate = await db.videos.find_one(
            {"id": video_id, "status": "ready", "agency_id": {"$ne": None}},
            {"_id": 0},
        )
        if candidate and candidate.get("property_id"):
            prop = await db.properties.find_one(
                {
                    "id": candidate["property_id"],
                    "agency_id": candidate["agency_id"],
                    "is_listed_on_immobilcloud": True,
                    "status": "active",
                    "visibility": "public",
                },
                {"_id": 0, "id": 1},
            )
            if prop:
                doc = candidate
    if not doc:
        raise HTTPException(status_code=404, detail="video_not_found")
    return await hydrate_ready_video(db, doc)


@router.get("/{video_id}/download")
async def video_download(video_id: str, request: Request):
    """Serve the generated MP4.

    M11 — agency-owned videos require auth (agency match or super_admin);
    public UGC videos (agency_id=None, private listings) stay public.

    Prefer Object Storage (`/api/media/omnia/videos/...`) over ephemeral /tmp.
    """
    from fastapi.responses import RedirectResponse

    db = Database.get()
    doc = await db.videos.find_one({"id": video_id})
    if not doc or doc.get("status") != "ready":
        raise HTTPException(status_code=404, detail="video_not_ready")
    if doc.get("agency_id"):
        # Fail-closed 404: unauth / wrong tenant must not oracle video existence.
        user = await get_optional_user(request)
        if not user:
            raise HTTPException(status_code=404, detail="video_not_ready")
        if user.get("role") != "super_admin" and doc["agency_id"] not in (
            user.get("agency_ids") or []
        ):
            raise HTTPException(status_code=404, detail="video_not_ready")

    storage_path = doc.get("storage_path") or _video_storage_path(video_id)
    media_url = (
        doc.get("download_url")
        if (doc.get("download_url") or "").startswith("/api/media/")
        else _video_media_url(video_id)
    )
    # Probe without loading whole file when local backend
    probe_doc = {**doc, "storage_path": storage_path}
    if _video_bytes_available(probe_doc):
        fp_raw = doc.get("file_path")
        if fp_raw and Path(fp_raw).is_file():
            return FileResponse(str(fp_raw), media_type="video/mp4", filename=f"omnia-{video_id}.mp4")
        # Durable media path (Range via /api/media)
        return RedirectResponse(url=media_url, status_code=302)

    await _mark_video_expired(db, video_id)
    raise HTTPException(status_code=410, detail="video_expired")


# ---------------------------------------------------------------------------
# fal.ai Kling 1.6 Pro image-to-video (D-047, D-065)
# ---------------------------------------------------------------------------

FAL_KLING_MODEL = "fal-ai/kling-video/v1.6/pro/image-to-video"
KLING_DURATION_S = 10    # 10s Pro (D-066)
# SoT crediti: plans.CREDIT_COSTS["micro_tour_render"] (listino €0,05/cr)
KLING_CREDIT_COST = int(CREDIT_COSTS.get("micro_tour_render") or 30)
KLING_COST_EUR_ESTIMATE = 0.88  # fal.ai ~$0.95 / 10s ≈ €0.88 · a 30 cr (€1,50) margine ~41%


def _build_kling_prompt(prop: dict) -> str:
    """CRM-aware cinematic prompt from property fields."""
    parts = ["Cinematic real estate walkthrough, slow dolly-in, natural sunlight"]
    pt = prop.get("property_type")
    if pt:
        parts.append(pt)
    city = prop.get("city")
    if city:
        parts.append(f"in {city}")
    for f in ("balcony", "garden", "parquet", "modern kitchen", "large windows"):
        if (prop.get("features") or {}).get(f.replace(" ", "_")):
            parts.append(f)
    parts.append("realistic, high quality, 24fps, elegant")
    return ", ".join(parts)


async def _generate_kling_video(
    video_id: str,
    property_id: str,
    image_url: str,
    prompt: str,
    db,
    *,
    agency_id: Optional[str] = None,
) -> None:
    """Async task: call fal.ai Kling → download output → apply watermark."""
    import fal_client

    scope = _video_job_filter(video_id, agency_id=agency_id, property_id=property_id)
    try:
        await db.videos.update_one(scope, {"$set": {"status": "processing"}})
        handler = await fal_client.submit_async(
            FAL_KLING_MODEL,
            arguments={
                "image_url": image_url,
                "prompt": prompt,
                "duration": "10",          # 10s Pro (D-066)
                "aspect_ratio": "16:9",
                "negative_prompt": "blur, low quality, distortion, watermark, text",
                "cfg_scale": 0.5,
            },
        )
        result = await handler.get()
        video_url = (result.get("video") or {}).get("url")
        if not video_url:
            raise RuntimeError(f"fal_response_missing_video_url: {result}")
        # Download output
        root = _video_root()
        raw_path = root / f"{video_id}_raw.mp4"
        async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
            r = await client.get(video_url)
        raw_path.write_bytes(r.content)
        # Apply watermark via ffmpeg
        final_path = root / f"{video_id}.mp4"
        cmd = [
            "ffmpeg", "-y", "-i", str(raw_path),
            "-vf",
            "drawtext=text='Powered by OMNIA':fontcolor=white:fontsize=18:"
            "box=1:boxcolor=black@0.4:boxborderw=6:x=w-tw-14:y=h-th-14",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(final_path),
        ]
        result_ff = subprocess.run(cmd, capture_output=True, timeout=120)
        if result_ff.returncode != 0:
            raise RuntimeError(f"watermark_failed: {result_ff.stderr.decode()[-300:]}")
        raw_path.unlink(missing_ok=True)
        persisted = await asyncio.to_thread(_persist_video_mp4, video_id, final_path)
        await db.videos.update_one(scope, {"$set": {
            "status": "ready",
            **persisted,
            "error": None,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }})

    except Exception as e:
        logger.exception("kling video generation failed")
        await db.videos.update_one(scope, {"$set": {
            "status": "failed",
            "error": f"{type(e).__name__}: {str(e)[:200]}",
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }})


# ---------------------------------------------------------------------------
# Sora 2 endpoint replaced by Kling 1.6 Pro (D-047 · fal.ai, non Sora)
# ---------------------------------------------------------------------------

@router.post("/kling/property/{pid}", status_code=202)
async def kling_from_property(
    pid: str,
    user: dict = Depends(require_roles("agent", "agency_admin", "super_admin")),
):
    """Genera micro-tour video 10s via fal.ai Kling 1.6 Pro image-to-video.

    Costo agente: CREDIT_COSTS['micro_tour_render'] (30 crediti = €1,50).
    Costo interno OMNIA: ~€0,88 (fal.ai) → margine ~41%.
    """
    db = Database.get()
    aid = await _agency_id(user)
    prop = await _load_property(db, pid, aid)

    # Wallet check + charge (12 crediti)
    agency = await db.agencies.find_one({"id": aid}, {"credits_balance": 1})
    balance = int((agency or {}).get("credits_balance") or 0)
    if balance < KLING_CREDIT_COST:
        raise HTTPException(
            status_code=402,
            detail=f"insufficient_credits: {balance}/{KLING_CREDIT_COST}",
        )

    # Get cover photo URL (must be public HTTPS for fal.ai)
    photos = prop.get("photos") or []
    cover = next((p for p in photos if p.get("is_cover")), photos[0] if photos else None)
    if not cover or not cover.get("url"):
        raise HTTPException(status_code=422, detail="no_cover_photo")
    image_url = cover["url"]
    if not image_url.startswith("http"):
        base = os.environ.get("PUBLIC_BASE_URL", "").rstrip("/")
        image_url = f"{base}{image_url}"

    # Deduct credits atomically
    r = await db.agencies.update_one(
        {"id": aid, "credits_balance": {"$gte": KLING_CREDIT_COST}},
        {"$inc": {"credits_balance": -KLING_CREDIT_COST}},
    )
    if r.modified_count == 0:
        raise HTTPException(status_code=402, detail="credit_charge_failed")

    doc = VideoDoc(
        agency_id=aid, property_id=pid, mode="sora2",  # keep "sora2" mode name for BC
        status="pending", duration_s=KLING_DURATION_S, photos_count=1,
        credits_charged=KLING_CREDIT_COST,
    ).model_dump()
    await db.videos.insert_one(doc)
    prompt = _build_kling_prompt(prop)
    asyncio.create_task(
        _generate_kling_video(
            doc["id"], pid, image_url, prompt, db, agency_id=aid
        )
    )
    return {
        "video_id": doc["id"],
        "status": "pending",
        "mode": "kling_1_6_pro",
        "duration_s": KLING_DURATION_S,
        "credits_charged": KLING_CREDIT_COST,
        "poll_url": f"/api/app/videos/{doc['id']}",
    }


@router.post("/sora2/property/{pid}")
async def sora2_from_property(
    pid: str,
    user: dict = Depends(require_roles("agent", "agency_admin", "super_admin")),
):
    """DEPRECATED — use /kling/property/{pid} instead (D-065 · fal.ai Kling replaces Sora 2)."""
    raise HTTPException(
        status_code=410,
        detail="deprecated_use_kling_endpoint: POST /api/app/videos/kling/property/{pid}",
    )
