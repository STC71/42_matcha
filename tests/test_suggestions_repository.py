import unittest
from unittest.mock import patch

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


if __name__ == "__main__":
    unittest.main()
