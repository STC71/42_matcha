import unittest
from unittest.mock import MagicMock, patch

from app.repositories.suggestions_repository import get_suggestions


class SuggestionQueryTests(unittest.TestCase):
    @patch("app.repositories.suggestions_repository.execute", return_value=[])
    def test_filters_are_bound_and_sort_is_selected_from_allowlist(self, execute):
        filters = {
            "min_age": 25,
            "max_age": 40,
            "min_fame": 10,
            "max_fame": 80,
            "location": "Málaga",
            "tags": ["hiking", "cinema"],
            "sort": "fame_desc",
        }

        get_suggestions(12, filters, 25, 0)

        query, params = execute.call_args.args[:2]
        self.assertIn("ORDER BY fame_rating DESC", query)
        self.assertIn("area_match_rank DESC", query)
        self.assertNotIn("Málaga", query)
        self.assertIn("%málaga%", params)
        self.assertIn(["hiking", "cinema"], params)

    @patch("app.repositories.suggestions_repository.execute", return_value=[])
    def test_map_query_requires_opt_in_and_returns_rounded_coordinates(self, execute):
        get_suggestions(
            12,
            {
                "min_age": None,
                "max_age": None,
                "min_fame": None,
                "max_fame": None,
                "location": "",
                "tags": [],
                "sort": "relevance",
            },
            501,
            0,
            include_map_points=True,
        )

        query = execute.call_args.args[0]
        self.assertIn("p.show_on_map = TRUE", query)
        self.assertIn("p.location_source = 'gps'", query)
        self.assertIn("ROUND(p.latitude::NUMERIC, 2)", query)
        self.assertIn("ROUND(p.longitude::NUMERIC, 2)", query)

    @patch("app.repositories.suggestions_repository.execute", return_value=[])
    def test_unrecognized_sort_uses_relevance_order(self, execute):
        get_suggestions(
            12,
            {
                "min_age": None,
                "max_age": None,
                "min_fame": None,
                "max_fame": None,
                "location": "",
                "tags": [],
                "sort": "fame_rating; DROP TABLE users",
            },
            25,
            0,
        )

        query = execute.call_args.args[0]
        self.assertIn(
            "ORDER BY area_match_rank DESC, distance_km ASC NULLS LAST",
            query,
        )
        self.assertNotIn("DROP TABLE", query)

    @patch("app.repositories.suggestions_repository.execute", return_value=[])
    def test_received_likes_exclude_mutual_likes_and_blocked_users(self, execute):
        from app.repositories.suggestions_repository import get_received_likes

        get_received_likes(12)

        query = execute.call_args.args[0]
        self.assertIn("p.is_complete = TRUE", query)
        self.assertIn("photo.is_profile = TRUE", query)
        self.assertIn("own_like.from_user_id = %s", query)
        self.assertIn("FROM blocks", query)


class UnlikeRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.cursor = MagicMock()
        self.connection = MagicMock()
        self.connection.cursor.return_value.__enter__.return_value = self.cursor
        self.db_context = MagicMock()
        self.db_context.__enter__.return_value = self.connection
        self.db_context.__exit__.return_value = False
        self.db = patch(
            "app.repositories.suggestions_repository.get_db",
            return_value=self.db_context,
        )
        self.db.start()
        self.addCleanup(self.db.stop)

    def test_unlike_removes_both_directions_and_the_match(self):
        from app.repositories.suggestions_repository import send_unlike

        self.cursor.fetchall.return_value = [{"id": 2}, {"id": 9}]
        self.cursor.fetchone.return_value = {"id": 17}

        self.assertEqual(send_unlike(2, 9), {"status": "removed"})

        statements = [call.args[0] for call in self.cursor.execute.call_args_list]
        self.assertEqual(len(statements), 4)
        self.assertIn("DELETE FROM likes", statements[1])
        self.assertIn("DELETE FROM likes", statements[2])
        self.assertIn("DELETE FROM matches", statements[3])


if __name__ == "__main__":
    unittest.main()
