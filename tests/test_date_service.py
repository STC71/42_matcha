import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from zoneinfo import ZoneInfo

from flask import Flask

from app.services.date_service import DateError, _parse_scheduled_at, propose_date


class DateServiceTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config["APP_TIMEZONE"] = "Europe/Madrid"
        self.context = self.app.app_context()
        self.context.push()
        self.addCleanup(self.context.pop)

    def test_parses_a_future_local_datetime_as_utc(self):
        future = datetime.now(ZoneInfo("Europe/Madrid")) + timedelta(days=2)

        parsed = _parse_scheduled_at(future.strftime("%Y-%m-%dT%H:%M"))

        self.assertEqual(parsed.tzinfo, timezone.utc)
        self.assertGreater(parsed, datetime.now(timezone.utc))

    def test_rejects_nonexistent_local_time_during_dst_transition(self):
        with self.assertRaises(DateError):
            _parse_scheduled_at("2026-03-29T02:30")

    @patch("app.services.date_service.notify_user")
    @patch("app.services.date_service.date_repo.create_proposal")
    def test_validates_and_sends_a_date_proposal(self, create, notify):
        scheduled_at = datetime.now(timezone.utc) + timedelta(days=2)
        create.return_value = {
            "id": 31,
            "recipient_id": 9,
            "title": "Coffee",
            "scheduled_at": scheduled_at,
        }
        local_time = scheduled_at.astimezone(ZoneInfo("Europe/Madrid"))

        proposal = propose_date(4, 17, {
            "title": "  Coffee  ",
            "description": "  Meet at the market ",
            "location": "  Centro ",
            "scheduled_at": local_time.strftime("%Y-%m-%dT%H:%M"),
        })

        self.assertEqual(proposal["id"], 31)
        create.assert_called_once()
        args = create.call_args.args
        self.assertEqual(args[:5], (4, 17, "Coffee", "Meet at the market", "Centro"))
        self.assertEqual(args[5].tzinfo, timezone.utc)
        notify.assert_called_once_with(
            9,
            "system",
            4,
            31,
            "New date proposal: Coffee",
        )

    @patch("app.services.date_service.date_repo.create_proposal")
    def test_rejects_invalid_title_and_past_datetime_before_persistence(self, create):
        with self.assertRaises(DateError):
            propose_date(4, 17, {
                "title": " ",
                "scheduled_at": "2027-01-01T10:00",
            })

        past = datetime.now(ZoneInfo("Europe/Madrid")) - timedelta(days=1)
        with self.assertRaises(DateError):
            propose_date(4, 17, {
                "title": "Coffee",
                "scheduled_at": past.strftime("%Y-%m-%dT%H:%M"),
            })
        create.assert_not_called()


if __name__ == "__main__":
    unittest.main()
