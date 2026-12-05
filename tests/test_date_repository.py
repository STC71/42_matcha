import unittest
from unittest.mock import patch

from app.repositories.date_repository import get_match, get_upcoming_dates


class DateRepositoryTests(unittest.TestCase):
    @patch("app.repositories.date_repository.execute", return_value=None)
    def test_match_lookup_checks_membership_and_blocks(self, execute):
        get_match(7, 12)

        query, params = execute.call_args.args
        self.assertIn("m.user1_id = %s OR m.user2_id = %s", query)
        self.assertIn("FROM blocks", query)
        self.assertEqual(params, (7, 12, 7, 7, 7, 7))

    @patch("app.repositories.date_repository.execute", return_value=[])
    def test_upcoming_dates_only_include_active_proposals_and_matches(self, execute):
        get_upcoming_dates(7)

        query, params = execute.call_args.args
        self.assertIn("d.status IN ('proposed', 'accepted')", query)
        self.assertIn("d.scheduled_at > NOW()", query)
        self.assertIn("FROM blocks", query)
        self.assertEqual(params, (7, 7, 7, 7, 7))


if __name__ == "__main__":
    unittest.main()
