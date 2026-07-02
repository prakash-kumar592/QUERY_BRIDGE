"""
One-time script to create the first admin account.
Run once after migrations:  python Backend/scripts/seed_admin.py

The admin email/password below are just defaults — change them after first login.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from werkzeug.security import generate_password_hash

from db import db_connection, init_metadata_schema

ADMIN_NAME     = "Admin"
ADMIN_EMAIL    = "admin@querybridge.local"
ADMIN_PASSWORD = "Admin123!"


def seed_admin():
    init_metadata_schema()

    with db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM qb_users WHERE email = %s", (ADMIN_EMAIL,))
            if cur.fetchone():
                print(f"Admin already exists: {ADMIN_EMAIL}")
                return

            password_hash = generate_password_hash(ADMIN_PASSWORD)
            cur.execute(
                """
                INSERT INTO qb_users (name, email, password_hash, role)
                VALUES (%s, %s, %s, 'admin')
                RETURNING id;
                """,
                (ADMIN_NAME, ADMIN_EMAIL, password_hash),
            )
            admin_id = cur.fetchone()[0]

    print(f"Admin account created (id={admin_id})")
    print(f"  Email:    {ADMIN_EMAIL}")
    print(f"  Password: {ADMIN_PASSWORD}")
    print("  Log in at http://localhost:5173 and change your password.")


if __name__ == "__main__":
    seed_admin()
