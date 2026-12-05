import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from app.services.notification_service import notify_user


class NotificationServiceTests(unittest.TestCase):
    @patch("app.services.notification_service.socketio.emit")
    @patch("app.services.notification_service.notification_repo.create_notification")
    def test_persists_then_emits_to_the_private_user_room(self, create, emit):
        created_at = datetime(2026, 12, 5, tzinfo=timezone.utc)
        create.return_value = {
            "id": 15,
            "user_id": 8,
            "type": "like",
            "from_user_id": 3,
            "entity_id": 3,
            "content": "Someone liked your profile.",
            "is_read": False,
            "created_at": created_at,
        }

        notification = notify_user(8, "like", 3, 3)

        create.assert_called_once_with(
            8, "like", 3, 3, "Someone liked your profile."
        )
        emit.assert_called_once()
        args, kwargs = emit.call_args
        self.assertEqual(args[0], "notification")
        self.assertEqual(kwargs["to"], "user:8")
        self.assertEqual(args[1]["created_at"], created_at.isoformat())
        self.assertEqual(notification["id"], 15)

    @patch("app.services.notification_service.notification_repo.create_notification")
    def test_rejects_unknown_notification_type(self, create):
        with self.assertRaises(ValueError):
            notify_user(8, "unexpected")
        create.assert_not_called()


if __name__ == "__main__":
    unittest.main()
