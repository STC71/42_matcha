import unittest
from datetime import date
from unittest.mock import patch

from app.services.profile_service import ProfileError, update_my_profile
from app.services.auth_service import AuthError, update_account_details


class ProfileUpdateTests(unittest.TestCase):
    def setUp(self):
        self.photos = patch(
            "app.services.profile_service.profile_repo.get_photos",
            return_value=[{"is_profile": True}],
        )
        self.update = patch("app.services.profile_service.profile_repo.update_profile")
        self.set_tags = patch("app.services.profile_service.profile_repo.set_user_tags")
        self.photos.start()
        self.update_mock = self.update.start()
        self.set_tags_mock = self.set_tags.start()
        self.addCleanup(self.photos.stop)
        self.addCleanup(self.update.stop)
        self.addCleanup(self.set_tags.stop)

    def profile_form(self, **overrides):
        form = {
            "gender": "female",
            "sexual_orientation": "bisexual",
            "biography": "I enjoy hiking and good coffee.",
            "birth_date": "",
            "city": "Málaga",
            "neighborhood": "Centro",
            "latitude": "",
            "longitude": "",
            "location_source": "manual",
        }
        form.update(overrides)
        return form

    def test_manual_location_clears_gps_coordinates(self):
        complete = update_my_profile(
            7, self.profile_form(), ["#Hiking", "hiking", "cinema"]
        )

        self.assertTrue(complete)
        saved = self.update_mock.call_args.args[1]
        self.assertIsNone(saved["latitude"])
        self.assertIsNone(saved["longitude"])
        self.assertEqual(saved["location_source"], "manual")
        self.assertFalse(saved["show_on_map"])
        self.assertEqual(self.set_tags_mock.call_args.args[1], ["hiking", "cinema"])

    def test_valid_gps_location_is_saved(self):
        update_my_profile(
            7,
            self.profile_form(
                location_source="gps",
                latitude="36.721300",
                longitude="-4.421400",
                show_on_map="on",
            ),
            [],
        )

        saved = self.update_mock.call_args.args[1]
        self.assertEqual(saved["latitude"], 36.7213)
        self.assertEqual(saved["longitude"], -4.4214)
        self.assertTrue(saved["show_on_map"])

    def test_map_sharing_requires_gps_consent(self):
        with self.assertRaises(ProfileError):
            update_my_profile(
                7,
                self.profile_form(show_on_map="on"),
                [],
            )

        self.update_mock.assert_not_called()

    def test_invalid_gps_coordinates_are_rejected(self):
        with self.assertRaises(ProfileError):
            update_my_profile(
                7,
                self.profile_form(
                    location_source="gps", latitude="91", longitude="0"
                ),
                [],
            )

        self.update_mock.assert_not_called()

    def test_underage_birth_date_is_rejected(self):
        underage_birth_date = date.today().replace(
            year=date.today().year - 17
        ).isoformat()
        with self.assertRaises(ProfileError):
            update_my_profile(
                7, self.profile_form(birth_date=underage_birth_date), []
            )


class AccountUpdateTests(unittest.TestCase):
    @patch("app.services.auth_service.user_repo.update_account_details")
    @patch("app.services.auth_service.user_repo.find_by_email", return_value=None)
    def test_normalizes_and_updates_account_details(self, _find_email, update):
        update.return_value = {
            "email": "new@example.com",
            "first_name": "Ada",
            "last_name": "Lovelace",
        }

        result = update_account_details(4, {
            "email": " New@Example.com ",
            "first_name": " Ada ",
            "last_name": " Lovelace ",
        })

        self.assertEqual(result["email"], "new@example.com")
        update.assert_called_once_with(4, "new@example.com", "Ada", "Lovelace")

    @patch(
        "app.services.auth_service.user_repo.find_by_email",
        return_value={"id": 9},
    )
    @patch("app.services.auth_service.user_repo.update_account_details")
    def test_rejects_an_email_owned_by_another_user(self, update, _find_email):
        with self.assertRaises(AuthError):
            update_account_details(4, {
                "email": "taken@example.com",
                "first_name": "Ada",
                "last_name": "Lovelace",
            })

        update.assert_not_called()


if __name__ == "__main__":
    unittest.main()
