"""
Creates a fresh, non-pooled psycopg2 connection to a target database
whose credentials are stored (encrypted) in qb_databases.

This is kept separate from db.py's pool, which is dedicated to the
metadata database (qb_* tables, auth, history).
"""
import psycopg2
from crypto_utils import decrypt_password


def get_target_connection(database_row: dict) -> psycopg2.extensions.connection:
    """
    database_row should be a dict with keys:
        db_host, db_port, db_name, db_user, db_password_enc, db_sslmode
    Returns an open psycopg2 connection. Caller must close() it when done.
    """
    plain_password = decrypt_password(database_row["db_password_enc"])
    conn = psycopg2.connect(
        host=database_row["db_host"],
        port=int(database_row["db_port"]),
        dbname=database_row["db_name"],
        user=database_row["db_user"],
        password=plain_password,
        sslmode=database_row.get("db_sslmode", "disable"),
        connect_timeout=10,
    )
    conn.autocommit = True
    return conn
