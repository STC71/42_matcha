BEGIN;

CREATE OR REPLACE FUNCTION recalculate_fame_rating(target_user_id INTEGER)
RETURNS VOID AS $$
    UPDATE users u
    SET fame_rating =
        CASE WHEN COALESCE(p.is_complete, FALSE) THEN 20 ELSE 0 END
        + LEAST(5, (
            SELECT COUNT(*) FROM photos photo WHERE photo.user_id = u.id
        )) * 2
        + LEAST(10, (
            SELECT COUNT(*) FROM user_tags ut WHERE ut.user_id = u.id
        ))
        + LEAST(10, (
            SELECT COUNT(*) FROM likes l WHERE l.to_user_id = u.id
        )) * 3
        + LEAST(20, (
            SELECT COUNT(DISTINCT pv.viewer_id)
            FROM profile_views pv
            WHERE pv.viewed_id = u.id
        ))
        + LEAST(5, (
            SELECT COUNT(*)
            FROM matches m
            WHERE m.user1_id = u.id OR m.user2_id = u.id
        )) * 2
    FROM profiles p
    WHERE p.user_id = u.id
      AND u.id = target_user_id;
$$ LANGUAGE SQL;

CREATE OR REPLACE FUNCTION refresh_fame_rating_from_activity()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_TABLE_NAME = 'profiles' THEN
        IF TG_OP = 'DELETE' THEN
            PERFORM recalculate_fame_rating(OLD.user_id);
            RETURN OLD;
        END IF;
        PERFORM recalculate_fame_rating(NEW.user_id);
        RETURN NEW;
    ELSIF TG_TABLE_NAME = 'photos' THEN
        IF TG_OP = 'DELETE' THEN
            PERFORM recalculate_fame_rating(OLD.user_id);
            RETURN OLD;
        END IF;
        PERFORM recalculate_fame_rating(NEW.user_id);
        RETURN NEW;
    ELSIF TG_TABLE_NAME = 'user_tags' THEN
        IF TG_OP = 'DELETE' THEN
            PERFORM recalculate_fame_rating(OLD.user_id);
            RETURN OLD;
        END IF;
        PERFORM recalculate_fame_rating(NEW.user_id);
        RETURN NEW;
    ELSIF TG_TABLE_NAME = 'likes' THEN
        IF TG_OP = 'DELETE' THEN
            PERFORM recalculate_fame_rating(OLD.to_user_id);
            RETURN OLD;
        END IF;
        PERFORM recalculate_fame_rating(NEW.to_user_id);
        RETURN NEW;
    ELSIF TG_TABLE_NAME = 'profile_views' THEN
        IF TG_OP = 'DELETE' THEN
            PERFORM recalculate_fame_rating(OLD.viewed_id);
            RETURN OLD;
        END IF;
        PERFORM recalculate_fame_rating(NEW.viewed_id);
        RETURN NEW;
    ELSIF TG_TABLE_NAME = 'matches' THEN
        IF TG_OP = 'DELETE' THEN
            PERFORM recalculate_fame_rating(OLD.user1_id);
            PERFORM recalculate_fame_rating(OLD.user2_id);
            RETURN OLD;
        END IF;
        PERFORM recalculate_fame_rating(NEW.user1_id);
        PERFORM recalculate_fame_rating(NEW.user2_id);
        RETURN NEW;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS fame_profiles_changed ON profiles;
CREATE TRIGGER fame_profiles_changed
    AFTER INSERT OR UPDATE OR DELETE ON profiles
    FOR EACH ROW EXECUTE FUNCTION refresh_fame_rating_from_activity();

DROP TRIGGER IF EXISTS fame_photos_changed ON photos;
CREATE TRIGGER fame_photos_changed
    AFTER INSERT OR DELETE ON photos
    FOR EACH ROW EXECUTE FUNCTION refresh_fame_rating_from_activity();

DROP TRIGGER IF EXISTS fame_user_tags_changed ON user_tags;
CREATE TRIGGER fame_user_tags_changed
    AFTER INSERT OR DELETE ON user_tags
    FOR EACH ROW EXECUTE FUNCTION refresh_fame_rating_from_activity();

DROP TRIGGER IF EXISTS fame_likes_changed ON likes;
CREATE TRIGGER fame_likes_changed
    AFTER INSERT OR DELETE ON likes
    FOR EACH ROW EXECUTE FUNCTION refresh_fame_rating_from_activity();

DROP TRIGGER IF EXISTS fame_profile_views_changed ON profile_views;
CREATE TRIGGER fame_profile_views_changed
    AFTER INSERT OR DELETE ON profile_views
    FOR EACH ROW EXECUTE FUNCTION refresh_fame_rating_from_activity();

DROP TRIGGER IF EXISTS fame_matches_changed ON matches;
CREATE TRIGGER fame_matches_changed
    AFTER INSERT OR DELETE ON matches
    FOR EACH ROW EXECUTE FUNCTION refresh_fame_rating_from_activity();

DO $$
DECLARE
    target RECORD;
BEGIN
    FOR target IN SELECT id FROM users LOOP
        PERFORM recalculate_fame_rating(target.id);
    END LOOP;
END;
$$;

COMMIT;
