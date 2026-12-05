"""
Lógica de negocio del perfil.
"""
from datetime import date
import math
from app.repositories import profile_repository as profile_repo


class ProfileError(Exception):
    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


def get_my_profile(user_id: int) -> dict:
    profile = profile_repo.get_profile(user_id)
    if not profile:
        raise ProfileError("Profile not found.")
    profile["tags"] = profile_repo.get_user_tags(user_id)
    profile["photos"] = profile_repo.get_photos(user_id)
    return profile


def has_matching_location(user_id: int) -> bool:
    return profile_repo.has_matching_location(user_id)


def update_my_profile(user_id: int, form_data: dict, tag_list: list[str]):
    """
    Actualiza el perfil y calcula si está completo.
    Un perfil se considera completo cuando tiene:
    - gender
    - sexual_orientation
    - biography (mínimo 10 caracteres)
    - al menos 1 foto de perfil
    """
    gender = form_data.get("gender") or None
    orientation = form_data.get("sexual_orientation") or "bisexual"
    bio = (form_data.get("biography") or "").strip()
    birth_date_raw = (form_data.get("birth_date") or "").strip()
    city = (form_data.get("city") or "").strip() or None
    neighborhood = (form_data.get("neighborhood") or "").strip() or None
    location_source = form_data.get("location_source") or "manual"
    show_on_map = form_data.get("show_on_map") == "on"

    # Validaciones básicas
    if gender and gender not in ("male", "female", "non-binary", "other"):
        raise ProfileError("Invalid gender.")
    if orientation not in ("heterosexual", "homosexual", "bisexual", "other"):
        raise ProfileError("Invalid sexual orientation.")
    if len(bio) > 500:
        raise ProfileError("Biography must be 500 characters or fewer.")
    if city and len(city) > 120 or neighborhood and len(neighborhood) > 120:
        raise ProfileError("City and neighborhood must be 120 characters or fewer.")
    if len(tag_list) > 20:
        raise ProfileError("You can add up to 20 interests.")

    birth_date = None
    if birth_date_raw:
        try:
            birth_date = date.fromisoformat(birth_date_raw)
        except ValueError as error:
            raise ProfileError("Enter a valid birth date.") from error
        today = date.today()
        age = today.year - birth_date.year - (
            (today.month, today.day) < (birth_date.month, birth_date.day)
        )
        if birth_date > today or age < 18:
            raise ProfileError("You must be at least 18 years old.")

    if location_source not in ("gps", "manual"):
        raise ProfileError("Choose GPS or manual location.")
    latitude = longitude = None
    if location_source == "gps":
        try:
            latitude = float(form_data.get("latitude", ""))
            longitude = float(form_data.get("longitude", ""))
        except (TypeError, ValueError) as error:
            raise ProfileError("Use your location or choose manual entry.") from error
        if (
            not math.isfinite(latitude)
            or not math.isfinite(longitude)
            or not -90 <= latitude <= 90
            or not -180 <= longitude <= 180
        ):
            raise ProfileError("The GPS coordinates are invalid.")
    elif not city and not neighborhood:
        latitude = longitude = None
    if show_on_map and (
        location_source != "gps" or latitude is None or longitude is None
    ):
        raise ProfileError(
            "Use GPS and explicitly share your approximate location to appear on the map."
        )

    normalized_tags = []
    for tag in tag_list:
        name = tag.strip().lower().lstrip("#")
        if name and len(name) > 50:
            raise ProfileError("Each interest must be 50 characters or fewer.")
        if name and name not in normalized_tags:
            normalized_tags.append(name)

    # Comprobamos si tiene foto de perfil
    photos = profile_repo.get_photos(user_id)
    has_profile_photo = any(p["is_profile"] for p in photos)

    is_complete = bool(
        gender
        and orientation
        and len(bio) >= 10
        and has_profile_photo
    )

    profile_repo.update_profile(user_id, {
        "gender": gender,
        "sexual_orientation": orientation,
        "biography": bio,
        "birth_date": birth_date,
        "city": city,
        "neighborhood": neighborhood,
        "latitude": latitude,
        "longitude": longitude,
        "location_source": location_source,
        "show_on_map": show_on_map,
        "is_complete": is_complete,
    })

    # Tags
    profile_repo.set_user_tags(user_id, normalized_tags)

    return is_complete
