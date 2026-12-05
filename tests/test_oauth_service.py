import unittest
import time
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from app import create_app
from app.services.oauth_service import (
    OAuthError,
    authenticate_or_link,
    build_authorization_url,
    fetch_identity,
)


class OAuthServiceTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app("testing")
        self.context = self.app.app_context()
        self.context.push()
        self.app.config["FORTYTWO_CLIENT_ID"] = "test-client"
        self.app.config["FORTYTWO_CLIENT_SECRET"] = "test-secret"
        self.app.config["FORTYTWO_REDIRECT_URI"] = (
            "http://localhost:5000/auth/42/callback"
        )
        self.addCleanup(self.context.pop)

    def test_builds_stateful_authorization_url(self):
        url = build_authorization_url("opaque-state")
        query = parse_qs(urlparse(url).query)

        self.assertEqual(urlparse(url).scheme, "https")
        self.assertEqual(query["client_id"], ["test-client"])
        self.assertEqual(query["redirect_uri"], [
            "http://localhost:5000/auth/42/callback"
        ])
        self.assertEqual(query["state"], ["opaque-state"])
        self.assertEqual(query["scope"], ["public"])

    def test_requires_credentials_before_redirecting_to_provider(self):
        self.app.config["FORTYTWO_CLIENT_SECRET"] = ""

        with self.assertRaises(OAuthError):
            build_authorization_url("state")

    @patch("app.services.oauth_service.requests.get")
    @patch("app.services.oauth_service.requests.post")
    def test_exchanges_code_and_validates_42_identity(self, post, get):
        post_response = post.return_value
        post_response.json.return_value = {"access_token": "temporary-token"}
        profile_response = get.return_value
        profile_response.json.return_value = {
            "id": 42,
            "email": " Ada@Example.test ",
            "login": "Ada-42",
            "first_name": "Ada",
            "last_name": "Lovelace",
        }

        identity = fetch_identity("authorization-code")

        self.assertEqual(identity, {
            "provider_user_id": "42",
            "email": "ada@example.test",
            "login": "Ada-42",
            "first_name": "Ada",
            "last_name": "Lovelace",
        })
        post.assert_called_once()
        get.assert_called_once()
        self.assertEqual(
            get.call_args.kwargs["headers"]["Authorization"],
            "Bearer temporary-token",
        )

    @patch("app.services.oauth_service.requests.post")
    def test_rejects_a_malformed_token_response(self, post):
        post.return_value.json.return_value = []

        with self.assertRaises(OAuthError):
            fetch_identity("authorization-code")

    @patch("app.services.oauth_service.oauth_repository.create_oauth_user")
    @patch("app.services.oauth_service.oauth_repository.find_user_by_identity", return_value=None)
    @patch("app.services.oauth_service.user_repository.find_by_email", return_value=None)
    @patch("app.services.oauth_service.user_repository.find_by_username", return_value=None)
    @patch("app.services.oauth_service.hash_password", return_value="bcrypt-hash")
    def test_creates_verified_oauth_account_without_auto_linking_email(
        self, _hash, _find_username, _find_email, _find_identity, create_user
    ):
        create_user.return_value = {"id": 18, "username": "ada-42"}

        result = authenticate_or_link({
            "provider_user_id": "42",
            "email": "ada@example.test",
            "login": "Ada-42",
            "first_name": "Ada",
            "last_name": "Lovelace",
        })

        self.assertEqual(result["id"], 18)
        self.assertEqual(create_user.call_args.kwargs["username"], "ada-42")
        self.assertEqual(create_user.call_args.kwargs["provider"], "42_intra")

    @patch("app.services.oauth_service.oauth_repository.create_oauth_user")
    @patch("app.services.oauth_service.oauth_repository.find_user_by_identity", return_value=None)
    @patch(
        "app.services.oauth_service.user_repository.find_by_email",
        return_value={"id": 3},
    )
    @patch("app.services.oauth_service.user_repository.find_by_username")
    def test_refuses_to_link_an_existing_email_automatically(
        self, find_username, _find_email, _find_identity, create_user
    ):
        with self.assertRaises(OAuthError):
            authenticate_or_link({
                "provider_user_id": "42",
                "email": "existing@example.test",
                "login": "ada",
                "first_name": "Ada",
                "last_name": "Lovelace",
            })

        find_username.assert_not_called()
        create_user.assert_not_called()

    @patch("app.services.oauth_service.oauth_repository.link_identity", return_value=True)
    @patch("app.services.oauth_service.oauth_repository.find_user_by_identity", return_value=None)
    @patch(
        "app.services.oauth_service.user_repository.find_by_id",
        return_value={
            "id": 3,
            "username": "existing",
            "first_name": "Existing",
            "is_active": True,
            "is_verified": True,
        },
    )
    def test_links_to_the_authenticated_matcha_account(
        self, _find_user, find_identity, link_identity
    ):
        user = authenticate_or_link({
            "provider_user_id": "42",
            "email": "different@example.test",
            "login": "ada",
            "first_name": "Ada",
            "last_name": "Lovelace",
        }, link_user_id=3)

        self.assertEqual(user["id"], 3)
        link_identity.assert_called_once_with(3, "42_intra", "42")
        find_identity.assert_called_once_with("42_intra", "42")


class OAuthRouteTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app("testing")
        self.client = self.app.test_client()

    @patch("app.routes.auth.fetch_identity")
    def test_callback_rejects_state_mismatch_before_token_exchange(self, fetch_identity):
        with self.client.session_transaction() as user_session:
            user_session["oauth42_state"] = "expected"
            user_session["oauth42_started_at"] = 1_800_000_000
            user_session["oauth42_link_user_id"] = None

        response = self.client.get(
            "/auth/42/callback?state=attacker&code=authorization-code"
        )

        self.assertEqual(response.status_code, 400)
        fetch_identity.assert_not_called()

    @patch("app.routes.auth.user_repo.update_last_seen")
    @patch("app.routes.auth.authenticate_or_link")
    @patch("app.routes.auth.fetch_identity")
    def test_callback_establishes_a_session_after_valid_state(
        self, fetch_identity, authenticate, _update_last_seen
    ):
        user = {
            "id": 42,
            "username": "ada",
            "first_name": "Ada",
        }
        fetch_identity.return_value = {"provider_user_id": "42"}
        authenticate.return_value = user
        with self.client.session_transaction() as user_session:
            user_session["oauth42_state"] = "expected"
            user_session["oauth42_started_at"] = time.time()
            user_session["oauth42_link_user_id"] = None

        response = self.client.get(
            "/auth/42/callback?state=expected&code=authorization-code"
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/browse/suggestions")
        with self.client.session_transaction() as user_session:
            self.assertEqual(user_session["user_id"], 42)
            self.assertEqual(user_session["username"], "ada")
        authenticate.assert_called_once_with(
            {"provider_user_id": "42"}, None
        )


if __name__ == "__main__":
    unittest.main()
