BEGIN;

ALTER TABLE profiles
    ADD COLUMN IF NOT EXISTS show_on_map BOOLEAN NOT NULL DEFAULT FALSE;

CREATE INDEX IF NOT EXISTS idx_profiles_map_share
    ON profiles(show_on_map)
    WHERE show_on_map = TRUE AND latitude IS NOT NULL AND longitude IS NOT NULL;

COMMIT;
