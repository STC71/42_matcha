"""
Persistencia manual para sugerencias y likes.
"""
from app.utils.db import execute, get_db


SORT_ORDERS = {
    "relevance": (
        "area_match_rank DESC, distance_km ASC NULLS LAST, "
        "shared_tag_count DESC, fame_rating DESC, username"
    ),
    "location": (
        "area_match_rank DESC, distance_km ASC NULLS LAST, "
        "shared_tag_count DESC, fame_rating DESC, username"
    ),
    "age_asc": "age ASC NULLS LAST, area_match_rank DESC, distance_km ASC NULLS LAST",
    "age_desc": "age DESC NULLS LAST, area_match_rank DESC, distance_km ASC NULLS LAST",
    "fame_desc": "fame_rating DESC, area_match_rank DESC, distance_km ASC NULLS LAST",
    "fame_asc": "fame_rating ASC, area_match_rank DESC, distance_km ASC NULLS LAST",
    "tags_desc": "shared_tag_count DESC, area_match_rank DESC, distance_km ASC NULLS LAST",
}


def get_suggestions(
    user_id: int,
    filters: dict,
    limit: int,
    offset: int,
    include_map_points: bool = False,
):
    """Fetch compatible profiles using only validated filters and sort choices."""
    conditions = []
    params = [user_id]
    map_columns = ""
    map_condition = ""
    if include_map_points:
        map_columns = """
                ROUND(p.latitude::NUMERIC, 2)::DOUBLE PRECISION AS map_latitude,
                ROUND(p.longitude::NUMERIC, 2)::DOUBLE PRECISION AS map_longitude,
        """
        map_condition = """
              AND p.show_on_map = TRUE
              AND p.location_source = 'gps'
              AND p.latitude BETWEEN -90 AND 90
              AND p.longitude BETWEEN -180 AND 180
        """

    if filters["min_age"] is not None:
        conditions.append(
            "DATE_PART('year', AGE(CURRENT_DATE, p.birth_date))::INTEGER >= %s"
        )
        params.append(filters["min_age"])
    if filters["max_age"] is not None:
        conditions.append(
            "DATE_PART('year', AGE(CURRENT_DATE, p.birth_date))::INTEGER <= %s"
        )
        params.append(filters["max_age"])
    if filters["min_fame"] is not None:
        conditions.append("u.fame_rating >= %s")
        params.append(filters["min_fame"])
    if filters["max_fame"] is not None:
        conditions.append("u.fame_rating <= %s")
        params.append(filters["max_fame"])
    if filters["location"]:
        conditions.append(
            "LOWER(CONCAT_WS(' ', p.city, p.neighborhood)) LIKE %s"
        )
        params.append(f"%{filters['location'].lower()}%")
    if filters["tags"]:
        conditions.append(
            """
            EXISTS (
                SELECT 1
                FROM user_tags filter_tags
                JOIN tags filter_tag ON filter_tag.id = filter_tags.tag_id
                WHERE filter_tags.user_id = p.user_id
                  AND filter_tag.name = ANY(%s)
            )
            """
        )
        params.append(filters["tags"])

    extra_conditions = "".join(f"\n              AND {condition}" for condition in conditions)
    order_by = SORT_ORDERS.get(filters["sort"], SORT_ORDERS["relevance"])
    return execute(
        f"""
        WITH viewer AS (
            SELECT user_id, gender, sexual_orientation, latitude, longitude,
                   city, neighborhood
            FROM profiles
            WHERE user_id = %s
        ),
        candidates AS (
            SELECT
                u.id AS user_id,
                u.username,
                u.first_name,
                u.fame_rating,
                DATE_PART('year', AGE(CURRENT_DATE, p.birth_date))::INTEGER AS age,
                p.gender,
                p.biography,
                p.city,
                {map_columns}
                photo.filename AS profile_photo,
                COALESCE(shared.tags, ARRAY[]::VARCHAR[]) AS shared_tags,
                COALESCE(shared.tag_count, 0) AS shared_tag_count,
                CASE
                    WHEN viewer.neighborhood IS NOT NULL
                     AND p.neighborhood IS NOT NULL
                     AND LOWER(viewer.neighborhood) = LOWER(p.neighborhood)
                     AND (
                        viewer.city IS NULL
                        OR p.city IS NULL
                        OR LOWER(viewer.city) = LOWER(p.city)
                     )
                    THEN 2
                    WHEN viewer.city IS NOT NULL
                     AND p.city IS NOT NULL
                     AND LOWER(viewer.city) = LOWER(p.city)
                    THEN 1
                    ELSE 0
                END AS area_match_rank,
                CASE
                    WHEN viewer.latitude BETWEEN -90 AND 90
                     AND viewer.longitude BETWEEN -180 AND 180
                     AND p.latitude BETWEEN -90 AND 90
                     AND p.longitude BETWEEN -180 AND 180
                    THEN 6371 * 2 * ASIN(SQRT(LEAST(
                        1.0,
                        POWER(SIN(RADIANS(p.latitude - viewer.latitude) / 2), 2)
                        + COS(RADIANS(viewer.latitude))
                        * COS(RADIANS(p.latitude))
                        * POWER(SIN(RADIANS(p.longitude - viewer.longitude) / 2), 2)
                    )))
                    ELSE NULL
                END AS distance_km
            FROM viewer
            JOIN profiles p ON p.user_id <> viewer.user_id
            JOIN users u ON u.id = p.user_id
            JOIN photos photo
                ON photo.user_id = p.user_id AND photo.is_profile = TRUE
            LEFT JOIN LATERAL (
                SELECT
                    ARRAY_AGG(t.name ORDER BY t.name) AS tags,
                    COUNT(*)::INTEGER AS tag_count
                FROM user_tags own_tags
                JOIN user_tags candidate_tags
                    ON candidate_tags.tag_id = own_tags.tag_id
                   AND candidate_tags.user_id = p.user_id
                JOIN tags t ON t.id = own_tags.tag_id
                WHERE own_tags.user_id = viewer.user_id
            ) shared ON TRUE
            WHERE p.is_complete = TRUE
              AND u.is_active = TRUE
              AND u.is_verified = TRUE
              AND (
                    viewer.sexual_orientation IN ('bisexual', 'other')
                    OR (
                        viewer.sexual_orientation = 'heterosexual'
                        AND (
                            (viewer.gender = 'male' AND p.gender = 'female')
                            OR (viewer.gender = 'female' AND p.gender = 'male')
                        )
                    )
                    OR (
                        viewer.sexual_orientation = 'homosexual'
                        AND viewer.gender = p.gender
                    )
              )
              AND (
                    p.sexual_orientation IN ('bisexual', 'other')
                    OR (
                        p.sexual_orientation = 'heterosexual'
                        AND (
                            (p.gender = 'male' AND viewer.gender = 'female')
                            OR (p.gender = 'female' AND viewer.gender = 'male')
                        )
                    )
                    OR (
                        p.sexual_orientation = 'homosexual'
                        AND p.gender = viewer.gender
                    )
              )
              AND NOT EXISTS (
                    SELECT 1
                    FROM blocks b
                    WHERE (b.blocker_id = viewer.user_id AND b.blocked_id = p.user_id)
                       OR (b.blocker_id = p.user_id AND b.blocked_id = viewer.user_id)
              )
              AND NOT EXISTS (
                    SELECT 1 FROM likes l
                    WHERE l.from_user_id = viewer.user_id
                      AND l.to_user_id = p.user_id
              )
              AND NOT EXISTS (
                    SELECT 1 FROM matches m
                    WHERE m.user1_id = LEAST(viewer.user_id, p.user_id)
                      AND m.user2_id = GREATEST(viewer.user_id, p.user_id)
              )
              {map_condition}
              {extra_conditions}
        )
        SELECT *
        FROM candidates
        ORDER BY {order_by}
        LIMIT %s OFFSET %s
        """,
        (*params, limit, offset),
        fetchall=True,
    )


