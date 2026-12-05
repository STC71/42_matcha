"""Seed the development database with complete synthetic Matcha profiles."""
from datetime import date, timedelta
import os
from pathlib import Path
import random
import secrets

import bcrypt
import psycopg2.extras
from dotenv import load_dotenv
from PIL import Image, ImageDraw, ImageFont

PROFILE_COUNT = 500
SEED_PREFIX = "matcha_seed_"
PROFILE_PHOTO = "seed-profile.png"
REFERENCE_DATE = date(2026, 1, 1)

FIRST_NAMES = (
    "Alex", "Alicia", "Amir", "Ana", "Ari", "Ava", "Bruno", "Camila",
    "Carmen", "Daniel", "Dara", "Diego", "Elena", "Elliot", "Fatima",
    "Gabriel", "Hana", "Hugo", "Ines", "Iris", "Javier", "Kai", "Leila",
    "Leo", "Lucia", "Mara", "Mateo", "Mia", "Nadia", "Noah", "Olivia",
)
LAST_NAMES = (
    "Adams", "Alvarez", "Anderson", "Baker", "Bell", "Bennett", "Brooks",
    "Campbell", "Carter", "Clark", "Collins", "Cook", "Cooper", "Cruz",
    "Diaz", "Edwards", "Evans", "Flores", "Garcia", "Gomez", "Gonzalez",
    "Green", "Hall", "Harris", "Hill", "Hughes", "Jackson", "Johnson",
    "Kelly", "Kim", "King", "Lee", "Lewis", "Lopez", "Martin", "Miller",
    "Mitchell", "Moore", "Morgan", "Morris", "Murphy", "Nelson", "Parker",
    "Perez", "Phillips", "Reed", "Rivera", "Roberts", "Rodriguez", "Ross",
)
GENDERS = ("male", "female", "non-binary", "other")
ORIENTATIONS = ("heterosexual", "homosexual", "bisexual", "other")
TAGS = (
    "art", "baking", "board-games", "books", "cinema", "climbing",
    "cooking", "cycling", "design", "fitness", "hiking", "history",
    "languages", "live-music", "meditation", "museums", "nature",
    "photography", "podcasts", "reading", "science", "surfing",
    "technology", "travel", "vegan", "volunteering", "yoga",
)
CITIES = (
    ("Málaga", "Centro", 36.7213, -4.4214),
    ("Madrid", "Centro", 40.4168, -3.7038),
    ("Barcelona", "Eixample", 41.3874, 2.1686),
    ("Valencia", "Ciutat Vella", 39.4699, -0.3763),
    ("Sevilla", "Triana", 37.3891, -5.9845),
    ("Zaragoza", "Casco Antiguo", 41.6488, -0.8891),
    ("Bilbao", "Abando", 43.2630, -2.9350),
    ("Granada", "Centro", 37.1773, -3.5986),
)


