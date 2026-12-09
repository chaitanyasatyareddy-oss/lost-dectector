"""Admin Dashboard, Verification Approval, Moderation, and Audit Log endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from app.agents.notification_agent import NotificationAgent
from app.database.repository import DatabaseRepository, get_repository
from app.schemas.models import (
    AdminCategoryCreateRequest,
    AdminCategoryToggleRequest,
    AdminItemActionRequest,
    AdminMatchDecisionRequest,
    AdminRoleUpdateRequest,
    AdminVerificationDecisionRequest,
)
from app.utils.security import require_auth_payload

router = APIRouter(prefix="/api/admin", tags=["Admin"])


def require_admin(
    auth: dict[str, Any] = Depends(require_auth_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    if auth.get("role") != "admin" and not repo.is_admin(auth["sub"]):
        raise HTTPException(status_code=403, detail="Administrator privileges required.")
    return auth


@router.get("/dashboard")
def get_admin_dashboard(
    _admin: dict[str, Any] = Depends(require_admin),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    stats = repo.get_dashboard_stats()
    users = [
        {
            "id": u["id"],
            "full_name": u["full_name"],
            "email": u["email"],
            "organization": u.get("organization"),
            "role": u.get("role", "user"),
            "created_at": u.get("created_at"),
        }
        for u in repo.list_profiles()
    ]
    lost = repo.list_items("lost", include_removed=True, page=1, limit=50)["items"]
    found = repo.list_items("found", include_removed=True, page=1, limit=50)["items"]
    matches = repo.list_matches(is_admin=True)
    verifications = repo.list_verification_responses()
    recoveries = repo.list_recoveries(is_admin=True)
    audit_logs = repo.list_audit_logs(limit=60)
    categories = repo.list_categories()
    agent_activity = repo.list_agent_activity(limit=30)

    enriched_matches = []
    for m in matches:
        li = repo.get_lost_item(m["lost_item_id"])
        fi = repo.get_found_item(m["found_item_id"])
        enriched_matches.append(
            {
                **m,
                "lost_title": li["title"] if li else "Lost Item",
                "found_title": fi["title"] if fi else "Found Item",
            }
        )

    enriched_verifications = []
    for vr in verifications:
        match = repo.get_match(vr["match_id"])
        lost_item = repo.get_lost_item(match["lost_item_id"]) if match else None
        found_item = repo.get_found_item(match["found_item_id"]) if match else None
        claimant = repo.get_profile_by_id(vr["claimant_id"])
        enriched_verifications.append(
            {
                **vr,
                "item_title": lost_item["title"] if lost_item else "Unknown Item",
                "claimant_name": claimant["full_name"] if claimant else "Claimant",
                "protected_reference_summary": found_item.get("private_verification_details") if found_item else None,
            }
        )

    return {
        "stats": stats,
        "users": users,
        "lost_items": lost,
        "found_items": found,
        "matches": enriched_matches,
        "verifications": enriched_verifications,
        "recoveries": recoveries,
        "categories": categories,
        "agent_activity": agent_activity,
        "audit_logs": audit_logs,
    }


@router.post("/verifications/{response_id}/decision")
def review_verification(
    response_id: str,
    payload: AdminVerificationDecisionRequest,
    admin: dict[str, Any] = Depends(require_admin),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    vr = repo.get_verification_response(response_id)
    if not vr:
        raise HTTPException(status_code=404, detail="Verification response not found.")

    updated = repo.update_verification_decision(response_id, payload.decision, admin["sub"])
    q_status = "approved" if payload.decision == "approved" else "rejected"
    repo.update_verification_questions_status(vr["question_id"], q_status)

    match = repo.get_match(vr["match_id"])
    recovery = repo.get_recovery_by_match(vr["match_id"])
    if payload.decision == "approved":
        if match:
            repo.update_match_status(match["id"], "verified")
        if recovery:
            repo.update_recovery(recovery["id"], {"status": "Verification Approved"})
        NotificationAgent().notify_event(
            repo,
            user_id=vr["claimant_id"],
            match_id=vr["match_id"],
            event_type="verification_approved",
            title="Ownership Verification Approved",
            message="An administrator approved your ownership verification. You may now schedule a safe campus handover.",
            dedup_key=f"verif-approved-{response_id}",
        )
    elif payload.decision in ("rejected", "disputed"):
        new_rec_status = "Disputed" if payload.decision == "disputed" else "Rejected"
        if recovery:
            repo.update_recovery(
                recovery["id"],
                {"status": new_rec_status, "admin_resolution_notes": payload.notes},
            )
        if match and payload.decision == "rejected":
            repo.update_match_status(match["id"], "rejected")
        NotificationAgent().notify_event(
            repo,
            user_id=vr["claimant_id"],
            match_id=vr["match_id"],
            event_type="verification_rejected",
            title=f"Verification {payload.decision.title()}",
            message=payload.notes or "An administrator reviewed your claim and did not approve ownership.",
            dedup_key=f"verif-{payload.decision}-{response_id}",
        )

    repo.log_audit(
        admin["sub"],
        f"admin_verification_{payload.decision}",
        "verification_responses",
        response_id,
        {"notes": payload.notes, "match_id": vr["match_id"]},
    )
    return {"verification_response": updated}


@router.patch("/items/{item_id}")
def moderate_item(
    item_id: str,
    payload: AdminItemActionRequest,
    admin: dict[str, Any] = Depends(require_admin),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    item = repo.get_lost_item(item_id) if payload.item_type == "lost" else repo.get_found_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item report not found.")
    repo.update_item_status(payload.item_type, item_id, payload.status)
    repo.log_audit(
        admin["sub"],
        f"admin_item_{payload.status}",
        f"{payload.item_type}_items",
        item_id,
        {"reason": payload.reason},
    )
    return {"updated": True, "item_id": item_id, "status": payload.status}


@router.patch("/users/{user_id}/role")
def update_user_role(
    user_id: str,
    payload: AdminRoleUpdateRequest,
    admin: dict[str, Any] = Depends(require_admin),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    updated = repo.update_profile(user_id, {"role": payload.role})
    if not updated:
        raise HTTPException(status_code=404, detail="User not found.")
    repo.log_audit(admin["sub"], "admin_role_updated", "profiles", user_id, {"role": payload.role})
    return {"user": {"id": updated["id"], "role": updated["role"]}}


@router.get("/audit-logs")
def get_audit_logs(
    _admin: dict[str, Any] = Depends(require_admin),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    return {"audit_logs": repo.list_audit_logs(limit=100)}


@router.post("/matches/{match_id}/decision")
def admin_review_match(
    match_id: str,
    payload: AdminMatchDecisionRequest,
    admin: dict[str, Any] = Depends(require_admin),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    match = repo.get_match(match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found.")
    updated = repo.update_match_status(match_id, payload.status)
    repo.log_audit(
        admin["sub"],
        f"admin_match_{payload.status}",
        "item_matches",
        match_id,
        {"notes": payload.notes},
    )
    return {"match": updated}


@router.get("/categories")
def admin_list_categories(
    _admin: dict[str, Any] = Depends(require_admin),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    return {"categories": repo.list_categories()}


@router.post("/categories")
def admin_create_category(
    payload: AdminCategoryCreateRequest,
    admin: dict[str, Any] = Depends(require_admin),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    existing = [c["name"].lower() for c in repo.list_categories()]
    if payload.name.strip().lower() in existing:
        raise HTTPException(status_code=409, detail="Category already exists.")
    created = repo.create_category(payload.name)
    repo.log_audit(admin["sub"], "admin_category_created", "categories", created["id"], {"name": created["name"]})
    return {"category": created}


@router.patch("/categories/{cat_id}")
def admin_toggle_category(
    cat_id: str,
    payload: AdminCategoryToggleRequest,
    admin: dict[str, Any] = Depends(require_admin),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    updated = repo.update_category(cat_id, payload.is_active)
    if not updated:
        raise HTTPException(status_code=404, detail="Category not found.")
    repo.log_audit(
        admin["sub"],
        "admin_category_toggled",
        "categories",
        cat_id,
        {"is_active": payload.is_active},
    )
    return {"category": updated}
