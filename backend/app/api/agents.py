"""AI Agent Activity Monitor & Interactive Black Wallet Demo Scenario."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from app.agents.orchestrator import get_orchestrator
from app.database.repository import DatabaseRepository, get_repository
from app.database.seed_data import DEMO_WALLET_FOUND_ID

router = APIRouter(prefix="/api/agents", tags=["AI Agents"])

AGENT_CATALOG = [
    {
        "agent_name": "Orchestrator",
        "agent_role": "Central AI Coordinator",
        "description": "Manages structured JSON handoffs, enforces max-turn & timeout limits, and coordinates all 5 specialized agents.",
    },
    {
        "agent_name": "Image Detective Agent",
        "agent_role": "Visual Intelligence Specialist",
        "description": "Analyzes item photos with Gemini Vision / CV fingerprinting to extract category, colors, brand, and visual features.",
    },
    {
        "agent_name": "Smart Matching Agent",
        "agent_role": "Lost and Found Matching Specialist",
        "description": "Evaluates candidate matches using weighted signals: Visual (35%), Description (25%), Category/Color (15%), Location (15%), Time (10%).",
    },
    {
        "agent_name": "Ownership Verification Agent",
        "agent_role": "Security & Ownership Verification Specialist",
        "description": "Generates private verification questions from protected owner/finder details without leaking answers and flags suspicious claims.",
    },
    {
        "agent_name": "Notification Agent",
        "agent_role": "Communication Specialist",
        "description": "Sends deduplicated, privacy-safe notifications across in-app and configured external channels.",
    },
    {
        "agent_name": "Recovery Coordinator Agent",
        "agent_role": "Item Recovery Specialist",
        "description": "Coordinates safe campus desk handovers, dual-party confirmation, and dispute resolution workflows.",
    },
]


@router.get("/activity")
def get_agent_activity(
    run_id: str | None = None,
    limit: int = 60,
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    logs = repo.list_agent_activity(run_id=run_id, limit=limit)
    latest_by_agent: dict[str, dict[str, Any]] = {}
    for entry in reversed(logs) if not run_id else logs:
        latest_by_agent[entry["agent_name"]] = entry

    agents = []
    for meta in AGENT_CATALOG:
        latest = latest_by_agent.get(meta["agent_name"])
        agents.append(
            {
                **meta,
                "status": latest["status"] if latest else "Waiting",
                "input_payload": latest["input_payload"] if latest else {},
                "output_payload": latest["output_payload"] if latest else {},
                "duration_ms": latest["duration_ms"] if latest else 0,
                "needs_human_approval": latest["needs_human_approval"] if latest else False,
                "is_demo": latest["is_demo"] if latest else True,
                "last_run_at": latest["created_at"] if latest else None,
            }
        )

    return {"agents": agents, "timeline": logs}


@router.post("/demo-scenario")
async def run_black_wallet_demo_scenario(
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    """Execute the interactive Black Wallet near Central Library multi-agent pipeline live."""
    result = await get_orchestrator().run_report_pipeline(
        repo,
        item_type="found",
        item_id=DEMO_WALLET_FOUND_ID,
        is_demo=True,
    )
    timeline = repo.list_agent_activity(run_id=result["run_id"])
    return {
        "scenario": "Black Leather Wallet Found Near Central Library",
        "is_demo": True,
        **result,
        "timeline": timeline,
    }
