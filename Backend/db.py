"""
QueryBridge – Database Layer
Handles PostgreSQL connections via psycopg2 and exposes helpers for
fetching live schema metadata from the NeonDB instance.
"""

import glob
import logging
import os
from contextlib import contextmanager
from typing import Iterator

import psycopg2
import psycopg2.extras
from psycopg2 import pool

from config import Config

logger = logging.getLogger(__name__)

_pool: pool.SimpleConnectionPool | None = None


def _get_pool() -> pool.SimpleConnectionPool:
    """Return (and lazily create) the shared connection pool."""
    global _pool
    if _pool is None or _pool.closed:
        _pool = psycopg2.pool.SimpleConnectionPool(
            minconn=Config.PG_MIN_CONN,
            maxconn=Config.PG_MAX_CONN,
            host=Config.PG_HOST,
            port=Config.PG_PORT,
            dbname=Config.PG_DATABASE,
            user=Config.PG_USER,
            password=Config.PG_PASSWORD,
            sslmode=Config.PG_SSLMODE,
        )
        logger.info(
            "PostgreSQL pool created  →  %s:%s/%s",
            Config.PG_HOST,
            Config.PG_PORT,
            Config.PG_DATABASE,
        )
    return _pool


def get_db_connection() -> psycopg2.extensions.connection:
    """
    Borrow a connection from the pool.
    Caller MUST call close_db_connection(conn) when finished
    (typically in a finally block).
    """
    conn = _get_pool().getconn()
    conn.autocommit = True          
    return conn


def close_db_connection(conn: psycopg2.extensions.connection) -> None:
    """Return a borrowed connection back to the pool."""
    _get_pool().putconn(conn)


@contextmanager
def db_connection() -> Iterator[psycopg2.extensions.connection]:
    """
    Context manager for a pooled connection.
    Ensures every borrowed connection is returned to the pool.
    """
    conn = get_db_connection()
    try:
        yield conn
    finally:
        close_db_connection(conn)



def fetch_schema_info(conn: psycopg2.extensions.connection, schemas=None) -> list[dict]:
    """
    Return metadata for every user table in the given schemas.

    schemas=None  → auto-discover all non-system schemas (use for target DBs
                    with multiple schemas like nach_apbs public + register).
    schemas=[...] → query only these schemas (pass ['public'] to limit scope).

    Tables in schemas other than 'public' are returned with a schema-qualified
    name, e.g. 'register.dept_master', so the LLM prompt and any generated SQL
    reference them correctly without relying on search_path.
    qb_* tables are always filtered from the 'public' schema.
    """
    tables = []

    if schemas is None:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT schema_name
                FROM information_schema.schemata
                WHERE schema_name NOT IN ('pg_catalog', 'information_schema', 'pg_toast')
                  AND schema_name NOT LIKE 'pg_%'
                ORDER BY schema_name;
            """)
            schemas = [row[0] for row in cur.fetchall()]

    for schema in schemas:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = %s
                  AND table_type   = 'BASE TABLE'
                ORDER BY table_name;
            """, (schema,))
            table_names = [row[0] for row in cur.fetchall()]
            if schema == 'public':
                table_names = [t for t in table_names if not t.startswith('qb_')]

        for table in table_names:
            # Schema-qualify the name for non-public schemas
            qualified = table if schema == 'public' else f"{schema}.{table}"

            with conn.cursor() as cur:
                cur.execute(
                    """SELECT reltuples::bigint
                       FROM pg_class c
                       JOIN pg_namespace n ON c.relnamespace = n.oid
                       WHERE c.relname = %s AND n.nspname = %s""",
                    (table, schema),
                )
                row = cur.fetchone()
                count = int(row[0]) if row else 0

            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute("""
                    SELECT
                        c.column_name,
                        CASE
                            WHEN pk.column_name IS NOT NULL THEN c.column_name || ' (PK)'
                            WHEN fk.column_name IS NOT NULL THEN c.column_name || ' (FK)'
                            ELSE c.column_name
                        END AS annotated
                    FROM information_schema.columns c

                    LEFT JOIN (
                        SELECT kcu.column_name
                        FROM information_schema.table_constraints tc
                        JOIN information_schema.key_column_usage kcu
                             ON tc.constraint_name = kcu.constraint_name
                            AND tc.table_schema    = kcu.table_schema
                        WHERE tc.constraint_type = 'PRIMARY KEY'
                          AND tc.table_name   = %s
                          AND tc.table_schema = %s
                    ) pk ON c.column_name = pk.column_name

                    LEFT JOIN (
                        SELECT kcu.column_name
                        FROM information_schema.table_constraints tc
                        JOIN information_schema.key_column_usage kcu
                             ON tc.constraint_name = kcu.constraint_name
                            AND tc.table_schema    = kcu.table_schema
                        WHERE tc.constraint_type = 'FOREIGN KEY'
                          AND tc.table_name   = %s
                          AND tc.table_schema = %s
                    ) fk ON c.column_name = fk.column_name

                    WHERE c.table_name   = %s
                      AND c.table_schema = %s
                    ORDER BY c.ordinal_position;
                """, (table, schema, table, schema, table, schema))
                columns = [row["annotated"] for row in cur.fetchall()]

            tables.append({"name": qualified, "count": count, "columns": columns})

    return tables


def init_metadata_schema() -> None:
    """Run every *.sql file in Backend/migrations/ in filename order."""
    migrations_dir = os.path.join(os.path.dirname(__file__), "migrations")
    if not os.path.isdir(migrations_dir):
        logger.warning("migrations/ directory not found — skipping schema init")
        return

    sql_files = sorted(glob.glob(os.path.join(migrations_dir, "*.sql")))
    with db_connection() as conn:
        for filepath in sql_files:
            filename = os.path.basename(filepath)
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    sql = f.read()
                with conn.cursor() as cur:
                    cur.execute(sql)
                logger.info("Migration applied: %s", filename)
            except Exception as exc:
                logger.warning("Migration %s failed: %s", filename, exc)



