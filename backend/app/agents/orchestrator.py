"""Central AI Orchestrator coordinating all 5 specialized agents with structured handoffs & safety limits."""

from __future__ import annotations

import asyncio
import time
import uuid
from typing import Any

from app.agents.image_detective import ImageDetectiveAgent
from app.agents.matching_agent import SmartMatchingAgent
from app.agents.notification_agent import NotificationAgent
from app.agents.recovery_agent import RecoveryCoordinatorAgent
from app.agents.verification_agent import OwnershipVerificationAgent
from app.config import get_settings
from app.database.repository import DatabaseRepository


class AIOrchestrator:
    """Coordinates structured agent-to-agent handoffs with max-turn and timeout safeguards."""

    def __init__(self) -> None:
        self.image_detective = ImageDetectiveAgent()
        self.smart_matcher = SmartMatchingAgent()
        self.verification_agent = OwnershipVerificationAgent()
        self.notification_agent = NotificationAgent()
        self.recovery_agent = RecoveryCoordinatorAgent()

    async def _run_step(
        self,
        repo: DatabaseRepository,
        *,
        run_id: str,
        trigger_item_type: str,
        trigger_item_id: str,
        agent_name: str,
        agent_role: str,
        step_order: int,
        input_payload: dict[str, Any],
        fn: Any,
        is_demo: bool = False,
        needs_human_approval: bool = False,
        timeout_seconds: float = 25.0,
    ) -> dict[str, Any]:
        start = time.perf_counter()
        try:
            output = await asyncio.wait_for(asyncio.to_thread(fn), timeout=timeout_seconds)
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            status = "Needs Review" if needs_human_approval else "Completed"
            repo.log_agent_activity(
                {
                    "run_id": run_id,
                    "trigger_item_type": trigger_item_type,
                    "trigger_item_id": trigger_item_id,
                    "agent_name": agent_name,
                    "agent_role": agent_role,
                    "step_order": step_order,
                    "status": status,
                    "input_payload": input_payload,
                    "output_payload": output,
                    "duration_ms": elapsed_ms,
                    "needs_human_approval": needs_human_approval,
                    "is_demo": is_demo,
                }
            )
            return output
        except Exception as exc:
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            repo.log_agent_activity(
                {
                    "run_id": run_id,
                    "trigger_item_type": trigger_item_type,
                    "trigger_item_id": trigger_item_id,
                    "agent_name": agent_name,
                    "agent_role": agent_role,
                    "step_order": step_order,
                    "status": "Failed",
                    "input_payload": input_payload,
                    "output_payload": {"error": str(exc)},
                    "duration_ms": elapsed_ms,
                    "needs_human_approval": True,
                    "is_demo": is_demo,
                    "error_message": str(exc),
                }
            )
            raise

    async def run_report_pipeline(
        self,
        repo: DatabaseRepository,
        *,
        item_type: str,
        item_id: str,
        is_demo: bool = False,
    ) -> dict[str, Any]:
        """Execute the full 8-step multi-agent workflow when a lost or found item is submitted or analyzed."""
        settings = get_settings()
        run_id = str(uuid.uuid4())
        turn_count = 0
        max_turns = settings.orchestrator_max_turns

        item = repo.get_lost_item(item_id) if item_type == "lost" else repo.get_found_item(item_id)
        if not item:
            raise ValueError(f"{item_type} item {item_id} not found")

        image_paths = [img.get("storage_path", "") for img in item.get("images", [])]

        # STEP 1: Orchestrator intake
        turn_count += 1
        repo.log_agent_activity(
            {
                "run_id": run_id,
                "trigger_item_type": item_type,
                "trigger_item_id": item_id,
                "agent_name": "Orchestrator",
                "agent_role": "Central AI Coordinator",
                "step_order": turn_count,
                "status": "Completed",
                "input_payload": {"item_type": item_type, "item_id": item_id, "title": item["title"]},
                "output_payload": {"workflow": "intake_started", "max_turns": max_turns, "next_agent": "Image Detective Agent"},
                "duration_ms": 12,
                "is_demo": is_demo,
            }
        )

        # STEP 2: Agent 1 - Image Detective Agent
        if turn_count >= max_turns:
            return {"run_id": run_id, "halted": "max_turns_reached"}
        turn_count += 1
        vision_output = await self._run_step(
            repo,
            run_id=run_id,
            trigger_item_type=item_type,
            trigger_item_id=item_id,
            agent_name=self.image_detective.name,
            agent_role=self.image_detective.role,
            step_order=turn_count,
            input_payload={"title": item["title"], "category": item["category"], "image_count": len(image_paths)},
            fn=lambda: self.image_detective.analyze_item(item, image_paths),
            is_demo=is_demo,
            timeout_seconds=settings.agent_timeout_seconds,
        )
        repo.update_item_ai_features(item_type, item_id, vision_output)

        # STEP 3 & 4: Agent 2 - Smart Matching Agent against opposite-type items
        opposite_type = "found" if item_type == "lost" else "lost"
        candidates_resp = repo.list_items(opposite_type, page=1, limit=100)
        candidates = candidates_resp["items"]

        if turn_count >= max_turns:
            return {"run_id": run_id, "halted": "max_turns_reached"}
        turn_count += 1
        matched_candidates = await self._run_step(
            repo,
            run_id=run_id,
            trigger_item_type=item_type,
            trigger_item_id=item_id,
            agent_name=self.smart_matcher.name,
            agent_role=self.smart_matcher.role,
            step_order=turn_count,
            input_payload={"source_type": item_type, "opposite_candidates_count": len(candidates)},
            fn=lambda: {
                "matches": self.smart_matcher.evaluate_candidates(item_type, item, vision_output, candidates),
                "evaluated_count": len(candidates),
            },
            is_demo=is_demo,
            timeout_seconds=settings.agent_timeout_seconds,
        )

        saved_matches: list[dict[str, Any]] = []
        for cand_match in matched_candidates.get("matches", []):
            cand_match["is_demo"] = is_demo
            saved = repo.upsert_match(cand_match)
            saved_matches.append(saved)

        if not saved_matches:
            # Log completion with zero matches
            turn_count += 1
            repo.log_agent_activity(
                {
                    "run_id": run_id,
                    "trigger_item_type": item_type,
                    "trigger_item_id": item_id,
                    "agent_name": "Orchestrator",
                    "agent_role": "Central AI Coordinator",
                    "step_order": turn_count,
                    "status": "Completed",
                    "input_payload": {"matches_found": 0},
                    "output_payload": {"workflow_status": "monitoring_for_future_reports"},
                    "duration_ms": 8,
                    "is_demo": is_demo,
                }
            )
            return {"run_id": run_id, "vision": vision_output, "matches": [], "workflow_status": "no_matches_yet"}

        top_match = saved_matches[0]
        lost_obj = repo.get_lost_item(top_match["lost_item_id"])
        found_obj = repo.get_found_item(top_match["found_item_id"])
        if lost_obj and found_obj:
            if lost_obj["status"] == "open":
                repo.update_item_status("lost", lost_obj["id"], "match_found")
            if found_obj["status"] == "open":
                repo.update_item_status("found", found_obj["id"], "match_found")

            # STEP 5: Agent 3 - Ownership Verification Agent (prepare questions for top match)
            if turn_count < max_turns and not repo.get_verification_questions_for_match(top_match["id"]):
                turn_count += 1
                q_payload = await self._run_step(
                    repo,
                    run_id=run_id,
                    trigger_item_type=item_type,
                    trigger_item_id=item_id,
                    agent_name=self.verification_agent.name,
                    agent_role=self.verification_agent.role,
                    step_order=turn_count,
                    input_payload={"match_id": top_match["id"], "overall_score": top_match["overall_score"]},
                    fn=lambda: self.verification_agent.generate_questions(lost_obj, found_obj),
                    is_demo=is_demo,
                    needs_human_approval=True,
                    timeout_seconds=settings.agent_timeout_seconds,
                )
                repo.create_verification_questions(
                    {
                        "match_id": top_match["id"],
                        "claimant_id": lost_obj["user_id"],
                        "questions": q_payload["questions"],
                        "expected_answer_criteria": q_payload["expected_answer_criteria"],
                        "status": "awaiting_answers",
                    }
                )

            # STEP 6: Agent 4 - Notification Agent
            if turn_count < max_turns:
                turn_count += 1
                await self._run_step(
                    repo,
                    run_id=run_id,
                    trigger_item_type=item_type,
                    trigger_item_id=item_id,
                    agent_name=self.notification_agent.name,
                    agent_role=self.notification_agent.role,
                    step_order=turn_count,
                    input_payload={"match_id": top_match["id"]},
                    fn=lambda: self.notification_agent.dispatch_match_notifications(repo, top_match, lost_obj, found_obj),
                    is_demo=is_demo,
                    timeout_seconds=settings.agent_timeout_seconds,
                )

            # STEP 7: Agent 5 - Recovery Coordinator Agent
            if turn_count < max_turns:
                turn_count += 1
                await self._run_step(
                    repo,
                    run_id=run_id,
                    trigger_item_type=item_type,
                    trigger_item_id=item_id,
                    agent_name=self.recovery_agent.name,
                    agent_role=self.recovery_agent.role,
                    step_order=turn_count,
                    input_payload={"match_id": top_match["id"]},
                    fn=lambda: self.recovery_agent.initialize_recovery(repo, top_match, lost_obj, found_obj, "Awaiting Verification"),
                    is_demo=is_demo,
                    timeout_seconds=settings.agent_timeout_seconds,
                )

        return {
            "run_id": run_id,
            "vision": vision_output,
            "matches": saved_matches,
            "workflow_status": "awaiting_verification",
            "turns_executed": turn_count,
        }


_orchestrator = AIOrchestrator()


def get_orchestrator() -> AIOrchestrator:
    return _orchestrator