def get_received_likes(user_id: int):
    return execute(
        """
        SELECT u.id AS user_id, u.username, u.first_name, u.fame_rating,
               u.is_online, u.last_seen,
               DATE_PART('year', AGE(CURRENT_DATE, p.birth_date))::INTEGER AS age,
               p.city, photo.filename AS profile_photo, l.created_at
        FROM likes l
        JOIN users u ON u.id = l.from_user_id
        JOIN profiles p ON p.user_id = u.id
        JOIN photos photo ON photo.user_id = u.id AND photo.is_profile = TRUE
        WHERE l.to_user_id = %s
          AND u.is_active = TRUE
          AND u.is_verified = TRUE
          AND p.is_complete = TRUE
          AND NOT EXISTS (
              SELECT 1 FROM likes own_like
              WHERE own_like.from_user_id = %s AND own_like.to_user_id = u.id
          )
          AND NOT EXISTS (
              SELECT 1 FROM blocks b
              WHERE (b.blocker_id = %s AND b.blocked_id = u.id)
                 OR (b.blocker_id = u.id AND b.blocked_id = %s)
          )
        ORDER BY l.created_at DESC
        """,
        (user_id, user_id, user_id, user_id),
        fetchall=True,
    )


def get_sent_likes(user_id: int):
    return execute(
        """
        SELECT u.id AS user_id, u.username, u.first_name, u.fame_rating,
               u.is_online, u.last_seen,
               DATE_PART('year', AGE(CURRENT_DATE, p.birth_date))::INTEGER AS age,
               p.city, photo.filename AS profile_photo, l.created_at
        FROM likes l
        JOIN users u ON u.id = l.to_user_id
        JOIN profiles p ON p.user_id = u.id
        JOIN photos photo ON photo.user_id = u.id AND photo.is_profile = TRUE
        WHERE l.from_user_id = %s
          AND u.is_active = TRUE
          AND u.is_verified = TRUE
          AND p.is_complete = TRUE
          AND NOT EXISTS (
              SELECT 1 FROM blocks b
              WHERE (b.blocker_id = %s AND b.blocked_id = u.id)
                 OR (b.blocker_id = u.id AND b.blocked_id = %s)
          )
        ORDER BY l.created_at DESC
        """,
        (user_id, user_id, user_id),
        fetchall=True,
    )


