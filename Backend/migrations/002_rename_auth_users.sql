-- Migration 002: Migrate auth_users → qb_users
-- If the old auth_users table exists (from the original app), copy any
-- existing accounts into qb_users and drop the old table.
-- Safe to re-run: the DO block checks for existence before acting.

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.tables
        WHERE table_schema = 'public' AND table_name = 'auth_users'
    ) THEN
        -- Copy any existing users into qb_users (role defaults to 'user')
        INSERT INTO qb_users (id, name, email, password_hash, role, created_at)
        SELECT id, name, email, password_hash, 'user', created_at
        FROM auth_users
        ON CONFLICT (email) DO NOTHING;

        -- Keep the serial sequence in sync
        PERFORM setval(
            'qb_users_id_seq',
            GREATEST(COALESCE((SELECT MAX(id) FROM qb_users), 1), 1),
            true
        );

        DROP TABLE auth_users;
        RAISE NOTICE 'auth_users migrated to qb_users and dropped.';
    ELSE
        RAISE NOTICE 'auth_users does not exist — nothing to migrate.';
    END IF;
END
$$;
