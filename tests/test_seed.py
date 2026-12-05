import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from scripts.seed import (
    PROFILE_COUNT,
    REFERENCE_DATE,
    _write_profile_avatar,
    build_seed_records,
)


def age_on_reference_date(birth_date):
    years = REFERENCE_DATE.year - birth_date.year
    before_birthday = (REFERENCE_DATE.month, REFERENCE_DATE.day) < (
        birth_date.month, birth_date.day
    )
    return years - before_birthday


class SeedRecordsTests(unittest.TestCase):
    def test_builds_500_distinct_complete_adult_profiles(self):
        records = build_seed_records()

        self.assertEqual(len(records), PROFILE_COUNT)
        self.assertEqual(len({record["username"] for record in records}), PROFILE_COUNT)
        self.assertEqual(len({record["email"] for record in records}), PROFILE_COUNT)
        self.assertTrue(all(record["biography"] for record in records))
        tag_counts = {len(record["tags"]) for record in records}
        self.assertTrue(all(2 <= count <= 10 for count in tag_counts))
        self.assertGreater(len(tag_counts), 1)
        self.assertTrue(all(record["latitude"] is not None for record in records))
        self.assertTrue(all(record["longitude"] is not None for record in records))
        self.assertTrue(all(
            age_on_reference_date(record["birth_date"]) >= 18
            for record in records
        ))

    def test_seed_records_are_reproducible(self):
        self.assertEqual(build_seed_records(), build_seed_records())

    def test_seed_avatar_is_a_valid_png(self):
        record = build_seed_records()[0]
        with TemporaryDirectory() as directory:
            path = Path(directory) / "avatar.png"
            _write_profile_avatar(path, 1, record)

            with Image.open(path) as image:
                self.assertEqual(image.format, "PNG")
                self.assertEqual(image.size, (480, 600))


if __name__ == "__main__":
    unittest.main()
