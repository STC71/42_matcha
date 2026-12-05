"""Persistence and authorization queries for match date proposals."""
from app.utils.db import execute, get_db


def get_match(user_id: int, match_id: int):
    return execute(
        """
        SELECT m.id AS match_id, other.id AS user_id,
               other.username, other.first_name
        FROM matches m
        JOIN users other
          ON other.id = CASE
                WHEN m.user1_id = %s THEN m.user2_id
                ELSE m.user1_id
             END
        WHERE m.id = %s
          AND (m.user1_id = %s OR m.user2_id = %s)
          AND other.is_active = TRUE
          AND other.is_verified = TRUE
          AND NOT EXISTS (
              SELECT 1 FROM blocks b
              WHERE (b.blocker_id = %s AND b.blocked_id = other.id)
                 OR (b.blocker_id = other.id AND b.blocked_id = %s)
          )
        """,
        (user_id, match_id, user_id, user_id, user_id, user_id),
        fetchone=True,
    )


def get_upcoming_dates(user_id: int):
    return execute(
        """
        SELECT d.id, d.match_id, d.proposed_by, d.title, d.description,
               d.location, d.scheduled_at, d.status, d.created_at,
               other.id AS other_user_id, other.username AS other_username,
               other.first_name AS other_first_name,
               c.id AS conversation_id
        FROM dates d
        JOIN matches m ON m.id = d.match_id
        LEFT JOIN conversations c ON c.match_id = m.id
        JOIN users other
          ON other.id = CASE
                WHEN m.user1_id = %s THEN m.user2_id
                ELSE m.user1_id
             END
        WHERE (m.user1_id = %s OR m.user2_id = %s)
          AND d.scheduled_at > NOW()
          AND d.status IN ('proposed', 'accepted')
          AND other.is_active = TRUE
          AND other.is_verified = TRUE
          AND NOT EXISTS (
              SELECT 1 FROM blocks b
              WHERE (b.blocker_id = %s AND b.blocked_id = other.id)
                 OR (b.blocker_id = other.id AND b.blocked_id = %s)
          )
        ORDER BY d.scheduled_at, d.id
        """,
        (user_id, user_id, user_id, user_id, user_id),
        fetchall=True,
    )


def create_proposal(
    user_id: int,
    match_id: int,
    title: str,
    description: str,
    location: str,
    scheduled_at,
):
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT user1_id, user2_id
                FROM matches
                WHERE id = %s AND %s IN (user1_id, user2_id)
                """,
                (match_id, user_id),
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
                INSERT INTO dates (
                    match_id, proposed_by, title, description, location, scheduled_at
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id, match_id, proposed_by, title, description,
                          location, scheduled_at, status
                """,
                (match_id, user_id, title, description, location, scheduled_at),
            )
            date = dict(cur.fetchone())
            date["recipient_id"] = user2_id if user_id == user1_id else user1_id
            return date


def transition_date(user_id: int, date_id: int, action: str):
    transitions = {
        "accept": "accepted",
        "decline": "declined",
        "cancel": "cancelled",
    }
    if action not in transitions:
        return {"status": "invalid_action"}

    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT d.match_id, d.proposed_by, d.title, d.status,
                       m.user1_id, m.user2_id
                FROM dates d
                JOIN matches m ON m.id = d.match_id
                WHERE d.id = %s
                  AND %s IN (m.user1_id, m.user2_id)
                FOR UPDATE OF d
                """,
                (date_id, user_id),
            )
            date = cur.fetchone()
            if not date:
                return {"status": "unavailable"}

            user1_id, user2_id = date["user1_id"], date["user2_id"]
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

            if action in ("accept", "decline"):
                allowed = date["status"] == "proposed" and date["proposed_by"] != user_id
            else:
                allowed = date["status"] in ("proposed", "accepted")
            if not allowed:
                return {"status": "invalid_transition"}

            new_status = transitions[action]
            cur.execute(
                """
                UPDATE dates
                SET status = %s, updated_at = NOW()
                WHERE id = %s
                RETURNING id, match_id, proposed_by, title, status, scheduled_at
                """,
                (new_status, date_id),
            )
            result = dict(cur.fetchone())
            result["recipient_id"] = user2_id if user_id == user1_id else user1_id
            return result
