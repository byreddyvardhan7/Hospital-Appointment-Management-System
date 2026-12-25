"""In-app notification center routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import Config
from app.core.models import User
from app.schemas import serialize_notification
from app.security import get_current_user, get_db
from app.services.notification_service import (
    get_user_notifications,
    mark_notifications_read,
)

router = APIRouter(prefix="/api/notifications", tags=["Notifications"])


@router.get("")
def list_notifications(
    limit: int = 40,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items = get_user_notifications(db, current_user.user_id, limit=limit)
    unread = sum(1 for n in items if not n.is_read)
    return {
        "delivery_mode": "SMTP" if Config.smtp_is_configured() else "Demo In-App Mode",
        "unread_count": unread,
        "notifications": [serialize_notification(n) for n in items],
    }


@router.post("/read-all")
def read_all(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    updated = mark_notifications_read(db, current_user.user_id)
    return {"marked_read": updated}
