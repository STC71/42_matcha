"""
Lógica de negocio de sugerencias y matching.
"""
from app.repositories import suggestions_repository as suggestions_repo
from app.services.notification_service import notify_user


PAGE_SIZE = 24
MAX_MAP_POINTS = 500
MAX_PAGE = 10000
SORT_OPTIONS = {
    "relevance", "location", "age_asc", "age_desc",
    "fame_desc", "fame_asc", "tags_desc",
}


class MatchingError(Exception):
    """Error de negocio al expresar interés."""

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class SearchValidationError(Exception):
    """Invalid filters or sort options submitted by the browser."""

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


def parse_search_filters(query) -> dict:
    def parse_integer(name, minimum, maximum):
        raw = (query.get(name) or "").strip()
        if not raw:
            return None
        try:
            value = int(raw)
        except ValueError as error:
            raise SearchValidationError(f"{name.replace('_', ' ').title()} must be a number.") from error
        if not minimum <= value <= maximum:
            raise SearchValidationError(
                f"{name.replace('_', ' ').title()} must be between {minimum} and {maximum}."
            )
        return value

    min_age = parse_integer("min_age", 18, 120)
    max_age = parse_integer("max_age", 18, 120)
    min_fame = parse_integer("min_fame", 0, 100)
    max_fame = parse_integer("max_fame", 0, 100)
    if min_age is not None and max_age is not None and min_age > max_age:
        raise SearchValidationError("Minimum age cannot exceed maximum age.")
    if min_fame is not None and max_fame is not None and min_fame > max_fame:
        raise SearchValidationError("Minimum fame cannot exceed maximum fame.")

    location = (query.get("location") or "").strip()
    if len(location) > 120:
        raise SearchValidationError("Location must be 120 characters or fewer.")

    tags = []
    for tag in (query.get("tags") or "").split(","):
        normalized = tag.strip().lower().lstrip("#")
        if not normalized:
            continue
        if len(normalized) > 50:
            raise SearchValidationError("Each tag must be 50 characters or fewer.")
        if normalized not in tags:
            tags.append(normalized)
    if len(tags) > 10:
        raise SearchValidationError("Choose up to 10 tags.")

    sort = (query.get("sort") or "relevance").strip()
    if sort not in SORT_OPTIONS:
        raise SearchValidationError("Choose a supported sort order.")
    page = parse_integer("page", 1, MAX_PAGE) or 1

    return {
        "min_age": min_age,
        "max_age": max_age,
        "min_fame": min_fame,
        "max_fame": max_fame,
        "location": location,
        "tags": tags,
        "tags_text": ", ".join(f"#{tag}" for tag in tags),
        "sort": sort,
        "page": page,
    }


def get_suggestions(user_id: int, query) -> dict:
    filters = parse_search_filters(query)
    rows = suggestions_repo.get_suggestions(
        user_id,
        filters,
        PAGE_SIZE + 1,
        (filters["page"] - 1) * PAGE_SIZE,
    )
    return {
        "profiles": rows[:PAGE_SIZE],
        "filters": filters,
        "has_next": len(rows) > PAGE_SIZE,
        "page": filters["page"],
    }


def get_map_suggestions(user_id: int, query) -> dict:
    filters = parse_search_filters(query)
    rows = suggestions_repo.get_suggestions(
        user_id,
        filters,
        MAX_MAP_POINTS + 1,
        0,
        include_map_points=True,
    )
    return {
        "profiles": rows[:MAX_MAP_POINTS],
        "filters": filters,
        "truncated": len(rows) > MAX_MAP_POINTS,
    }


def get_like_lists(user_id: int) -> dict:
    return {
        "received_likes": suggestions_repo.get_received_likes(user_id),
        "sent_likes": suggestions_repo.get_sent_likes(user_id),
    }


def like_user(from_user_id: int, to_user_id: int) -> bool:
    """Envía un like y devuelve True cuando se forma un match."""
    result = suggestions_repo.send_like(from_user_id, to_user_id)
    if result["status"] == "missing_photo":
        raise MatchingError("Add a profile photo before liking someone.")
    if result["status"] == "unavailable":
        raise MatchingError("This profile is no longer available to like.")
    if result["status"] == "already_liked":
        raise MatchingError("You have already liked this profile.")
    if result["matched"]:
        notify_user(from_user_id, "match", to_user_id, to_user_id)
        notify_user(to_user_id, "match", from_user_id, from_user_id)
    else:
        notify_user(to_user_id, "like", from_user_id, from_user_id)
    return result["matched"]


def unlike_user(from_user_id: int, to_user_id: int):
    result = suggestions_repo.send_unlike(from_user_id, to_user_id)
    if result["status"] == "unavailable":
        raise MatchingError("This profile is no longer available.")
    if result["status"] == "not_liked":
        raise MatchingError("You have not liked this profile.")
    notify_user(to_user_id, "unlike", from_user_id, from_user_id)
