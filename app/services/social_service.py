"""Validation and business rules for safety-related profile actions."""
from app.repositories import social_repository as social_repo


class SocialError(Exception):
    """A profile safety action could not be completed."""

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


def block_user(blocker_id: int, blocked_id: int):
    if blocker_id == blocked_id:
        raise SocialError("You cannot block your own account.")
    if not social_repo.block_user(blocker_id, blocked_id):
        raise SocialError("This profile is unavailable or already blocked.")


def unblock_user(blocker_id: int, blocked_id: int):
    if not social_repo.unblock_user(blocker_id, blocked_id):
        raise SocialError("This profile is not on your blocked list.")


def get_blocked_users(user_id: int):
    return social_repo.get_blocked_users(user_id)


def report_user(reporter_id: int, reported_id: int, reason: str):
    if reporter_id == reported_id:
        raise SocialError("You cannot report your own account.")
    normalized_reason = (reason or "").strip()
    if not normalized_reason:
        raise SocialError("Please provide a reason for the report.")
    if len(normalized_reason) > 500:
        raise SocialError("The report reason must be 500 characters or fewer.")
    if not social_repo.report_user(reporter_id, reported_id, normalized_reason):
        raise SocialError("This profile is unavailable or has already been reported.")
