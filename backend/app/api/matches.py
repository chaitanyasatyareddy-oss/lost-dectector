"""AI Matching endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from app.agents.orchestrator import get_orchestrator
from app.database.repository import DatabaseRepository, get_repository
from app.schemas.models import MatchAnalyzeRequest, MatchDecisionRequest
from app.utils.security import redact_private_item_fields, require_auth_payload

router = APIRouter(prefix="/api/matches", tags=["Matches"])


def _enrich_match(
    repo: DatabaseRepository,
    match: dict[str, Any],
    viewer_id: str,
    is_admin: bool,
) -> dict[str, Any]:
    lost = repo.get_lost_item(match["lost_item_id"])
    found = repo.get_found_item(match["found_item_id"])
    verif_q = repo.get_verification_questions_for_match(match["id"])
    verif_r = repo.get_verification_response_for_match(match["id"])
    recovery = repo.get_recovery_by_match(match["id"])
    return {
        **match,
        "lost_item": redact_private_item_fields(lost, viewer_id, is_admin) if lost else None,
        "found_item": redact_private_item_fields(found, viewer_id, is_admin) if found else None,
        "verification_status": verif_q["status"] if verif_q else None,
        "verification_decision": verif_r["reviewer_decision"] if verif_r else None,
        "recovery_status": recovery["status"] if recovery else None,
        "recovery_id": recovery["id"] if recovery else None,
    }


@router.post("/analyze")
async def analyze_matches(
    payload: MatchAnalyzeRequest,
    auth: dict[str, Any] = Depends(require_auth_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    item = repo.get_lost_item(payload.item_id) if payload.item_type == "lost" else repo.get_found_item(payload.item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item report not found.")
    result = await get_orchestrator().run_report_pipeline(
        repo, item_type=payload.item_type, item_id=payload.item_id, is_demo=bool(item.get("is_demo"))
    )
    return result


@router.get("")
def list_matches(
    auth: dict[str, Any] = Depends(require_auth_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    is_admin = auth.get("role") == "admin"
    raw_matches = repo.list_matches(auth["sub"], is_admin=is_admin)
    enriched = [_enrich_match(repo, m, auth["sub"], is_admin) for m in raw_matches]
    return {"matches": enriched}


def _assert_match_access(
    repo: DatabaseRepository,
    match: dict[str, Any],
    viewer: dict[str, Any],
    allow_demo: bool = False,
) -> None:
    if viewer.get("role") == "admin" or repo.is_admin(viewer["sub"]):
        return
    if allow_demo and match.get("is_demo"):
        return
    lost = repo.get_lost_item(match["lost_item_id"])
    found = repo.get_found_item(match["found_item_id"])
    involved = {
        lost["user_id"] if lost else None,
        found["user_id"] if found else None,
    }
    if viewer["sub"] not in involved:
        raise HTTPException(status_code=403, detail="Not authorized to access or modify this match.")


@router.get("/{match_id}")
def get_match_detail(
    match_id: str,
    auth: dict[str, Any] = Depends(require_auth_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    match = repo.get_match(match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found.")
    _assert_match_access(repo, match, auth, allow_demo=True)
    is_admin = auth.get("role") == "admin"
    return {"match": _enrich_match(repo, match, auth["sub"], is_admin)}


@router.post("/{match_id}/decision")
def decide_match(
    match_id: str,
    payload: MatchDecisionRequest,
    auth: dict[str, Any] = Depends(require_auth_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    match = repo.get_match(match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found.")
    _assert_match_access(repo, match, auth, allow_demo=False)
    new_status = "rejected" if payload.action == "reject" else "reported_incorrect"
    updated = repo.update_match_status(match_id, new_status)
    repo.log_audit(auth["sub"], f"match_{new_status}", "item_matches", match_id, {"reason": payload.reason})
    return {"match": updated}
