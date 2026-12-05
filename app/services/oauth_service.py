"""OAuth 2.0 authorization-code flow for 42 Intra."""
import re
import secrets
from urllib.parse import urlencode

import psycopg2
import requests
from flask import current_app

from app.repositories import oauth_repository
from app.repositories import user_repository
from app.utils.security import hash_password

PROVIDER = "42_intra"
AUTHORIZE_URL = "https://api.intra.42.fr/oauth/authorize"
TOKEN_URL = "https://api.intra.42.fr/oauth/token"
PROFILE_URL = "https://api.intra.42.fr/v2/me"


class OAuthError(Exception):
    """Expected OAuth configuration, provider, or account error."""


def build_authorization_url(state: str) -> str:
    client_id = current_app.config["FORTYTWO_CLIENT_ID"]
    client_secret = current_app.config["FORTYTWO_CLIENT_SECRET"]
    if not client_id or not client_secret:
        raise OAuthError(
            "42 Intra login is not configured. Set its client credentials in .env."
        )
    query = urlencode({
        "client_id": client_id,
        "redirect_uri": current_app.config["FORTYTWO_REDIRECT_URI"],
        "response_type": "code",
        "scope": "public",
        "state": state,
    })
    return f"{AUTHORIZE_URL}?{query}"


def fetch_identity(code: str) -> dict:
    if not isinstance(code, str) or not code or len(code) > 2048:
        raise OAuthError("42 Intra returned an invalid authorization code.")

    try:
        token_response = requests.post(
            TOKEN_URL,
            data={
                "grant_type": "authorization_code",
                "client_id": current_app.config["FORTYTWO_CLIENT_ID"],
                "client_secret": current_app.config["FORTYTWO_CLIENT_SECRET"],
                "code": code,
                "redirect_uri": current_app.config["FORTYTWO_REDIRECT_URI"],
            },
            timeout=(5, 10),
        )
        token_response.raise_for_status()
        token_data = token_response.json()
        if not isinstance(token_data, dict):
            raise OAuthError("42 Intra returned an invalid token response.")
        access_token = token_data.get("access_token")
        if not isinstance(access_token, str) or not access_token:
            raise OAuthError("42 Intra did not return an access token.")

        profile_response = requests.get(
            PROFILE_URL,
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=(5, 10),
        )
        profile_response.raise_for_status()
        profile_data = profile_response.json()
    except OAuthError:
        raise
    except (requests.RequestException, ValueError) as error:
        current_app.logger.warning(
            "42 Intra OAuth request failed: %s", type(error).__name__
        )
        raise OAuthError(
            "Could not verify your 42 Intra account. Please try again."
        ) from error

    if not isinstance(profile_data, dict):
        raise OAuthError("42 Intra returned invalid profile data.")

    subject = profile_data.get("id")
    if type(subject) is int and subject > 0:
        subject = str(subject)
    if (
        not isinstance(subject, str)
        or not subject
        or len(subject) > 128
    ):
        raise OAuthError("42 Intra returned an invalid account identifier.")

    email = profile_data.get("email")
    login = profile_data.get("login")
    first_name = profile_data.get("first_name")
    last_name = profile_data.get("last_name")
    if not all(isinstance(value, str) and value.strip() for value in (
        email, login, first_name, last_name
    )):
        raise OAuthError(
            "42 Intra must provide an email, login, first name, and last name."
        )

    email = email.strip().lower()
    if (
        len(email) > 255
        or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)
        or len(login.strip()) > 50
        or len(first_name.strip()) > 100
        or len(last_name.strip()) > 100
    ):
        raise OAuthError("42 Intra returned invalid account details.")

    return {
        "provider_user_id": subject,
        "email": email,
        "login": login.strip(),
        "first_name": first_name.strip(),
        "last_name": last_name.strip(),
    }


def _available_username(login: str, provider_user_id: str) -> str:
    base = re.sub(r"[^a-z0-9._-]+", "-", login.lower()).strip("._-")
    base = (base or f"42user{provider_user_id}")[:50]
    username = base
    suffix = 2
    while user_repository.find_by_username(username):
        suffix_text = f"-{suffix}"
        username = f"{base[:50 - len(suffix_text)]}{suffix_text}"
        suffix += 1
    return username


def authenticate_or_link(identity: dict, link_user_id: int | None = None) -> dict:
    provider_user_id = identity["provider_user_id"]
    existing = oauth_repository.find_user_by_identity(PROVIDER, provider_user_id)

    if link_user_id is not None:
        account = user_repository.find_by_id(link_user_id)
        if not account or not account["is_active"] or not account["is_verified"]:
            raise OAuthError("The Matcha account is not available for linking.")
        if existing and existing["id"] != link_user_id:
            raise OAuthError("This 42 Intra account is linked to another Matcha account.")
        if not oauth_repository.link_identity(
            link_user_id, PROVIDER, provider_user_id
        ):
            raise OAuthError("This 42 Intra account could not be linked.")
        return account

    if existing:
        if not existing["is_active"] or not existing["is_verified"]:
            raise OAuthError("This Matcha account is not available.")
        return existing

    if user_repository.find_by_email(identity["email"]):
        raise OAuthError(
            "That email already belongs to a Matcha account. Sign in there first, "
            "then link 42 Intra from your profile."
        )

    username = _available_username(identity["login"], provider_user_id)
    password_hash = hash_password(secrets.token_urlsafe(48))
    try:
        return oauth_repository.create_oauth_user(
            email=identity["email"],
            username=username,
            first_name=identity["first_name"],
            last_name=identity["last_name"],
            password_hash=password_hash,
            provider=PROVIDER,
            provider_user_id=provider_user_id,
        )
    except psycopg2.errors.UniqueViolation as error:
        existing = oauth_repository.find_user_by_identity(
            PROVIDER, provider_user_id
        )
        if existing:
            return existing
        raise OAuthError(
            "A Matcha account with these details already exists. Sign in and link 42 Intra from your profile."
        ) from error
