"""Persistence and authorization queries for matched-user conversations."""
from app.utils.db import execute, get_db


def get_conversations(user_id: int):
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO conversations (match_id)
                SELECT m.id
                FROM matches m
                WHERE m.user1_id = %s OR m.user2_id = %s
                ON CONFLICT (match_id) DO NOTHING
                """,
                (user_id, user_id),
            )
            cur.execute(
                """
                SELECT c.id AS conversation_id,
                       m.id AS match_id,
                       other.id AS user_id,
                       other.username,
                       other.first_name,
                       other.is_online,
                       other.last_seen,
                       photo.filename AS profile_photo,
                       latest.content AS last_message,
                       latest.created_at AS last_message_at,
                       COALESCE(unread.count, 0)::INTEGER AS unread_count
                FROM conversations c
                JOIN matches m ON m.id = c.match_id
                JOIN users other
                  ON other.id = CASE
                        WHEN m.user1_id = %s THEN m.user2_id
                        ELSE m.user1_id
                     END
                LEFT JOIN photos photo
                  ON photo.user_id = other.id AND photo.is_profile = TRUE
                LEFT JOIN LATERAL (
                    SELECT content, created_at
                    FROM messages
                    WHERE conversation_id = c.id
                    ORDER BY created_at DESC, id DESC
                    LIMIT 1
                ) latest ON TRUE
                LEFT JOIN LATERAL (
                    SELECT COUNT(*) AS count
                    FROM messages
                    WHERE conversation_id = c.id
                      AND sender_id <> %s
                      AND is_read = FALSE
                ) unread ON TRUE
                WHERE (m.user1_id = %s OR m.user2_id = %s)
                  AND other.is_active = TRUE
                  AND other.is_verified = TRUE
                  AND NOT EXISTS (
                      SELECT 1 FROM blocks b
                      WHERE (b.blocker_id = %s AND b.blocked_id = other.id)
                         OR (b.blocker_id = other.id AND b.blocked_id = %s)
                  )
                ORDER BY latest.created_at DESC NULLS LAST, c.id DESC
                """,
                (user_id, user_id, user_id, user_id, user_id, user_id),
            )
            return cur.fetchall()


def get_conversation(user_id: int, conversation_id: int):
    return execute(
        """
        SELECT c.id AS conversation_id, m.id AS match_id, other.id AS user_id,
               other.username, other.first_name, other.is_online, other.last_seen,
               photo.filename AS profile_photo
        FROM conversations c
        JOIN matches m ON m.id = c.match_id
        JOIN users other
          ON other.id = CASE
                WHEN m.user1_id = %s THEN m.user2_id
                ELSE m.user1_id
             END
        LEFT JOIN photos photo
          ON photo.user_id = other.id AND photo.is_profile = TRUE
        WHERE c.id = %s
          AND (m.user1_id = %s OR m.user2_id = %s)
          AND other.is_active = TRUE
          AND other.is_verified = TRUE
          AND NOT EXISTS (
              SELECT 1 FROM blocks b
              WHERE (b.blocker_id = %s AND b.blocked_id = other.id)
                 OR (b.blocker_id = other.id AND b.blocked_id = %s)
          )
        """,
        (user_id, conversation_id, user_id, user_id, user_id, user_id),
        fetchone=True,
    )


def get_messages(conversation_id: int):
    return execute(
        """
        SELECT m.id, m.conversation_id, m.sender_id, m.content, m.created_at,
               u.username AS sender_username, u.first_name AS sender_first_name
        FROM messages m
        JOIN users u ON u.id = m.sender_id
        WHERE m.conversation_id = %s
        ORDER BY m.created_at, m.id
        """,
        (conversation_id,),
        fetchall=True,
    )


def mark_messages_read(user_id: int, conversation_id: int):
    return execute(
        """
        UPDATE messages
        SET is_read = TRUE
        WHERE conversation_id = %s
          AND sender_id <> %s
          AND is_read = FALSE
        """,
        (conversation_id, user_id),
    )


def get_unread_total(user_id: int) -> int:
    row = execute(
        """
        SELECT COUNT(*) AS count
        FROM messages msg
        JOIN conversations c ON c.id = msg.conversation_id
        JOIN matches m ON m.id = c.match_id
        WHERE (m.user1_id = %s OR m.user2_id = %s)
          AND msg.sender_id <> %s
          AND msg.is_read = FALSE
          AND NOT EXISTS (
              SELECT 1 FROM blocks b
              WHERE (b.blocker_id = %s AND b.blocked_id = CASE
                        WHEN m.user1_id = %s THEN m.user2_id ELSE m.user1_id END)
                 OR (b.blocker_id = CASE
                        WHEN m.user1_id = %s THEN m.user2_id ELSE m.user1_id END
                     AND b.blocked_id = %s)
          )
        """,
        (user_id, user_id, user_id, user_id, user_id, user_id, user_id),
        fetchone=True,
    )
    return row["count"] if row else 0


def send_message(user_id: int, conversation_id: int, content: str):
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT m.user1_id, m.user2_id
                FROM conversations c
                JOIN matches m ON m.id = c.match_id
                WHERE c.id = %s AND %s IN (m.user1_id, m.user2_id)
                """,
                (conversation_id, user_id),
            )
            match = cur.fetchone()
            if not match:
                return {"status": "unavailable"}

            user1_id, user2_id = match["user1_id"], match["user2_id"]
            cur.execute(
                """
                SELECT id, is_active, is_verified
                FROM users
                WHERE id IN (%s, %s)
                ORDER BY id
                FOR UPDATE
                """,
                (user1_id, user2_id),
            )
            participants = cur.fetchall()
            if (
                len(participants) != 2
                or not all(row["is_active"] and row["is_verified"] for row in participants)
            ):
                return {"status": "unavailable"}

            cur.execute(
                """
                SELECT EXISTS (
                    SELECT 1 FROM blocks
                    WHERE (blocker_id = %s AND blocked_id = %s)
                       OR (blocker_id = %s AND blocked_id = %s)
                ) AS blocked
                """,
                (user1_id, user2_id, user2_id, user1_id),
            )
            if cur.fetchone()["blocked"]:
                return {"status": "unavailable"}

            cur.execute(
                """
                INSERT INTO messages (conversation_id, sender_id, content)
                VALUES (%s, %s, %s)
                RETURNING id, conversation_id, sender_id, content, created_at
                """,
                (conversation_id, user_id, content),
            )
            message = dict(cur.fetchone())
            message["recipient_id"] = user2_id if user_id == user1_id else user1_id
            return message


def is_conversation_member(user_id: int, conversation_id: int) -> bool:
    return bool(get_conversation(user_id, conversation_id))
