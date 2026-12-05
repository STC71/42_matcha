"""Persistence for external OAuth identities."""
from app.utils.db import execute, get_db


def find_user_by_identity(provider: str, provider_user_id: str):
    return execute(
        """
        SELECT u.id, u.email, u.username, u.first_name, u.last_name,
               u.is_active, u.is_verified
        FROM oauth_accounts oa
        JOIN users u ON u.id = oa.user_id
        WHERE oa.provider = %s AND oa.provider_user_id = %s
        """,
        (provider, provider_user_id),
        fetchone=True,
    )


def link_identity(user_id: int, provider: str, provider_user_id: str) -> bool:
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO oauth_accounts (user_id, provider, provider_user_id)
                VALUES (%s, %s, %s)
                ON CONFLICT DO NOTHING
                RETURNING user_id
                """,
                (user_id, provider, provider_user_id),
            )
            inserted = cur.fetchone()
            if inserted:
                return True

            cur.execute(
                """
                SELECT user_id
                FROM oauth_accounts
                WHERE provider = %s AND provider_user_id = %s
                """,
                (provider, provider_user_id),
            )
            existing = cur.fetchone()
            return bool(existing and existing["user_id"] == user_id)


def create_oauth_user(
    email: str,
    username: str,
    first_name: str,
    last_name: str,
    password_hash: str,
    provider: str,
    provider_user_id: str,
):
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO users (
                    email, username, first_name, last_name, password_hash,
                    is_verified, is_active
                )
                VALUES (%s, %s, %s, %s, %s, TRUE, TRUE)
                RETURNING id, email, username, first_name, last_name,
                          is_active, is_verified
                """,
                (email, username, first_name, last_name, password_hash),
            )
            user = dict(cur.fetchone())
            cur.execute(
                "INSERT INTO profiles (user_id) VALUES (%s)",
                (user["id"],),
            )
            cur.execute(
                """
                INSERT INTO oauth_accounts (user_id, provider, provider_user_id)
                VALUES (%s, %s, %s)
                """,
                (user["id"], provider, provider_user_id),
            )
            return user