def send_like(from_user_id: int, to_user_id: int):
    """Guarda el like y crea el match si ya existía el like recíproco."""
    with get_db() as conn:
        with conn.cursor() as cur:
            if from_user_id == to_user_id:
                return {"status": "unavailable", "matched": False}

            # Serialize likes between the same two users to avoid missing mutual matches.
            cur.execute(
                """
                SELECT id FROM users
                WHERE id IN (%s, %s)
                ORDER BY id
                FOR UPDATE
                """,
                (from_user_id, to_user_id),
            )
            if len(cur.fetchall()) != 2:
                return {"status": "unavailable", "matched": False}

            cur.execute(
                """
                SELECT
                    EXISTS (
                        SELECT 1 FROM photos
                        WHERE user_id = %s AND is_profile = TRUE
                    ) AS sender_has_photo,
                    EXISTS (
                        SELECT 1
                        FROM profiles p
                        JOIN users u ON u.id = p.user_id
                        JOIN photos photo
                          ON photo.user_id = p.user_id AND photo.is_profile = TRUE
                        WHERE p.user_id = %s
                          AND p.is_complete = TRUE
                          AND u.is_active = TRUE
                          AND u.is_verified = TRUE
                    ) AS recipient_is_eligible,
                    EXISTS (
                        SELECT 1 FROM blocks
                        WHERE (blocker_id = %s AND blocked_id = %s)
                           OR (blocker_id = %s AND blocked_id = %s)
                    ) AS users_are_blocked
                """,
                (
                    from_user_id,
                    to_user_id,
                    from_user_id,
                    to_user_id,
                    to_user_id,
                    from_user_id,
                ),
            )
            eligibility = cur.fetchone()
            if eligibility["users_are_blocked"]:
                return {"status": "unavailable", "matched": False}
            if not eligibility["sender_has_photo"]:
                return {"status": "missing_photo", "matched": False}
            if not eligibility["recipient_is_eligible"]:
                return {"status": "unavailable", "matched": False}

            cur.execute(
                """
                INSERT INTO likes (from_user_id, to_user_id)
                VALUES (%s, %s)
                ON CONFLICT (from_user_id, to_user_id) DO NOTHING
                RETURNING id
                """,
                (from_user_id, to_user_id),
            )
            if not cur.fetchone():
                return {"status": "already_liked", "matched": False}

            cur.execute(
                """
                SELECT EXISTS (
                    SELECT 1 FROM likes
                    WHERE from_user_id = %s AND to_user_id = %s
                ) AS is_mutual
                """,
                (to_user_id, from_user_id),
            )
            is_mutual = cur.fetchone()["is_mutual"]
            if is_mutual:
                cur.execute(
                    """
                    INSERT INTO matches (user1_id, user2_id)
                    VALUES (LEAST(%s, %s), GREATEST(%s, %s))
                    ON CONFLICT (user1_id, user2_id) DO NOTHING
                    """,
                    (from_user_id, to_user_id, from_user_id, to_user_id),
                )
                cur.execute(
                    """
                    INSERT INTO conversations (match_id)
                    SELECT id FROM matches
                    WHERE user1_id = LEAST(%s, %s)
                      AND user2_id = GREATEST(%s, %s)
                    ON CONFLICT (match_id) DO NOTHING
                    """,
                    (from_user_id, to_user_id, from_user_id, to_user_id),
                )
            return {"status": "sent", "matched": is_mutual}


def send_unlike(from_user_id: int, to_user_id: int):
    """Remove an outgoing like and end a mutual match if one exists."""
    with get_db() as conn:
        with conn.cursor() as cur:
            if from_user_id == to_user_id:
                return {"status": "unavailable"}

            cur.execute(
                """
                SELECT id FROM users
                WHERE id IN (%s, %s)
                ORDER BY id
                FOR UPDATE
                """,
                (from_user_id, to_user_id),
            )
            if len(cur.fetchall()) != 2:
                return {"status": "unavailable"}

            cur.execute(
                """
                DELETE FROM likes
                WHERE from_user_id = %s AND to_user_id = %s
                RETURNING id
                """,
                (from_user_id, to_user_id),
            )
            if not cur.fetchone():
                return {"status": "not_liked"}

            cur.execute(
                """
                DELETE FROM likes
                WHERE from_user_id = %s AND to_user_id = %s
                """,
                (to_user_id, from_user_id),
            )
            cur.execute(
                """
                DELETE FROM matches
                WHERE user1_id = LEAST(%s, %s)
                  AND user2_id = GREATEST(%s, %s)
                """,
                (from_user_id, to_user_id, from_user_id, to_user_id),
            )
            return {"status": "removed"}
