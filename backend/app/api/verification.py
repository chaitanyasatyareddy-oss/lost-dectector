"""Ownership Verification workflow endpoints (protected private answers)."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from app.agents.notification_agent import NotificationAgent
from app.agents.recovery_agent import RecoveryCoordinatorAgent
from app.agents.verification_agent import OwnershipVerificationAgent
from app.database.repository import DatabaseRepository, get_repository
from app.schemas.models import VerificationStartRequest, VerificationSubmitRequest
from app.utils.security import require_auth_payload

router = APIRouter(prefix="/api/verification", tags=["Verification"])


def _safe_question_record(record: dict[str, Any]) -> dict[str, Any]:
    """Strip expected_answer_criteria so private answers are never leaked to claimants."""
    return {
        "id": record["id"],
        "match_id": record["match_id"],
        "claimant_id": record["claimant_id"],
        "questions": record["questions"],
        "generated_by_agent": record["generated_by_agent"],
        "status": record["status"],
        "created_at": record["created_at"],
    }


@router.post("/start")
def start_verification(
    payload: VerificationStartRequest,
    auth: dict[str, Any] = Depends(require_auth_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    match = repo.get_match(payload.match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found.")

    lost_item = repo.get_lost_item(match["lost_item_id"])
    found_item = repo.get_found_item(match["found_item_id"])
    if not lost_item or not found_item:
        raise HTTPException(status_code=404, detail="Associated items not found.")

    if auth["sub"] not in (lost_item["user_id"], found_item["user_id"]) and auth.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Only involved parties or admins may initiate verification.")

    existing = repo.get_verification_questions_for_match(match["id"])
    if existing:
        return {"verification": _safe_question_record(existing)}

    agent = OwnershipVerificationAgent()
    generated = agent.generate_questions(lost_item, found_item)
    record = repo.create_verification_questions(
        {
            "match_id": match["id"],
            "claimant_id": lost_item["user_id"],
            "questions": generated["questions"],
            "expected_answer_criteria": generated["expected_answer_criteria"],
            "status": "awaiting_answers",
        }
    )
    repo.update_match_status(match["id"], "verification_started")
    RecoveryCoordinatorAgent().initialize_recovery(repo, match, lost_item, found_item, "Awaiting Verification")
    repo.log_agent_activity(
        {
            "run_id": str(uuid.uuid4()),
            "trigger_item_type": "verification",
            "trigger_item_id": match["id"],
            "agent_name": agent.name,
            "agent_role": agent.role,
            "step_order": 1,
            "status": "Needs Review",
            "input_payload": {"match_id": match["id"]},
            "output_payload": {"questions_count": len(generated["questions"]), "mode": generated["mode"]},
            "duration_ms": 140,
            "needs_human_approval": True,
            "is_demo": bool(match.get("is_demo")),
        }
    )
    return {"verification": _safe_question_record(record)}


@router.get("/{match_id}")
def get_verification_state(
    match_id: str,
    auth: dict[str, Any] = Depends(require_auth_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    match = repo.get_match(match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found.")
    lost_item = repo.get_lost_item(match["lost_item_id"])
    found_item = repo.get_found_item(match["found_item_id"])
    is_admin = auth.get("role") == "admin" or repo.is_admin(auth["sub"])
    involved = {
        lost_item["user_id"] if lost_item else None,
        found_item["user_id"] if found_item else None,
    }
    if not is_admin and auth["sub"] not in involved and not match.get("is_demo"):
        raise HTTPException(status_code=403, detail="Not authorized to view verification state for this match.")

    q_rec = repo.get_verification_questions_for_match(match_id)
    r_rec = repo.get_verification_response_for_match(match_id)
    # Never expose private claimant answers to non-claimants (except admins)
    safe_response = None
    if r_rec:
        if is_admin or auth["sub"] == r_rec["claimant_id"]:
            safe_response = r_rec
        else:
            safe_response = {
                "id": r_rec["id"],
                "question_id": r_rec["question_id"],
                "match_id": r_rec["match_id"],
                "claimant_id": r_rec["claimant_id"],
                "answers": [],
                "ai_evaluation_score": r_rec["ai_evaluation_score"],
                "ai_evaluation_notes": "Claimant answers submitted and under security administrator review.",
                "suspicious_flags": r_rec.get("suspicious_flags", []),
                "reviewer_decision": r_rec["reviewer_decision"],
                "created_at": r_rec["created_at"],
            }

    return {
        "verification": _safe_question_record(q_rec) if q_rec else None,
        "response": safe_response,
    }


@router.post("/answer")
def submit_verification_answers(
    payload: VerificationSubmitRequest,
    auth: dict[str, Any] = Depends(require_auth_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    match = repo.get_match(payload.match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found.")

    q_rec = repo.get_verification_questions_for_match(payload.match_id)
    if not q_rec or q_rec["id"] != payload.question_record_id:
        raise HTTPException(status_code=404, detail="Verification questionnaire not found.")

    if auth["sub"] != q_rec["claimant_id"] and auth.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Only the claimant may submit answers.")

    lost_item = repo.get_lost_item(match["lost_item_id"])
    found_item = repo.get_found_item(match["found_item_id"])
    if not lost_item or not found_item:
        raise HTTPException(status_code=404, detail="Match items missing.")

    agent = OwnershipVerificationAgent()
    evaluation = agent.evaluate_answers(
        [a.model_dump() for a in payload.answers],
        q_rec.get("expected_answer_criteria", []),
        found_item.get("private_verification_details"),
        lost_item.get("private_verification_details"),
    )

    response_rec = repo.create_verification_response(
        {
            "question_id": q_rec["id"],
            "match_id": match["id"],
            "claimant_id": auth["sub"],
            "answers": [a.model_dump() for a in payload.answers],
            "ai_evaluation_score": evaluation["ai_evaluation_score"],
            "ai_evaluation_notes": evaluation["ai_evaluation_notes"],
            "suspicious_flags": evaluation["suspicious_flags"],
            "reviewer_decision": "pending",
        }
    )

    repo.update_verification_questions_status(q_rec["id"], "needs_admin_review")

    recovery = repo.get_recovery_by_match(match["id"])
    if recovery:
        repo.update_recovery(recovery["id"], {"status": "Verification In Progress"})
    else:
        RecoveryCoordinatorAgent().initialize_recovery(repo, match, lost_item, found_item, "Verification In Progress")

    # Notify claimant that answers were received and queued for security officer/admin confirmation
    NotificationAgent().notify_event(
        repo,
        user_id=auth["sub"],
        match_id=match["id"],
        event_type="verification_submitted",
        title=f"Verification Submitted: {lost_item['title']}",
        message=(
            f"Your verification answers were evaluated ({evaluation['ai_evaluation_score']}/100) "
            "and queued for explicit administrator approval."
        ),
        dedup_key=f"verif-submit-{response_rec['id']}",
    )

    repo.log_agent_activity(
        {
            "run_id": str(uuid.uuid4()),
            "trigger_item_type": "verification",
            "trigger_item_id": match["id"],
            "agent_name": agent.name,
            "agent_role": agent.role,
            "step_order": 2,
            "status": "Needs Review",
            "input_payload": {"match_id": match["id"], "answers_count": len(payload.answers)},
            "output_payload": {
                "ai_evaluation_score": evaluation["ai_evaluation_score"],
                "suspicious_flags": evaluation["suspicious_flags"],
                "requires_admin_approval": True,
            },
            "duration_ms": 185,
            "needs_human_approval": True,
            "is_demo": bool(match.get("is_demo")),
        }
    )

    return {"response": response_rec, "evaluation": evaluation}
