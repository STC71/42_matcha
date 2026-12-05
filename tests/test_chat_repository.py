import unittest
from unittest.mock import MagicMock, patch

from app.repositories.chat_repository import get_conversations


class ChatRepositoryTests(unittest.TestCase):
    @patch("app.repositories.chat_repository.get_db")
    def test_inbox_query_scopes_matches_and_block_filters(self, get_db):
        cursor = MagicMock()
        connection = MagicMock()
        connection.cursor.return_value.__enter__.return_value = cursor
        context = MagicMock()
        context.__enter__.return_value = connection
        context.__exit__.return_value = False
        get_db.return_value = context
        cursor.fetchall.return_value = []

        self.assertEqual(get_conversations(7), [])

        query, params = cursor.execute.call_args_list[1].args
        self.assertIn("WHERE (m.user1_id = %s OR m.user2_id = %s)", query)
        self.assertIn("FROM blocks", query)
        self.assertEqual(params, (7, 7, 7, 7, 7, 7))


if __name__ == "__main__":
    unittest.main()
