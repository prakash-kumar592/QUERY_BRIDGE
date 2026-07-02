-- Migration 004: Per-user database access control
-- Each regular user can only see/query the databases explicitly granted to them.
-- Admins bypass this table and always see all databases.

CREATE TABLE IF NOT EXISTS qb_user_database_access (
    user_id     INTEGER NOT NULL REFERENCES qb_users(id)    ON DELETE CASCADE,
    database_id INTEGER NOT NULL REFERENCES qb_databases(id) ON DELETE CASCADE,
    granted_at  TIMESTAMPTZ DEFAULT NOW(),
    granted_by  INTEGER REFERENCES qb_users(id),
    PRIMARY KEY (user_id, database_id)
);
