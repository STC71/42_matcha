import unittest
from unittest.mock import call, patch

from app.services.matching_service import (
    MatchingError,
    SearchValidationError,
    like_user,
    parse_search_filters,
    unlike_user,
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


class LikeFlowTests(unittest.TestCase):
    @patch("app.services.matching_service.notify_user")
    @patch("app.services.matching_service.suggestions_repo.send_like")
    def test_notifies_recipient_when_like_is_not_mutual(self, send_like, notify):
        send_like.return_value = {"status": "sent", "matched": False}

        self.assertFalse(like_user(2, 9))

        notify.assert_called_once_with(9, "like", 2, 2)

    @patch("app.services.matching_service.notify_user")
    @patch("app.services.matching_service.suggestions_repo.send_like")
    def test_notifies_both_users_when_like_creates_match(self, send_like, notify):
        send_like.return_value = {"status": "sent", "matched": True}

        self.assertTrue(like_user(2, 9))

        self.assertEqual(
            notify.call_args_list,
            [
                call(2, "match", 9, 9),
                call(9, "match", 2, 2),
            ],
        )

    @patch("app.services.matching_service.notify_user")
    @patch("app.services.matching_service.suggestions_repo.send_unlike")
    def test_unlike_removes_like_and_notifies_the_other_user(self, send_unlike, notify):
        send_unlike.return_value = {"status": "removed"}

        unlike_user(2, 9)

        notify.assert_called_once_with(9, "unlike", 2, 2)

    @patch("app.services.matching_service.suggestions_repo.send_unlike")
    def test_unlike_without_existing_like_is_rejected(self, send_unlike):
        send_unlike.return_value = {"status": "not_liked"}

        with self.assertRaises(MatchingError):
            unlike_user(2, 9)


if __name__ == "__main__":
    unittest.main()
