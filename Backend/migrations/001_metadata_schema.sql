-- Migration 001: QueryBridge Pro metadata tables
-- These 6 tables are the "control panel" that makes QueryBridge multi-database.
-- Safe to re-run: all statements use CREATE TABLE IF NOT EXISTS.

-- User accounts with roles (admin vs regular user)
CREATE TABLE IF NOT EXISTS qb_users (
    id            SERIAL PRIMARY KEY,
    name          VARCHAR(120) NOT NULL,
    email         VARCHAR(200) UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role          VARCHAR(10)  NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
    is_active     BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- Target databases that an admin has connected
CREATE TABLE IF NOT EXISTS qb_databases (
    id              SERIAL PRIMARY KEY,
    display_name    VARCHAR(120) NOT NULL,
    db_host         VARCHAR(255) NOT NULL,
    db_port         INTEGER      NOT NULL DEFAULT 5432,
    db_name         VARCHAR(120) NOT NULL,
    db_user         VARCHAR(120) NOT NULL,
    db_password_enc TEXT         NOT NULL,
    db_sslmode      VARCHAR(20)  NOT NULL DEFAULT 'disable',
    created_by      INTEGER      NOT NULL REFERENCES qb_users(id),
    is_active       BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- Keywords and description for each table inside a connected database
CREATE TABLE IF NOT EXISTS qb_table_keywords (
    id          SERIAL PRIMARY KEY,
    database_id INTEGER NOT NULL REFERENCES qb_databases(id) ON DELETE CASCADE,
    table_name  VARCHAR(120) NOT NULL,
    description TEXT,
    keywords    TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (database_id, table_name)
);

-- Human-readable descriptions for individual columns
CREATE TABLE IF NOT EXISTS qb_column_annotations (
    id          SERIAL PRIMARY KEY,
    database_id INTEGER      NOT NULL REFERENCES qb_databases(id) ON DELETE CASCADE,
    table_name  VARCHAR(120) NOT NULL,
    column_name VARCHAR(120) NOT NULL,
    annotation  TEXT,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    UNIQUE (database_id, table_name, column_name)
);

-- Business rules + curated example Q&A pairs per database (fed to the AI)
CREATE TABLE IF NOT EXISTS qb_db_profiles (
    id              SERIAL PRIMARY KEY,
    database_id     INTEGER NOT NULL UNIQUE REFERENCES qb_databases(id) ON DELETE CASCADE,
    business_rules  TEXT,
    custom_examples JSONB   NOT NULL DEFAULT '[]',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Every question asked, the SQL generated, whether the user edited it, and the result
CREATE TABLE IF NOT EXISTS qb_query_history (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER  NOT NULL REFERENCES qb_users(id),
    database_id     INTEGER  NOT NULL REFERENCES qb_databases(id),
    question        TEXT     NOT NULL,
    generated_sql   TEXT     NOT NULL,
    was_edited      BOOLEAN  NOT NULL DEFAULT FALSE,
    row_count       INTEGER,
    latency_ms      INTEGER,
    rating          SMALLINT CHECK (rating IN (-1, 0, 1)),
    error_message   TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
