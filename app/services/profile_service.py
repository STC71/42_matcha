"""
Lógica de negocio del perfil.
"""
from datetime import date, datetime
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
    birth_date = form_data.get("birth_date") or None
    city = (form_data.get("city") or "").strip() or None
    neighborhood = (form_data.get("neighborhood") or "").strip() or None

    # Validaciones básicas
    if gender and gender not in ("male", "female", "non-binary", "other"):
        raise ProfileError("Invalid gender.")
    if orientation not in ("heterosexual", "homosexual", "bisexual", "other"):
        raise ProfileError("Invalid sexual orientation.")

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
        "latitude": form_data.get("latitude"),
        "longitude": form_data.get("longitude"),
        "location_source": form_data.get("location_source", "manual"),
        "is_complete": is_complete,
    })

    # Tags
    profile_repo.set_user_tags(user_id, tag_list)

    return is_complete
