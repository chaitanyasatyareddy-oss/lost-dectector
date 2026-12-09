"""Agent 4: Notification Agent - Communication Specialist."""

from __future__ import annotations

from typing import Any

from app.config import get_settings
from app.database.repository import DatabaseRepository

SYSTEM_INSTRUCTION = (
    "You are the Notification Agent (Communication Specialist). "
    "Generate concise, privacy-preserving notifications for lost-item owners and found-item reporters. "
    "Never reveal private verification details, contact numbers, emails, or student IDs in notifications. "
    "Prevent duplicate notifications for the same match event using deterministic dedup keys."
)


class NotificationAgent:
    """Agent 4: Communication Specialist."""

    name = "Notification Agent"
    role = "Communication Specialist"

    def dispatch_match_notifications(
        self,
        repo: DatabaseRepository,
        match: dict[str, Any],
        lost_item: dict[str, Any],
        found_item: dict[str, Any],
    ) -> dict[str, Any]:
        settings = get_settings()
        sent: list[dict[str, Any]] = []
        deduplicated = 0

        owner_notif = repo.create_notification(
            {
                "user_id": lost_item["user_id"],
                "match_id": match["id"],
                "event_type": "potential_match_found",
                "title": f"Potential Match Found: {lost_item['title']}",
                "message": (
                    f"AI Detective found a {match['confidence_level']}-confidence candidate match "
                    f"({match['overall_score']}/100) for your lost {lost_item['category']}. "
                    "Start ownership verification to confirm."
                ),
                "channel": "in_app",
                "dedup_key": f"match-owner-{match['id']}-{lost_item['user_id']}",
                "metadata": {"overall_score": match["overall_score"], "confidence_level": match["confidence_level"]},
            }
        )
        if owner_notif:
            sent.append({"recipient_role": "lost_owner", "notification_id": owner_notif["id"], "channel": "in_app"})
        else:
            deduplicated += 1

        if found_item["user_id"] != lost_item["user_id"]:
            finder_notif = repo.create_notification(
                {
                    "user_id": found_item["user_id"],
                    "match_id": match["id"],
                    "event_type": "finder_match_alert",
                    "title": f"Possible Owner Located: {found_item['title']}",
                    "message": (
                        f"A matching lost report ({match['confidence_level']} confidence, {match['overall_score']}/100) "
                        "was identified. Private contact details remain hidden until verification is approved."
                    ),
                    "channel": "in_app",
                    "dedup_key": f"match-finder-{match['id']}-{found_item['user_id']}",
                    "metadata": {"overall_score": match["overall_score"]},
                }
            )
            if finder_notif:
                sent.append({"recipient_role": "finder", "notification_id": finder_notif["id"], "channel": "in_app"})
            else:
                deduplicated += 1

        return {
            "notifications_dispatched": len(sent),
            "deduplicated_skipped": deduplicated,
            "channels_configured": {
                "in_app": True,
                "email_smtp": bool(settings.smtp_host),
                "sms_webhook": bool(settings.sms_webhook_url),
            },
            "details": sent,
        }

    def notify_event(
        self,
        repo: DatabaseRepository,
        *,
        user_id: str,
        match_id: str | None,
        event_type: str,
        title: str,
        message: str,
        dedup_key: str | None = None,
    ) -> dict[str, Any] | None:
        return repo.create_notification(
            {
                "user_id": user_id,
                "match_id": match_id,
                "event_type": event_type,
                "title": title,
                "message": message,
                "channel": "in_app",
                "dedup_key": dedup_key,
            }
        )
