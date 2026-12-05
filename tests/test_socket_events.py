import unittest
from unittest.mock import patch

from app import create_app
from app.extensions import socketio
from app import socket_events


class SocketEventTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app("testing")

    def test_anonymous_socket_connections_are_rejected(self):
        flask_client = self.app.test_client()

        client = socketio.test_client(self.app, flask_test_client=flask_client)

        self.assertFalse(client.is_connected())

    def test_notifications_are_delivered_only_to_the_recipient_room(self):
        first_http = self.app.test_client()
        second_http = self.app.test_client()
        with first_http.session_transaction() as session:
            session["user_id"] = 7
        with second_http.session_transaction() as session:
            session["user_id"] = 9

        with (
            patch.object(socket_events.user_repo, "update_last_seen"),
            patch.object(socket_events.user_repo, "set_offline"),
        ):
            first = socketio.test_client(self.app, flask_test_client=first_http)
            second = socketio.test_client(self.app, flask_test_client=second_http)
            with patch("app.socket_events.can_join_conversation", return_value=False):
                first.emit("join_conversation", {"conversation_id": 44})
            socketio.emit("notification", {"id": 13}, to="user:7")

            first_events = first.get_received()
            second_events = second.get_received()
            first.disconnect()
            second.disconnect()

        self.assertIn("notification", [event["name"] for event in first_events])
        errors = [event for event in first_events if event["name"] == "chat_error"]
        self.assertEqual(len(errors), 1)
        self.assertNotIn("notification", [event["name"] for event in second_events])

    def test_webrtc_signals_are_relayed_only_to_an_authorized_peer(self):
        first_http = self.app.test_client()
        second_http = self.app.test_client()
        with first_http.session_transaction() as session:
            session["user_id"] = 7
        with second_http.session_transaction() as session:
            session["user_id"] = 9

        with (
            patch.object(socket_events.user_repo, "update_last_seen"),
            patch.object(socket_events.user_repo, "set_offline"),
            patch("app.socket_events.get_conversation_peer", return_value=9),
        ):
            first = socketio.test_client(self.app, flask_test_client=first_http)
            second = socketio.test_client(self.app, flask_test_client=second_http)
            first.emit("webrtc_signal", {
                "conversation_id": 44,
                "kind": "offer",
                "payload": {
                    "type": "offer",
                    "sdp": "valid-offer",
                    "media": "video",
                },
            })

            first_events = first.get_received()
            second_events = second.get_received()
            first.disconnect()
            second.disconnect()

        self.assertNotIn("webrtc_signal", [event["name"] for event in first_events])
        relayed = [
            event["args"][0]
            for event in second_events
            if event["name"] == "webrtc_signal"
        ]
        self.assertEqual(len(relayed), 1)
        self.assertEqual(relayed[0]["from_user_id"], 7)
        self.assertEqual(relayed[0]["payload"]["media"], "video")

    def test_webrtc_rejects_unauthorized_or_oversized_signals(self):
        flask_client = self.app.test_client()
        with flask_client.session_transaction() as session:
            session["user_id"] = 7

        with (
            patch.object(socket_events.user_repo, "update_last_seen"),
            patch.object(socket_events.user_repo, "set_offline"),
            patch("app.socket_events.get_conversation_peer", return_value=None),
        ):
            client = socketio.test_client(self.app, flask_test_client=flask_client)
            client.emit("webrtc_signal", {
                "conversation_id": 44,
                "kind": "offer",
                "payload": {"type": "offer", "sdp": "sdp", "media": "audio"},
            })
            client.emit("webrtc_signal", {
                "conversation_id": 44,
                "kind": "offer",
                "payload": {
                    "type": "offer",
                    "sdp": "x" * (socket_events.MAX_SDP_LENGTH + 1),
                    "media": "audio",
                },
            })
            events = client.get_received()
            client.disconnect()

        errors = [event for event in events if event["name"] == "webrtc_error"]
        self.assertEqual(len(errors), 2)


if __name__ == "__main__":
    unittest.main()
