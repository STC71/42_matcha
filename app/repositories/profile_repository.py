"""
Repositorio de perfiles y tags.
"""
from app.utils.db import execute, get_db


def get_profile(user_id: int):
    """Devuelve el perfil completo de un usuario."""
    return execute(
        """
        SELECT p.*, u.username, u.first_name, u.last_name,
               u.email, u.fame_rating, u.is_online, u.last_seen
        FROM profiles p
        JOIN users u ON u.id = p.user_id
        WHERE p.user_id = %s
        """,
        (user_id,),
        fetchone=True,
    )


def get_public_profile(viewer_id: int, user_id: int):
    """Fetch an eligible public profile and record the visit atomically."""
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT p.user_id, u.username, u.first_name, u.fame_rating,
                       u.is_online, u.last_seen, p.gender, p.sexual_orientation,
                       p.biography,
                       DATE_PART('year', AGE(CURRENT_DATE, p.birth_date))::INTEGER AS age,
                       p.city, p.neighborhood,
                       EXISTS (
                           SELECT 1 FROM likes l
                           WHERE l.from_user_id = %s AND l.to_user_id = p.user_id
                       ) AS viewer_liked,
                       EXISTS (
                           SELECT 1 FROM likes l
                           WHERE l.from_user_id = p.user_id AND l.to_user_id = %s
                       ) AS liked_viewer
                FROM profiles p
                JOIN users u ON u.id = p.user_id
                WHERE p.user_id = %s
                  AND p.user_id <> %s
                  AND p.is_complete = TRUE
                  AND u.is_active = TRUE
                  AND u.is_verified = TRUE
                  AND EXISTS (
                      SELECT 1 FROM photos photo
                      WHERE photo.user_id = p.user_id AND photo.is_profile = TRUE
                  )
                  AND NOT EXISTS (
                      SELECT 1 FROM blocks b
                      WHERE (b.blocker_id = %s AND b.blocked_id = p.user_id)
                         OR (b.blocker_id = p.user_id AND b.blocked_id = %s)
                  )
                """,
                (
                    viewer_id,
                    viewer_id,
                    user_id,
                    viewer_id,
                    viewer_id,
                    viewer_id,
                ),
            )
            profile = cur.fetchone()
            if profile:
                cur.execute(
                    """
                    INSERT INTO profile_views (viewer_id, viewed_id)
                    VALUES (%s, %s)
                    """,
                    (viewer_id, user_id),
                )
            return profile


def get_recent_visitors(user_id: int):
    return execute(
        """
        SELECT recent.user_id, recent.username, recent.first_name,
               recent.city, recent.age, recent.profile_photo, recent.viewed_at
        FROM (
            SELECT DISTINCT ON (pv.viewer_id)
                   u.id AS user_id, u.username, u.first_name, p.city,
                   DATE_PART('year', AGE(CURRENT_DATE, p.birth_date))::INTEGER AS age,
                   photo.filename AS profile_photo, pv.viewed_at
            FROM profile_views pv
            JOIN users u ON u.id = pv.viewer_id
            JOIN profiles p ON p.user_id = u.id
            JOIN photos photo
              ON photo.user_id = u.id AND photo.is_profile = TRUE
            WHERE pv.viewed_id = %s
              AND p.is_complete = TRUE
              AND u.is_active = TRUE
              AND u.is_verified = TRUE
              AND NOT EXISTS (
                  SELECT 1 FROM blocks b
                  WHERE (b.blocker_id = %s AND b.blocked_id = u.id)
                     OR (b.blocker_id = u.id AND b.blocked_id = %s)
              )
            ORDER BY pv.viewer_id, pv.viewed_at DESC, pv.id DESC
        ) recent
        ORDER BY recent.viewed_at DESC
        """,
        (user_id, user_id, user_id),
        fetchall=True,
    )


def update_profile(user_id: int, data: dict):
    """Actualiza los campos del perfil."""
    execute(
        """
        UPDATE profiles SET
            gender              = %s,
            sexual_orientation  = %s,
            biography           = %s,
            birth_date          = %s,
            city                = %s,
            neighborhood        = %s,
            latitude            = %s,
            longitude           = %s,
            location_source     = %s,
            show_on_map         = %s,
            location_updated_at = CASE
                WHEN %s = 'gps' OR %s IS NOT NULL OR %s IS NOT NULL THEN NOW()
                ELSE NULL
            END,
            is_complete         = %s,
            updated_at          = NOW()
        WHERE user_id = %s
        """,
        (
            data.get("gender"),
            data.get("sexual_orientation"),
            data.get("biography"),
            data.get("birth_date") or None,
            data.get("city"),
            data.get("neighborhood"),
            data.get("latitude"),
            data.get("longitude"),
            data.get("location_source", "manual"),
            data.get("show_on_map", False),
            data.get("location_source", "manual"),
            data.get("city"),
            data.get("neighborhood"),
            data.get("is_complete", False),
            user_id,
        ),
    )


def has_matching_location(user_id: int) -> bool:
    row = execute(
        """
        SELECT EXISTS (
            SELECT 1
            FROM profiles
            WHERE user_id = %s
              AND (
                    city IS NOT NULL
                    OR neighborhood IS NOT NULL
                    OR (
                        latitude BETWEEN -90 AND 90
                        AND longitude BETWEEN -180 AND 180
                    )
              )
        ) AS has_location
        """,
        (user_id,),
        fetchone=True,
    )
    return bool(row and row["has_location"])


def get_user_tags(user_id: int):
    """Lista de tags del usuario."""
    return execute(
        """
        SELECT t.id, t.name
        FROM tags t
        JOIN user_tags ut ON ut.tag_id = t.id
        WHERE ut.user_id = %s
        ORDER BY t.name
        """,
        (user_id,),
        fetchall=True,
    )


def get_popular_tags(limit: int = 12):
    """Return the most-used reusable tags for profile suggestions."""
    return execute(
        """
        SELECT name, usage_count
        FROM tags
        WHERE usage_count > 0
        ORDER BY usage_count DESC, name
        LIMIT %s
        """,
        (limit,),
        fetchall=True,
    )


def set_user_tags(user_id: int, tag_names: list[str]):
    """
    Sustituye todos los tags del usuario.
    Crea los tags que no existan.
    """
    with get_db() as conn:
        with conn.cursor() as cur:
            # Eliminamos los actuales
            cur.execute("DELETE FROM user_tags WHERE user_id = %s", (user_id,))

            for raw in tag_names:
                name = raw.strip().lower().lstrip("#")
                if not name or len(name) > 50:
                    continue

                # Insertamos el tag si no existe
                cur.execute(
                    """
                    INSERT INTO tags (name)
                    VALUES (%s)
                    ON CONFLICT (name) DO UPDATE SET name = EXCLUDED.name
                    RETURNING id
                    """,
                    (name,),
                )
                tag_id = cur.fetchone()["id"]

                # Asociamos al usuario
                cur.execute(
                    """
                    INSERT INTO user_tags (user_id, tag_id)
                    VALUES (%s, %s)
                    ON CONFLICT DO NOTHING
                    """,
                    (user_id, tag_id),
                )


def get_photos(user_id: int):
    """Fotos del usuario ordenadas."""
    return execute(
        """
        SELECT id, filename, is_profile, position, created_at
        FROM photos
        WHERE user_id = %s
        ORDER BY is_profile DESC, position, id
        """,
        (user_id,),
        fetchall=True,
    )


def count_photos(user_id: int) -> int:
    row = execute(
        "SELECT COUNT(*) AS c FROM photos WHERE user_id = %s",
        (user_id,),
        fetchone=True,
    )
    return row["c"] if row else 0


def add_photo(user_id: int, filename: str, original_name: str,
              is_profile: bool = False, position: int = 0):
    """Añade una foto. Si is_profile=True, desmarca las demás."""
    with get_db() as conn:
        with conn.cursor() as cur:
            if is_profile:
                cur.execute(
                    "UPDATE photos SET is_profile = FALSE WHERE user_id = %s",
                    (user_id,),
                )
            cur.execute(
                """
                INSERT INTO photos (user_id, filename, original_name, is_profile, position)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
                """,
                (user_id, filename, original_name, is_profile, position),
            )
            return cur.fetchone()["id"]


def delete_photo(photo_id: int, user_id: int):
    """Elimina una foto (solo si pertenece al usuario)."""
    execute(
        "DELETE FROM photos WHERE id = %s AND user_id = %s",
        (photo_id, user_id),
    )


def set_profile_photo(photo_id: int, user_id: int):
    """Marca una foto como foto de perfil."""
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE photos SET is_profile = FALSE WHERE user_id = %s",
                (user_id,),
            )
            cur.execute(
                "UPDATE photos SET is_profile = TRUE WHERE id = %s AND user_id = %s",
                (photo_id, user_id),
            )
