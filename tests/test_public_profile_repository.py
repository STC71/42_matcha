import unittest
from unittest.mock import MagicMock, patch

from app.repositories.profile_repository import get_public_profile
from app.repositories.profile_repository import get_recent_visitors


class PublicProfileRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.cursor = MagicMock()
        self.connection = MagicMock()
        self.connection.cursor.return_value.__enter__.return_value = self.cursor
        self.db_context = MagicMock()
        self.db_context.__enter__.return_value = self.connection
        self.db_context.__exit__.return_value = False
        self.db = patch(
            "app.repositories.profile_repository.get_db",
            return_value=self.db_context,
        )
        self.db.start()
        self.addCleanup(self.db.stop)

    def test_records_a_visit_only_for_an_eligible_public_profile(self):
        profile = {"user_id": 8, "username": "alex"}
        self.cursor.fetchone.return_value = profile

        result = get_public_profile(3, 8)

        self.assertEqual(result, profile)
        select_query, select_params = self.cursor.execute.call_args_list[0].args
        self.assertIn("p.is_complete = TRUE", select_query)
        self.assertIn("u.is_verified = TRUE", select_query)
        self.assertIn("photo.is_profile = TRUE", select_query)
        self.assertIn("FROM blocks", select_query)
        self.assertIn("AS viewer_liked", select_query)
        self.assertIn("AS liked_viewer", select_query)
        self.assertNotIn("u.email", select_query)
        self.assertEqual(select_params, (3, 3, 8, 3, 3, 3))
        insert_query, insert_params = self.cursor.execute.call_args_list[1].args
        self.assertIn("INSERT INTO profile_views", insert_query)
        self.assertEqual(insert_params, (3, 8))

    def test_does_not_record_a_visit_when_profile_is_unavailable(self):
        self.cursor.fetchone.return_value = None

        self.assertIsNone(get_public_profile(3, 8))
        self.cursor.execute.assert_called_once()

    @patch("app.repositories.profile_repository.execute", return_value=[])
    def test_recent_visitors_are_deduplicated_and_respect_blocks(self, execute):
        get_recent_visitors(3)

        query, params = execute.call_args.args
        self.assertIn("DISTINCT ON (pv.viewer_id)", query)
        self.assertIn("FROM blocks", query)
        self.assertIn("photo.is_profile = TRUE", query)
        self.assertEqual(params, (3, 3, 3))

    @patch(
        "app.repositories.profile_repository.execute",
        return_value=[{"name": "travel", "usage_count": 12}],
    )
    def test_popular_tags_are_ordered_by_usage_and_limited(self, execute):
        from app.repositories.profile_repository import get_popular_tags

        result = get_popular_tags()

        self.assertEqual(result, [{"name": "travel", "usage_count": 12}])
        query, params = execute.call_args.args
        self.assertIn("usage_count DESC", query)
        self.assertIn("LIMIT %s", query)
        self.assertEqual(params, (12,))


if __name__ == "__main__":
    unittest.main()
