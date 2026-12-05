import unittest
from unittest.mock import patch

from app.services.social_service import SocialError, block_user, report_user, unblock_user


class SocialServiceTests(unittest.TestCase):
    @patch("app.services.social_service.social_repo.block_user")
    def test_refuses_to_block_self(self, repository):
        with self.assertRaises(SocialError):
            block_user(4, 4)
        repository.assert_not_called()

    @patch("app.services.social_service.social_repo.block_user", return_value=False)
    def test_rejects_duplicate_or_unavailable_block(self, _repository):
        with self.assertRaises(SocialError):
            block_user(4, 9)

    @patch("app.services.social_service.social_repo.report_user")
    def test_validates_and_normalizes_report_reason(self, repository):
        with self.assertRaises(SocialError):
            report_user(4, 9, "  ")
        with self.assertRaises(SocialError):
            report_user(4, 9, "x" * 501)

        report_user(4, 9, "  suspicious profile  ")
        repository.assert_called_once_with(4, 9, "suspicious profile")

    @patch("app.services.social_service.social_repo.unblock_user", return_value=False)
    def test_rejects_unblock_for_account_not_in_list(self, _repository):
        with self.assertRaises(SocialError):
            unblock_user(4, 9)


if __name__ == "__main__":
    unittest.main()