def build_seed_records() -> list[dict]:
    """Build the same 500 adult demo records on every run."""
    rng = random.Random(42042)
    records = []
    for offset in range(PROFILE_COUNT):
        number = offset + 1
        city, neighborhood, city_lat, city_lng = CITIES[offset % len(CITIES)]
        interests = rng.sample(TAGS, rng.randint(2, 10))
        age = rng.randint(19, 70)
        birth_date = REFERENCE_DATE - timedelta(
            days=age * 365 + rng.randint(0, 364)
        )
        first_name = FIRST_NAMES[offset % len(FIRST_NAMES)]
        last_name = LAST_NAMES[(offset // len(FIRST_NAMES)) % len(LAST_NAMES)]
        lat = round(city_lat + rng.uniform(-0.015, 0.015), 6)
        lng = round(city_lng + rng.uniform(-0.015, 0.015), 6)
        records.append({
            "username": f"{SEED_PREFIX}{number:04d}",
            "email": f"{SEED_PREFIX}{number:04d}@example.test",
            "first_name": first_name,
            "last_name": last_name,
            "gender": GENDERS[offset % len(GENDERS)],
            "sexual_orientation": ORIENTATIONS[(offset // 2) % len(ORIENTATIONS)],
            "birth_date": birth_date,
            "biography": (
                f"Demo profile {number}: I enjoy {interests[0]}, "
                f"{interests[1]} and exploring {city}. "
                "Looking for good conversation and new experiences."
            ),
            "city": city,
            "neighborhood": neighborhood,
            "latitude": lat,
            "longitude": lng,
            "fame_rating": 20 + (number * 37) % 81,
            "tags": interests,
        })
    return records


def _write_profile_avatar(path: Path, user_id: int, record: dict) -> None:
    """Create a local illustration for synthetic users without external assets."""
    path.parent.mkdir(parents=True, exist_ok=True)
    hue = (user_id * 47) % 180
    background = (205 + hue // 6, 215 + hue // 8, 225 + hue // 10)
    clothing = (48 + hue // 3, 92 + hue // 4, 106 + hue // 2)
    image = Image.new("RGB", (480, 600), background)
    draw = ImageDraw.Draw(image)
    draw.ellipse((160, 90, 320, 250), fill=(245, 215, 187))
    draw.ellipse((65, 265, 415, 700), fill=clothing)
    initials = f"{record['first_name'][0]}{record['last_name'][0]}"
    draw.text((240, 485), initials, anchor="mm", fill="white",
              font=ImageFont.load_default())
    image.save(path, format="PNG", optimize=True)


def seed_profiles() -> int:
    from app.utils.db import get_db

    records = build_seed_records()
    password_hash = bcrypt.hashpw(
        secrets.token_urlsafe(32).encode("utf-8"),
        bcrypt.gensalt(rounds=12),
    ).decode("utf-8")
    usernames = [record["username"] for record in records]
    user_rows = [
        (
            record["email"], record["username"], record["first_name"],
            record["last_name"], password_hash, True, True,
            record["fame_rating"],
        )
        for record in records
    ]
    root = Path(__file__).resolve().parents[1]
    upload_root = Path(os.getenv("UPLOAD_FOLDER", "uploads"))
    if not upload_root.is_absolute():
        upload_root = root / upload_root

    created_files = []
    try:
        with get_db() as conn:
            with conn.cursor() as cur:
                psycopg2.extras.execute_values(
                    cur,
                    """
                    INSERT INTO users (
                        email, username, first_name, last_name, password_hash,
                        is_verified, is_active, fame_rating
                    )
                    VALUES %s
                    ON CONFLICT DO NOTHING
                    """,
                    user_rows,
                )
                cur.execute(
                    "SELECT id, username FROM users WHERE username = ANY(%s)",
                    (usernames,),
                )
                user_ids = {row["username"]: row["id"] for row in cur.fetchall()}
                if len(user_ids) != PROFILE_COUNT:
                    raise RuntimeError(
                        "Could not create all seed accounts; check for username "
                        "or email conflicts."
                    )

                cur.execute(
                    "DELETE FROM user_tags WHERE user_id = ANY(%s)",
                    ([user_ids[username] for username in usernames],),
                )
                profile_rows = []
                tag_rows = []
                for record in records:
                    user_id = user_ids[record["username"]]
                    profile_rows.append((
                        user_id, record["gender"], record["sexual_orientation"],
                        record["biography"], record["birth_date"], record["city"],
                        record["neighborhood"], record["latitude"],
                        record["longitude"], "manual", True,
                    ))
                    tag_rows.extend((user_id, tag) for tag in record["tags"])

                psycopg2.extras.execute_values(
                    cur,
                    """
                    INSERT INTO profiles (
                        user_id, gender, sexual_orientation, biography, birth_date,
                        city, neighborhood, latitude, longitude, location_source,
                        is_complete
                    )
                    VALUES %s
                    ON CONFLICT (user_id) DO UPDATE SET
                        gender = EXCLUDED.gender,
                        sexual_orientation = EXCLUDED.sexual_orientation,
                        biography = EXCLUDED.biography,
                        birth_date = EXCLUDED.birth_date,
                        city = EXCLUDED.city,
                        neighborhood = EXCLUDED.neighborhood,
                        latitude = EXCLUDED.latitude,
                        longitude = EXCLUDED.longitude,
                        location_source = EXCLUDED.location_source,
                        is_complete = EXCLUDED.is_complete
                    """,
                    profile_rows,
                )
                psycopg2.extras.execute_values(
                    cur,
                    "INSERT INTO tags (name) VALUES %s ON CONFLICT (name) DO NOTHING",
                    [(tag,) for tag in TAGS],
                )
                cur.execute("SELECT id, name FROM tags WHERE name = ANY(%s)", (list(TAGS),))
                tag_ids = {row["name"]: row["id"] for row in cur.fetchall()}
                psycopg2.extras.execute_values(
                    cur,
                    """
                    INSERT INTO user_tags (user_id, tag_id)
                    VALUES %s
                    ON CONFLICT (user_id, tag_id) DO NOTHING
                    """,
                    [(user_id, tag_ids[tag]) for user_id, tag in tag_rows],
                )

                for username in usernames:
                    user_id = user_ids[username]
                    cur.execute(
                        """
                        INSERT INTO photos (user_id, filename, original_name, is_profile)
                        SELECT %s, %s, %s, TRUE
                        WHERE NOT EXISTS (
                            SELECT 1 FROM photos
                            WHERE user_id = %s AND is_profile = TRUE
                        )
                        ON CONFLICT DO NOTHING
                        """,
                        (user_id, PROFILE_PHOTO, PROFILE_PHOTO, user_id),
                    )

                cur.execute(
                    """
                    SELECT p.user_id, p.filename
                    FROM photos p
                    WHERE p.is_profile = TRUE AND p.user_id = ANY(%s)
                    """,
                    ([user_ids[username] for username in usernames],),
                )
                profile_photos = cur.fetchall()
                record_by_id = {
                    user_ids[record["username"]]: record for record in records
                }
                for photo in profile_photos:
                    if photo["filename"] != PROFILE_PHOTO:
                        continue
                    path = upload_root / str(photo["user_id"]) / PROFILE_PHOTO
                    if not path.exists():
                        _write_profile_avatar(
                            path, photo["user_id"], record_by_id[photo["user_id"]]
                        )
                        created_files.append(path)

                cur.execute(
                    """
                    SELECT COUNT(DISTINCT u.id) AS profile_count
                    FROM users u
                    JOIN profiles p ON p.user_id = u.id
                    JOIN photos ph ON ph.user_id = u.id AND ph.is_profile = TRUE
                    WHERE u.username = ANY(%s)
                      AND p.is_complete = TRUE
                      AND u.is_verified = TRUE
                      AND u.is_active = TRUE
                    """,
                    (usernames,),
                )
                seeded_count = cur.fetchone()["profile_count"]
                if seeded_count != PROFILE_COUNT:
                    raise RuntimeError(
                        f"Expected {PROFILE_COUNT} complete profiles, found {seeded_count}."
                    )
    except Exception:
        for path in created_files:
            path.unlink(missing_ok=True)
        raise

    return seeded_count


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parents[1]
    load_dotenv(project_root / ".env")
    print(f"Seeded {seed_profiles()} complete synthetic profiles.")
