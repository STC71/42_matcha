import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from app.services.chat_service import ChatError, send_message


class ChatServiceTests(unittest.TestCase):
    @patch("app.services.chat_service.socketio.emit")
    @patch("app.services.chat_service.notify_user")
    @patch("app.services.chat_service.chat_repo.send_message")
    def test_sends_trimmed_message_to_conversation_and_notifies_recipient(
        self, send, notify, emit
    ):
        created_at = datetime(2026, 12, 5, 9, 0, tzinfo=timezone.utc)
        send.return_value = {
            "id": 31,
            "conversation_id": 12,
            "sender_id": 4,
            "recipient_id": 9,
            "content": "Hello",
            "created_at": created_at,
        }

        message = send_message(4, 12, "  Hello  ")

        send.assert_called_once_with(4, 12, "Hello")
        notify.assert_called_once_with(9, "message", 4, 12)
        emit.assert_called_once()
        args, kwargs = emit.call_args
        self.assertEqual(args[0], "chat_message")
        self.assertEqual(kwargs["to"], "conversation:12")
        self.assertEqual(args[1]["created_at"], created_at.isoformat())
        self.assertEqual(message["id"], 31)

    @patch("app.services.chat_service.chat_repo.send_message")
    def test_rejects_empty_or_non_text_content(self, send):
        for content in ("  ", None, 42):
            with self.subTest(content=content):
                with self.assertRaises(ChatError):
                    send_message(4, 12, content)
        send.assert_not_called()

    @patch("app.services.chat_service.chat_repo.send_message")
    def test_rejects_messages_over_the_limit(self, send):
        with self.assertRaises(ChatError):
            send_message(4, 12, "x" * 2001)
        send.assert_not_called()

    @patch("app.services.chat_service.chat_repo.send_message")
    def test_rejects_unavailable_conversations(self, send):
        send.return_value = {"status": "unavailable"}
        with self.assertRaises(ChatError):
            send_message(4, 12, "Hello")


if __name__ == "__main__":
    unittest.main()
