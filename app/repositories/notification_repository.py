"""Persistence for in-app notifications."""
from app.utils.db import execute


def create_notification(
    user_id: int,
    notification_type: str,
    from_user_id: int | None,
    entity_id: int | None,
    content: str,
):
    return execute(
        """
        INSERT INTO notifications (user_id, type, from_user_id, entity_id, content)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id, user_id, type, from_user_id, entity_id, content, is_read, created_at
        """,
        (user_id, notification_type, from_user_id, entity_id, content),
        fetchone=True,
    )


def get_notifications(user_id: int, limit: int = 50):
    return execute(
        """
        SELECT n.id, n.type, n.from_user_id, n.entity_id, n.content,
               n.is_read, n.created_at, u.username AS from_username,
               u.first_name AS from_first_name
        FROM notifications n
        LEFT JOIN users u ON u.id = n.from_user_id
        WHERE n.user_id = %s
        ORDER BY n.created_at DESC, n.id DESC
        LIMIT %s
        """,
        (user_id, limit),
        fetchall=True,
    )


def get_notification(user_id: int, notification_id: int):
    return execute(
        """
        SELECT id, type, entity_id
        FROM notifications
        WHERE user_id = %s AND id = %s
        """,
        (user_id, notification_id),
        fetchone=True,
    )


def get_unread_count(user_id: int) -> int:
    row = execute(
        "SELECT COUNT(*) AS count FROM notifications WHERE user_id = %s AND is_read = FALSE",
        (user_id,),
        fetchone=True,
    )
    return row["count"] if row else 0


def mark_read(user_id: int, notification_id: int) -> bool:
    row = execute(
        """
        UPDATE notifications
        SET is_read = TRUE
        WHERE user_id = %s AND id = %s AND is_read = FALSE
        RETURNING id
        """,
        (user_id, notification_id),
        fetchone=True,
    )
    return row is not None


def mark_all_read(user_id: int) -> int:
    return execute(
        """
        UPDATE notifications
        SET is_read = TRUE
        WHERE user_id = %s AND is_read = FALSE
        """,
        (user_id,),
    )
