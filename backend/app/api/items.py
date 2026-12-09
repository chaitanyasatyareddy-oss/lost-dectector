"""Lost & Found item CRUD, search/filtering, image upload, duplicate check, and AI description helper."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any, Literal

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from PIL import Image

from app.agents.image_detective import ImageDetectiveAgent
from app.agents.orchestrator import get_orchestrator
from app.config import get_settings
from app.database.repository import DatabaseRepository, get_repository
from app.schemas.models import (
    AIDescriptionHelperRequest,
    FoundItemCreate,
    LostItemCreate,
    UserItemStatusRequest,
)
from app.utils.security import (
    get_optional_user_payload,
    redact_private_item_fields,
    require_auth_payload,
)

router = APIRouter(prefix="/api/items", tags=["Items"])

CAMPUS_ZONE_COORDS = {
    "Central Library": (37.7752, -122.4191),
    "Student Union": (37.7746, -122.4184),
    "Science Building": (37.7758, -122.4178),
    "Engineering Hall": (37.7763, -122.4198),
    "Dining Commons": (37.7743, -122.4172),
    "Athletic Complex": (37.7739, -122.4205),
    "North Dorms": (37.7768, -122.4188),
    "Lecture Hall B": (37.7755, -122.4169),
}


def _resolve_coords(zone: str | None, lat: float | None, lon: float | None) -> tuple[float | None, float | None]:
    if lat is not None and lon is not None:
        return lat, lon
    if zone and zone in CAMPUS_ZONE_COORDS:
        return CAMPUS_ZONE_COORDS[zone]
    return None, None


def _detect_duplicates(repo: DatabaseRepository, item_type: str, title: str, category: str, color: str) -> list[dict[str, Any]]:
    existing = repo.list_items(item_type, category=category, page=1, limit=25)["items"]
    title_words = set(title.lower().split())
    warnings: list[dict[str, Any]] = []
    for cand in existing:
        cand_words = set(cand["title"].lower().split())
        overlap = len(title_words & cand_words) / max(1, len(title_words | cand_words))
        if overlap >= 0.45 and color.lower() in cand["color"].lower():
            warnings.append({"id": cand["id"], "title": cand["title"], "similarity": round(overlap * 100, 1)})
    return warnings[:3]


@router.post("/lost", status_code=status.HTTP_201_CREATED)
async def create_lost_item(
    payload: LostItemCreate,
    auth: dict[str, Any] = Depends(require_auth_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    lat, lon = _resolve_coords(payload.campus_zone, payload.latitude, payload.longitude)
    duplicates = _detect_duplicates(repo, "lost", payload.title, payload.category, payload.color)

    item = repo.create_lost_item(
        {
            "user_id": auth["sub"],
            "title": payload.title.strip(),
            "category": payload.category,
            "description": payload.description.strip(),
            "color": payload.color.strip(),
            "brand": payload.brand.strip() if payload.brand else None,
            "distinctive_features_public": payload.distinctive_features_public,
            "private_verification_details": payload.private_verification_details,
            "last_seen_date": payload.last_seen_date,
            "last_seen_time": payload.last_seen_time,
            "last_seen_location": payload.last_seen_location.strip(),
            "campus_zone": payload.campus_zone,
            "latitude": lat,
            "longitude": lon,
            "additional_info": payload.additional_info,
        }
    )

    orchestration = None
    if payload.run_ai_pipeline:
        orchestration = await get_orchestrator().run_report_pipeline(
            repo, item_type="lost", item_id=item["id"], is_demo=False
        )
        item = repo.get_lost_item(item["id"]) or item

    return {
        "item": item,
        "possible_duplicates": duplicates,
        "orchestration": orchestration,
    }


@router.post("/found", status_code=status.HTTP_201_CREATED)
async def create_found_item(
    payload: FoundItemCreate,
    auth: dict[str, Any] = Depends(require_auth_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    lat, lon = _resolve_coords(payload.campus_zone, payload.latitude, payload.longitude)
    duplicates = _detect_duplicates(repo, "found", payload.title, payload.category, payload.color)

    high_value_categories = {"Wallet", "Phone", "Laptop", "Student ID", "Keys", "Watch"}
    restrict_loc = payload.is_valuable_restricted or (payload.category in high_value_categories)

    item = repo.create_found_item(
        {
            "user_id": auth["sub"],
            "title": payload.title.strip(),
            "category": payload.category,
            "description": payload.description.strip(),
            "color": payload.color.strip(),
            "brand": payload.brand.strip() if payload.brand else None,
            "distinctive_features_public": payload.distinctive_features_public,
            "private_verification_details": payload.private_verification_details,
            "found_date": payload.found_date,
            "found_time": payload.found_time,
            "found_location": payload.found_location.strip(),
            "campus_zone": payload.campus_zone,
            "latitude": lat,
            "longitude": lon,
            "additional_observations": payload.additional_observations,
            "is_valuable_restricted": restrict_loc,
        }
    )

    orchestration = None
    if payload.run_ai_pipeline:
        orchestration = await get_orchestrator().run_report_pipeline(
            repo, item_type="found", item_id=item["id"], is_demo=False
        )
        item = repo.get_found_item(item["id"]) or item

    return {
        "item": item,
        "possible_duplicates": duplicates,
        "orchestration": orchestration,
    }


@router.get("/lost")
def list_lost_items(
    search: str | None = None,
    category: str | None = None,
    location: str | None = None,
    date_from: str | None = None,
    color: str | None = None,
    sort: str = Query(default="newest", pattern="^(newest|match_score)$"),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=12, ge=1, le=50),
    viewer: dict[str, Any] | None = Depends(get_optional_user_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    viewer_id = viewer["sub"] if viewer else None
    is_admin = bool(viewer and viewer.get("role") == "admin")
    result = repo.list_items(
        "lost",
        search=search,
        category=category,
        location=location,
        date_from=date_from,
        color=color,
        sort=sort,
        page=page,
        limit=limit,
    )
    result["items"] = [redact_private_item_fields(it, viewer_id, is_admin) for it in result["items"]]
    return result


@router.get("/found")
def list_found_items(
    search: str | None = None,
    category: str | None = None,
    location: str | None = None,
    date_from: str | None = None,
    color: str | None = None,
    sort: str = Query(default="newest", pattern="^(newest|match_score)$"),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=12, ge=1, le=50),
    viewer: dict[str, Any] | None = Depends(get_optional_user_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    viewer_id = viewer["sub"] if viewer else None
    is_admin = bool(viewer and viewer.get("role") == "admin")
    result = repo.list_items(
        "found",
        search=search,
        category=category,
        location=location,
        date_from=date_from,
        color=color,
        sort=sort,
        page=page,
        limit=limit,
    )
    result["items"] = [redact_private_item_fields(it, viewer_id, is_admin) for it in result["items"]]
    return result


@router.get("/categories")
def list_public_categories(
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    return {"categories": repo.list_categories(active_only=True)}


@router.get("/my")
def my_items(
    auth: dict[str, Any] = Depends(require_auth_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    lost = repo.list_items("lost", user_id=auth["sub"], page=1, limit=50)["items"]
    found = repo.list_items("found", user_id=auth["sub"], page=1, limit=50)["items"]
    return {"lost_items": lost, "found_items": found}


@router.get("/{item_id}")
def get_item_detail(
    item_id: str,
    item_type: Literal["lost", "found"] | None = None,
    viewer: dict[str, Any] | None = Depends(get_optional_user_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    item = None
    resolved_type = item_type
    if item_type == "lost":
        item = repo.get_lost_item(item_id)
    elif item_type == "found":
        item = repo.get_found_item(item_id)
    else:
        item = repo.get_lost_item(item_id)
        if item:
            resolved_type = "lost"
        else:
            item = repo.get_found_item(item_id)
            if item:
                resolved_type = "found"

    if not item or item.get("status") == "removed":
        raise HTTPException(status_code=404, detail="Item report not found.")

    viewer_id = viewer["sub"] if viewer else None
    is_admin = bool(viewer and viewer.get("role") == "admin")
    sanitized = redact_private_item_fields(item, viewer_id, is_admin)
    sanitized["item_type"] = resolved_type
    return {"item": sanitized}


@router.post("/{item_type}/{item_id}/images", status_code=status.HTTP_201_CREATED)
async def upload_item_image(
    item_type: Literal["lost", "found"],
    item_id: str,
    file: UploadFile = File(...),
    reanalyze: bool = True,
    auth: dict[str, Any] = Depends(require_auth_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    settings = get_settings()
    item = repo.get_lost_item(item_id) if item_type == "lost" else repo.get_found_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Target item report not found.")
    if item["user_id"] != auth["sub"] and auth.get("role") != "admin":
        raise HTTPException(status_code=403, detail="You can only attach images to your own reports.")

    mime = (file.content_type or "").lower()
    if mime not in settings.allowed_mime_types:
        raise HTTPException(status_code=400, detail="Unsupported image format. Allowed: JPG, JPEG, PNG, WEBP.")

    raw = await file.read()
    if not raw or len(raw) > settings.max_upload_bytes:
        raise HTTPException(status_code=400, detail="File must be non-empty and under 10 MB.")

    ext = ".png" if "png" in mime else (".webp" if "webp" in mime else ".jpg")
    user_dir = settings.uploads_dir / auth["sub"]
    user_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{item_type}_{item_id}_{uuid.uuid4().hex[:8]}{ext}"
    dest = user_dir / filename
    dest.write_bytes(raw)

    try:
        with Image.open(dest) as img:
            img.verify()
    except Exception as exc:
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="Uploaded file is not a valid image.") from exc

    vision = ImageDetectiveAgent().analyze_item(item, [str(dest)])
    object_key = f"{auth['sub']}/{filename}"
    supabase_public_url = repo.upload_to_supabase_storage(object_key, raw, mime)
    public_url = supabase_public_url or f"/uploads/{auth['sub']}/{filename}"
    image_record = repo.create_item_image(
        {
            "item_type": item_type,
            "item_id": item_id,
            "storage_path": str(dest),
            "public_url": public_url,
            "mime_type": mime,
            "file_size": len(raw),
            "ai_vision_analysis": vision,
            "uploaded_by": auth["sub"],
        }
    )

    orchestration = None
    if reanalyze:
        orchestration = await get_orchestrator().run_report_pipeline(
            repo, item_type=item_type, item_id=item_id, is_demo=False
        )

    return {"image": image_record, "vision_analysis": vision, "orchestration": orchestration}


@router.delete("/images/{image_id}")
def delete_item_image(
    image_id: str,
    auth: dict[str, Any] = Depends(require_auth_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    img = repo.get_image_by_id(image_id)
    if not img:
        raise HTTPException(status_code=404, detail="Image not found.")
    if img["uploaded_by"] != auth["sub"] and auth.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to delete this image.")
    local_path = Path(img["storage_path"])
    local_path.unlink(missing_ok=True)
    repo.delete_from_supabase_storage(f"{img['uploaded_by']}/{local_path.name}")
    repo.delete_image(image_id)
    return {"deleted": True, "image_id": image_id}


@router.patch("/{item_type}/{item_id}/status")
def update_own_item_status(
    item_type: Literal["lost", "found"],
    item_id: str,
    payload: UserItemStatusRequest,
    auth: dict[str, Any] = Depends(require_auth_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    item = repo.get_lost_item(item_id) if item_type == "lost" else repo.get_found_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item report not found.")
    if item["user_id"] != auth["sub"] and auth.get("role") != "admin":
        raise HTTPException(status_code=403, detail="You can only update your own reports.")
    repo.update_item_status(item_type, item_id, payload.status)
    repo.log_audit(auth["sub"], f"user_item_{payload.status}", f"{item_type}_items", item_id, {})
    updated = repo.get_lost_item(item_id) if item_type == "lost" else repo.get_found_item(item_id)
    return {"item": updated}


@router.post("/ai-description")
def generate_ai_description(
    payload: AIDescriptionHelperRequest,
    _auth: dict[str, Any] = Depends(require_auth_payload),
) -> dict[str, Any]:
    """AI Description Generator helper for reporting lost or found items cleanly."""
    settings = get_settings()
    if settings.is_gemini_configured:
        try:
            from google import genai

            client = genai.Client(api_key=settings.gemini_api_key)
            prompt = (
                f"Write a concise, privacy-safe 2-sentence public lost-and-found description for: "
                f"Title={payload.title}, Category={payload.category}, Color={payload.color}, "
                f"Brand={payload.brand or 'Unknown'}, Keywords={payload.keywords or 'None'}. "
                "Do not include personal IDs or secret markings."
            )
            resp = client.models.generate_content(model=settings.gemini_model, contents=prompt)
            if resp.text:
                return {"suggested_description": resp.text.strip(), "mode": "gemini_ai"}
        except Exception:
            pass

    brand_part = f"{payload.brand} " if payload.brand else ""
    keywords_part = f" Notable details: {payload.keywords.strip()}." if payload.keywords else ""
    suggestion = (
        f"{payload.color} {brand_part}{payload.category.lower()} ({payload.title}).{keywords_part} "
        "Please keep unique private markings in the protected verification field rather than the public summary."
    )
    return {"suggested_description": suggestion, "mode": "template"}
