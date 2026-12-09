"""Notification center endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from app.database.repository import DatabaseRepository, get_repository
from app.utils.security import require_auth_payload

router = APIRouter(prefix="/api/notifications", tags=["Notifications"])


@router.get("")
def list_notifications(
    unread_only: bool = False,
    auth: dict[str, Any] = Depends(require_auth_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    items = repo.list_notifications(auth["sub"], unread_only=unread_only)
    unread_count = len([n for n in repo.list_notifications(auth["sub"]) if not n["is_read"]])
    return {"notifications": items, "unread_count": unread_count}


@router.patch("/read-all")
def mark_all_read(
    auth: dict[str, Any] = Depends(require_auth_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    updated = repo.mark_all_notifications_read(auth["sub"])
    return {"updated_count": updated}


@router.patch("/{notif_id}/read")
def mark_read(
    notif_id: str,
    auth: dict[str, Any] = Depends(require_auth_payload),
    repo: DatabaseRepository = Depends(get_repository),
) -> dict[str, Any]:
    updated = repo.mark_notification_read(notif_id, auth["sub"])
    if not updated:
        raise HTTPException(status_code=404, detail="Notification not found.")
    return {"notification": updated}
