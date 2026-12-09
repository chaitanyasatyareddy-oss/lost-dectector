"""Agent 5: Recovery Coordinator Agent - Item Recovery Specialist."""

from __future__ import annotations

from typing import Any

from app.database.repository import DatabaseRepository

SYSTEM_INSTRUCTION = (
    "You are the Recovery Coordinator Agent (Item Recovery Specialist). "
    "Coordinate safe campus handovers once matches are verified, track recovery lifecycle statuses, "
    "and require dual-party confirmation before marking an item Successfully Recovered."
)

VALID_RECOVERY_STATUSES = [
    "Match Found",
    "Awaiting Verification",
    "Verification In Progress",
    "Verification Approved",
    "Handover Scheduled",
    "Successfully Recovered",
    "Rejected",
    "Disputed",
]

SAFE_HANDOVER_POINTS = {
    "Central Library": "Central Library Security & Help Desk (Ground Floor)",
    "Student Union": "Student Union Lost & Found Desk (Room 104)",
    "Science Building": "Science Building Security Kiosk (Main Lobby)",
    "Engineering Hall": "Engineering Hall Dean's Reception Desk",
    "Dining Commons": "Dining Commons Info Counter",
    "Athletic Complex": "Athletic Complex Front Desk",
    "North Dorms": "North Dorms Residential Security Desk",
    "Lecture Hall B": "Campus Safety Main Office (Quad West)",
}


class RecoveryCoordinatorAgent:
    """Agent 5: Item Recovery Specialist."""

    name = "Recovery Coordinator Agent"
    role = "Item Recovery Specialist"

    def initialize_recovery(
        self,
        repo: DatabaseRepository,
        match: dict[str, Any],
        lost_item: dict[str, Any],
        found_item: dict[str, Any],
        initial_status: str = "Match Found",
    ) -> dict[str, Any]:
        zone = found_item.get("campus_zone") or lost_item.get("campus_zone") or "Student Union"
        safe_spot = SAFE_HANDOVER_POINTS.get(zone, "Main Campus Security Desk (Student Union Room 104)")

        recovery = repo.upsert_recovery_request(
            {
                "match_id": match["id"],
                "lost_owner_id": lost_item["user_id"],
                "finder_id": found_item["user_id"],
                "status": initial_status,
                "handover_location_private": safe_spot,
            }
        )
        return {
            "recovery_id": recovery["id"],
            "recovery_status": recovery["status"],
            "recommended_safe_handover_point": safe_spot,
            "dual_confirmation_required": True,
        }
