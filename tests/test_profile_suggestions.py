import unittest
from unittest.mock import patch

from app import create_app


class ProfileSuggestionTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app("testing")
        self.app.config["WTF_CSRF_ENABLED"] = False
        self.client = self.app.test_client()

    def set_user(self):
        with self.client.session_transaction() as user_session:
            user_session["user_id"] = 3
            user_session["username"] = "viewer"

    @patch(
        "app.routes.profile.profile_repo.get_popular_tags",
        return_value=[{"name": "travel", "usage_count": 20}],
    )
    @patch(
        "app.routes.profile.get_my_profile",
        return_value={
            "user_id": 3,
            "username": "viewer",
            "first_name": "Alex",
            "last_name": "Example",
            "email": "alex@example.test",
            "is_complete": True,
            "gender": "other",
            "sexual_orientation": "bisexual",
            "biography": "",
            "birth_date": None,
            "city": "Madrid",
            "neighborhood": "",
            "latitude": None,
            "longitude": None,
            "location_source": "manual",
            "show_on_map": False,
            "photos": [],
            "tags": [],
        },
    )
    def test_profile_editor_displays_seeded_popular_tags(self, get_profile, get_tags):
        self.set_user()

        response = self.client.get("/profile/me")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Popular tags", response.data)
        self.assertIn(b'data-tag-suggestion data-tag="travel"', response.data)
        get_profile.assert_called_once_with(3)
        get_tags.assert_called_once_with()

    def test_public_profile_displays_like_and_connection_state(self):
        states = (
            (True, True, b"You are connected."),
            (False, True, b"This person liked you."),
            (True, False, b"You liked this profile."),
        )

        for viewer_liked, liked_viewer, expected in states:
            with self.subTest(viewer_liked=viewer_liked, liked_viewer=liked_viewer):
                self.set_user()
                profile = {
                    "user_id": 8,
                    "username": "other",
                    "first_name": "Sam",
                    "fame_rating": 50,
                    "is_online": True,
                    "last_seen": None,
                    "gender": "other",
                    "sexual_orientation": "bisexual",
                    "biography": "",
                    "age": 25,
                    "city": "Madrid",
                    "neighborhood": "",
                    "viewer_liked": viewer_liked,
                    "liked_viewer": liked_viewer,
                }
                with (
                    patch(
                        "app.routes.profile.profile_repo.get_public_profile",
                        return_value=profile,
                    ),
                    patch("app.routes.profile.profile_repo.get_user_tags", return_value=[]),
                    patch("app.routes.profile.profile_repo.get_photos", return_value=[]),
                    patch("app.routes.profile.notify_user"),
                ):
                    response = self.client.get("/profile/8")

                self.assertEqual(response.status_code, 200)
                self.assertIn(expected, response.data)
                self.assertEqual(
                    b'action="/browse/like/8"' in response.data,
                    not viewer_liked,
                )


if __name__ == "__main__":
    unittest.main()
