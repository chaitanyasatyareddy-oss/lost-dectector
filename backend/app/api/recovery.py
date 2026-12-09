"""Recovery Coordination & Handover Tracking endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from app.agents.notification_agent import NotificationAgent
from app.database.repository import DatabaseRepository, get_repository
from app.schemas.models import RecoveryCreateRequest, RecoveryStatusUpdateRequest
from app.utils.security import require_auth_payload

router = APIRouter(prefix="/api/recovery", tags=["Recovery"])


def _enrich_recovery(repo: DatabaseRepository, rec: dict[str, Any]) -> dict[str, Any]:
    match = repo.get_match(rec["match_id"])
    lost = repo.get_lost_item(match["lost_item_id"]) if match else None
    found = repo.get_found_item(match["found_item_id"]) if match else None
    return {
        **rec,
        "item_title": lost["title"] if lost else (found["title"] if found else "Matched Item"),
        "category": lost["category"] if lost else (found["category"] if found else "Other"),
        "overall_score": match["overall_score"] if match else None,
        "confidence_level": match["confidence_level"] if match else None,
    }


@router.post("/request")
def create_recovery_request(
    payload: RecoveryCreateRequest,
    auth: dict[str, Any] = Depends(require_auth_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    match = repo.get_match(payload.match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found.")
    lost = repo.get_lost_item(match["lost_item_id"])
    found = repo.get_found_item(match["found_item_id"])
    if not lost or not found:
        raise HTTPException(status_code=404, detail="Items missing.")
    if auth["sub"] not in (lost["user_id"], found["user_id"]) and auth.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Not authorized for this match.")

    existing = repo.get_recovery_by_match(match["id"])
    initial_status = existing["status"] if existing else "Match Found"
    rec = repo.upsert_recovery_request(
        {
            "match_id": match["id"],
            "lost_owner_id": lost["user_id"],
            "finder_id": found["user_id"],
            "status": initial_status,
            "handover_location_private": payload.handover_location_private,
            "handover_scheduled_at": payload.handover_scheduled_at,
        }
    )
    return {"recovery": _enrich_recovery(repo, rec)}


@router.get("")
def list_recoveries(
    auth: dict[str, Any] = Depends(require_auth_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    is_admin = auth.get("role") == "admin"
    records = repo.list_recoveries(auth["sub"], is_admin=is_admin)
    return {"recoveries": [_enrich_recovery(repo, r) for r in records]}


@router.get("/{recovery_id}")
def get_recovery(
    recovery_id: str,
    auth: dict[str, Any] = Depends(require_auth_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    rec = repo.get_recovery_by_id(recovery_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Recovery record not found.")
    is_admin = auth.get("role") == "admin"
    if not is_admin and auth["sub"] not in (rec["lost_owner_id"], rec["finder_id"]):
        match = repo.get_match(rec["match_id"])
        if not (match and match.get("is_demo")):
            raise HTTPException(status_code=403, detail="Not authorized to view this recovery record.")
    return {"recovery": _enrich_recovery(repo, rec)}


@router.patch("/{recovery_id}/status")
def update_recovery_status(
    recovery_id: str,
    payload: RecoveryStatusUpdateRequest,
    auth: dict[str, Any] = Depends(require_auth_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    rec = repo.get_recovery_by_id(recovery_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Recovery record not found.")

    is_admin = auth.get("role") == "admin"
    is_owner = auth["sub"] == rec["lost_owner_id"]
    is_finder = auth["sub"] == rec["finder_id"]
    if not (is_admin or is_owner or is_finder):
        raise HTTPException(status_code=403, detail="Not authorized to update this recovery.")

    updates: dict[str, Any] = {}
    if payload.handover_location_private is not None:
        updates["handover_location_private"] = payload.handover_location_private
    if payload.handover_scheduled_at is not None:
        if rec["status"] not in ("Verification Approved", "Handover Scheduled") and not is_admin:
            raise HTTPException(
                status_code=400,
                detail="Ownership verification must be approved before scheduling handover.",
            )
        updates["handover_scheduled_at"] = payload.handover_scheduled_at
        updates["status"] = "Handover Scheduled"

    if payload.dispute_reason:
        updates["dispute_reason"] = payload.dispute_reason
        updates["status"] = "Disputed"

    if payload.confirm_handover:
        if rec["status"] not in ("Verification Approved", "Handover Scheduled", "Successfully Recovered") and not is_admin:
            raise HTTPException(status_code=400, detail="Verification approval is required before confirming handover.")
        if is_owner:
            updates["owner_confirmed"] = True
        if is_finder:
            updates["finder_confirmed"] = True
        new_owner = updates.get("owner_confirmed", rec["owner_confirmed"])
        new_finder = updates.get("finder_confirmed", rec["finder_confirmed"])
        if new_owner and new_finder:
            updates["status"] = "Successfully Recovered"
            match = repo.get_match(rec["match_id"])
            if match:
                repo.update_match_status(match["id"], "recovered")
                repo.update_item_status("lost", match["lost_item_id"], "recovered")
                repo.update_item_status("found", match["found_item_id"], "recovered")
        elif rec["status"] == "Verification Approved":
            updates["status"] = "Handover Scheduled"

    if payload.status and is_admin:
        updates["status"] = payload.status
        if payload.admin_resolution_notes:
            updates["admin_resolution_notes"] = payload.admin_resolution_notes
        updates["resolved_by"] = auth["sub"]

    updated = repo.update_recovery(recovery_id, updates)
    if updated and updated["status"] == "Successfully Recovered":
        notifier = NotificationAgent()
        for uid in {updated["lost_owner_id"], updated["finder_id"]}:
            notifier.notify_event(
                repo,
                user_id=uid,
                match_id=updated["match_id"],
                event_type="item_recovered",
                title="Item Successfully Recovered",
                message="Both parties confirmed handover. This Lost & Found case is now closed as Successfully Recovered.",
                dedup_key=f"recovered-{updated['id']}-{uid}",
            )
    elif updated and updated["status"] == "Handover Scheduled":
        notifier = NotificationAgent()
        for uid in {updated["lost_owner_id"], updated["finder_id"]}:
            notifier.notify_event(
                repo,
                user_id=uid,
                match_id=updated["match_id"],
                event_type="handover_scheduled",
                title="Recovery Handover Scheduled",
                message="A safe campus desk handover has been scheduled. Open Recovery Tracking to view details and confirm.",
                dedup_key=f"handover-{updated['id']}-{uid}-{updated.get('handover_scheduled_at', '')}",
            )

    repo.log_audit(auth["sub"], "recovery_updated", "recovery_requests", recovery_id, updates)
    return {"recovery": _enrich_recovery(repo, updated)}  # type: ignore[arg-type]
