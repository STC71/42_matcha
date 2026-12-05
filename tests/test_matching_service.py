import unittest

from app.services.matching_service import (
    SearchValidationError,
    parse_search_filters,
)


class SearchFilterTests(unittest.TestCase):
    def test_parses_valid_filters_and_normalizes_tags(self):
        filters = parse_search_filters({
            "min_age": "25",
            "max_age": "40",
            "min_fame": "10",
            "max_fame": "90",
            "location": "Málaga",
            "tags": "#Hiking, cinema, hiking",
            "sort": "tags_desc",
            "page": "2",
        })

        self.assertEqual(filters["min_age"], 25)
        self.assertEqual(filters["max_age"], 40)
        self.assertEqual(filters["min_fame"], 10)
        self.assertEqual(filters["max_fame"], 90)
        self.assertEqual(filters["location"], "Málaga")
        self.assertEqual(filters["tags"], ["hiking", "cinema"])
        self.assertEqual(filters["sort"], "tags_desc")
        self.assertEqual(filters["page"], 2)

    def test_rejects_reversed_ranges_and_invalid_sort(self):
        with self.assertRaises(SearchValidationError):
            parse_search_filters({"min_age": "40", "max_age": "20"})
        with self.assertRaises(SearchValidationError):
            parse_search_filters({"sort": "fame_rating; DROP TABLE users"})

    def test_rejects_out_of_range_numeric_inputs(self):
        with self.assertRaises(SearchValidationError):
            parse_search_filters({"min_age": "17"})
        with self.assertRaises(SearchValidationError):
            parse_search_filters({"max_fame": "101"})


if __name__ == "__main__":
    unittest.main()
