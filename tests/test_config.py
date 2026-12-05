import os
import unittest
from unittest.mock import patch

from app.config import _load_rtc_ice_servers


class RTCIceConfigTests(unittest.TestCase):
    def test_reads_a_valid_ice_server_list(self):
        raw = '[{"urls":["stun:stun.example.test:3478"]}]'
        with patch.dict(os.environ, {"RTC_ICE_SERVERS": raw}):
            self.assertEqual(
                _load_rtc_ice_servers(),
                [{"urls": ["stun:stun.example.test:3478"]}],
            )

    def test_rejects_malformed_ice_server_configuration(self):
        for raw in ("not-json", "{}", '[{"urls": []}]', '[{"urls": 7}]'):
            with self.subTest(raw=raw), patch.dict(
                os.environ, {"RTC_ICE_SERVERS": raw}
            ), self.assertRaises(ValueError):
                _load_rtc_ice_servers()


if __name__ == "__main__":
    unittest.main()
