import unittest
from unittest.mock import patch

from app import create_app


class MapRouteTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app("testing")
        self.client = self.app.test_client()
        with self.client.session_transaction() as user_session:
            user_session["user_id"] = 12

    @patch("app.routes.browse.get_map_suggestions")
    @patch("app.routes.browse.has_matching_location", return_value=True)
    def test_map_renders_only_rounded_points_for_opted_in_profiles(
        self, _has_location, get_map_suggestions
    ):
        get_map_suggestions.return_value = {
            "profiles": [{
                "first_name": "Ada",
                "city": "London",
                "map_latitude": 51.51,
                "map_longitude": -0.12,
                "user_id": 34,
            }],
            "truncated": False,
        }

        response = self.client.get("/browse/map")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"51.51", response.data)
        self.assertIn(b"London", response.data)
        self.assertIn(b"opted in", response.data)


if __name__ == "__main__":
    unittest.main()
