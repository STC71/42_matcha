"""Persistence for user blocks and profile reports."""
from app.utils.db import execute, get_db


def block_user(blocker_id: int, blocked_id: int) -> bool:
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id FROM users
                WHERE id IN (%s, %s)
                ORDER BY id
                FOR UPDATE
                """,
                (blocker_id, blocked_id),
            )
            if len(cur.fetchall()) != 2:
                return False
            cur.execute(
                """
                INSERT INTO blocks (blocker_id, blocked_id)
                VALUES (%s, %s)
                ON CONFLICT (blocker_id, blocked_id) DO NOTHING
                RETURNING id
                """,
                (blocker_id, blocked_id),
            )
            return bool(cur.fetchone())


def unblock_user(blocker_id: int, blocked_id: int) -> bool:
    return bool(execute(
        """
        DELETE FROM blocks
        WHERE blocker_id = %s AND blocked_id = %s
        """,
        (blocker_id, blocked_id),
    ))


def get_blocked_users(blocker_id: int):
    return execute(
        """
        SELECT u.id AS user_id, u.username, u.first_name
        FROM blocks b
        JOIN users u ON u.id = b.blocked_id
        WHERE b.blocker_id = %s
        ORDER BY u.username
        """,
        (blocker_id,),
        fetchall=True,
    )


def report_user(reporter_id: int, reported_id: int, reason: str) -> bool:
    row = execute(
        """
        INSERT INTO reports (reporter_id, reported_id, reason)
        SELECT %s, %s, %s
        WHERE EXISTS (SELECT 1 FROM users WHERE id = %s)
        ON CONFLICT (reporter_id, reported_id) DO NOTHING
        RETURNING id
        """,
        (reporter_id, reported_id, reason, reported_id),
        fetchone=True,
    )
    return bool(row)
