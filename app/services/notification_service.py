"""Create persisted notifications and publish them to the recipient's socket room."""
from app.extensions import socketio
from app.repositories import notification_repository as notification_repo


NOTIFICATION_CONTENT = {
    "like": "Someone liked your profile.",
    "unlike": "Someone removed their like.",
    "view": "Someone viewed your profile.",
    "message": "You have a new message.",
    "match": "You have a new match!",
    "system": "You have a new notification.",
}


def notify_user(
    user_id: int,
    notification_type: str,
    from_user_id: int | None = None,
    entity_id: int | None = None,
    content: str | None = None,
):
    if notification_type not in NOTIFICATION_CONTENT:
        raise ValueError("Unsupported notification type.")

    notification = notification_repo.create_notification(
        user_id,
        notification_type,
        from_user_id,
        entity_id,
        content or NOTIFICATION_CONTENT[notification_type],
    )
    if notification:
        payload = dict(notification)
        if payload.get("created_at") is not None:
            payload["created_at"] = payload["created_at"].isoformat()
        socketio.emit("notification", payload, to=f"user:{user_id}")
    return notification


def get_notifications(user_id: int):
    return notification_repo.get_notifications(user_id)


def get_notification(user_id: int, notification_id: int):
    return notification_repo.get_notification(user_id, notification_id)


def get_unread_count(user_id: int):
    return notification_repo.get_unread_count(user_id)


def mark_read(user_id: int, notification_id: int) -> bool:
    return notification_repo.mark_read(user_id, notification_id)


def mark_all_read(user_id: int):
    return notification_repo.mark_all_read(user_id)
