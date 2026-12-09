"""Agent 4: Notification Agent - Communication Specialist."""

from __future__ import annotations

import smtplib
from email.message import EmailMessage
from typing import Any

import httpx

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

    def _dispatch_external(
        self,
        repo: DatabaseRepository,
        user_id: str,
        title: str,
        message: str,
    ) -> list[str]:
        settings = get_settings()
        channels_sent: list[str] = ["in_app"]
        profile = repo.get_profile_by_id(user_id)
        if not profile:
            return channels_sent

        if settings.smtp_host and profile.get("email"):
            try:
                msg = EmailMessage()
                msg["Subject"] = f"[Lost & Found Detective] {title}"
                msg["From"] = settings.smtp_from
                msg["To"] = profile["email"]
                msg.set_content(message)
                with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=5) as server:
                    server.starttls()
                    if settings.smtp_user and settings.smtp_password:
                        server.login(settings.smtp_user, settings.smtp_password)
                    server.send_message(msg)
                channels_sent.append("email")
            except Exception:
                pass

        if settings.sms_webhook_url and profile.get("phone"):
            try:
                httpx.post(
                    settings.sms_webhook_url,
                    json={"to": profile["phone"], "title": title, "message": message},
                    timeout=5.0,
                )
                channels_sent.append("sms")
            except Exception:
                pass

        return channels_sent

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

        owner_title = f"Potential Match Found: {lost_item['title']}"
        owner_msg = (
            f"AI Detective found a {match['confidence_level']}-confidence candidate match "
            f"({match['overall_score']}/100) for your lost {lost_item['category']}. "
            "Start ownership verification to confirm."
        )
        owner_notif = repo.create_notification(
            {
                "user_id": lost_item["user_id"],
                "match_id": match["id"],
                "event_type": "potential_match_found",
                "title": owner_title,
                "message": owner_msg,
                "channel": "in_app",
                "dedup_key": f"match-owner-{match['id']}-{lost_item['user_id']}",
                "metadata": {"overall_score": match["overall_score"], "confidence_level": match["confidence_level"]},
            }
        )
        if owner_notif:
            channels = self._dispatch_external(repo, lost_item["user_id"], owner_title, owner_msg)
            sent.append({"recipient_role": "lost_owner", "notification_id": owner_notif["id"], "channels": channels})
        else:
            deduplicated += 1

        if found_item["user_id"] != lost_item["user_id"]:
            finder_title = f"Possible Owner Located: {found_item['title']}"
            finder_msg = (
                f"A matching lost report ({match['confidence_level']} confidence, {match['overall_score']}/100) "
                "was identified. Private contact details remain hidden until verification is approved."
            )
            finder_notif = repo.create_notification(
                {
                    "user_id": found_item["user_id"],
                    "match_id": match["id"],
                    "event_type": "finder_match_alert",
                    "title": finder_title,
                    "message": finder_msg,
                    "channel": "in_app",
                    "dedup_key": f"match-finder-{match['id']}-{found_item['user_id']}",
                    "metadata": {"overall_score": match["overall_score"]},
                }
            )
            if finder_notif:
                channels = self._dispatch_external(repo, found_item["user_id"], finder_title, finder_msg)
                sent.append({"recipient_role": "finder", "notification_id": finder_notif["id"], "channels": channels})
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
        notif = repo.create_notification(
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
        if notif:
            self._dispatch_external(repo, user_id, title, message)
        return notif
