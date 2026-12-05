import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from app import create_app
from app.services.chat_service import ChatError


class NotificationRoutesTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app("testing")
        self.app.config["WTF_CSRF_ENABLED"] = False
        self.client = self.app.test_client()
        with self.client.session_transaction() as user_session:
            user_session["user_id"] = 7

    @patch("app.routes.notifications.notification_service.mark_read")
    @patch("app.routes.notifications.get_conversation")
    @patch("app.routes.notifications.notification_service.get_notification")
    def test_open_message_marks_notification_read_and_redirects_to_conversation(
        self, get_notification, get_conversation, mark_read
    ):
        get_notification.return_value = {
            "id": 4,
            "type": "message",
            "entity_id": 42,
        }

        response = self.client.post("/notifications/4/open-message")

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/chat/42")
        get_conversation.assert_called_once_with(7, 42)
        mark_read.assert_called_once_with(7, 4)

    @patch("app.routes.notifications.get_conversation")
    @patch("app.routes.notifications.notification_service.get_notification")
    def test_open_message_rejects_notifications_of_another_type(
        self, get_notification, get_conversation
    ):
        get_notification.return_value = {
            "id": 4,
            "type": "like",
            "entity_id": 42,
        }

        response = self.client.post("/notifications/4/open-message")

        self.assertEqual(response.status_code, 404)
        get_conversation.assert_not_called()

    @patch("app.routes.notifications.notification_service.mark_read")
    @patch("app.routes.notifications.get_conversation", side_effect=ChatError("Unavailable"))
    @patch("app.routes.notifications.notification_service.get_notification")
    def test_open_message_does_not_mark_an_unavailable_conversation_read(
        self, get_notification, _get_conversation, mark_read
    ):
        get_notification.return_value = {
            "id": 4,
            "type": "message",
            "entity_id": 42,
        }

        response = self.client.post("/notifications/4/open-message")

        self.assertEqual(response.status_code, 404)
        mark_read.assert_not_called()

    @patch("app.routes.notifications.notification_service.get_notifications")
    def test_message_notification_has_a_direct_conversation_action(
        self, get_notifications
    ):
        with self.client.session_transaction() as user_session:
            user_session["language"] = "es"
        get_notifications.return_value = [{
            "id": 4,
            "type": "message",
            "entity_id": 42,
            "content": "You have a new message.",
            "is_read": False,
            "created_at": datetime(2026, 12, 5, tzinfo=timezone.utc),
            "from_username": "lucia",
            "from_first_name": "Lucía",
        }]

        response = self.client.get("/notifications/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Abrir mensaje".encode(), response.data)
        self.assertIn(b"/notifications/4/open-message", response.data)
        self.assertIn("Tienes un mensaje nuevo.".encode(), response.data)


if __name__ == "__main__":
    unittest.main()
