"""Validation and business rules for proposing dates between matches."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from flask import current_app

from app.repositories import date_repository as date_repo
from app.services.notification_service import notify_user


class DateError(Exception):
    """A date proposal or status change is invalid."""

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


def get_upcoming_dates(user_id: int):
    dates = date_repo.get_upcoming_dates(user_id)
    zone = ZoneInfo(current_app.config["APP_TIMEZONE"])
    for date in dates:
        date["local_scheduled_at"] = date["scheduled_at"].astimezone(zone)
    return dates


def get_match(user_id: int, match_id: int):
    match = date_repo.get_match(user_id, match_id)
    if not match:
        raise DateError("Date proposals are only available for active matches.")
    return match


def _parse_scheduled_at(value: str):
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError) as error:
        raise DateError("Choose a valid date and time.") from error

    if parsed.tzinfo is None:
        zone = ZoneInfo(current_app.config["APP_TIMEZONE"])
        local = parsed.replace(tzinfo=zone)
        if local.astimezone(timezone.utc).astimezone(zone).replace(tzinfo=None) != parsed:
            raise DateError("That local time does not exist because of a clock change.")
        parsed = local

    if parsed <= datetime.now(parsed.tzinfo):
        raise DateError("Choose a date and time in the future.")
    return parsed.astimezone(timezone.utc)


def propose_date(user_id: int, match_id: int, form):
    title = (form.get("title") or "").strip()
    description = (form.get("description") or "").strip()
    location = (form.get("location") or "").strip()
    if not title or len(title) > 200:
        raise DateError("The title is required and must be 200 characters or fewer.")
    if len(description) > 2000:
        raise DateError("The description must be 2000 characters or fewer.")
    if len(location) > 255:
        raise DateError("The location must be 255 characters or fewer.")

    scheduled_at = _parse_scheduled_at(form.get("scheduled_at"))
    proposal = date_repo.create_proposal(
        user_id,
        match_id,
        title,
        description,
        location,
        scheduled_at,
    )
    if proposal.get("status") == "unavailable":
        raise DateError("This match is no longer available for a date proposal.")

    notify_user(
        proposal["recipient_id"],
        "system",
        user_id,
        proposal["id"],
        f"New date proposal: {title}",
    )
    return proposal


def update_date_status(user_id: int, date_id: int, action: str):
    result = date_repo.transition_date(user_id, date_id, action)
    if result.get("status") == "unavailable":
        raise DateError("This date proposal is no longer available.")
    if result.get("status") == "invalid_action":
        raise DateError("Choose a valid action.")
    if result.get("status") == "invalid_transition":
        raise DateError("This action is not available for the current date status.")

    action_text = {
        "accepted": "accepted",
        "declined": "declined",
        "cancelled": "cancelled",
    }[result["status"]]
    notify_user(
        result["recipient_id"],
        "system",
        user_id,
        result["id"],
        f"Date proposal '{result['title']}' was {action_text}.",
    )
    return result
