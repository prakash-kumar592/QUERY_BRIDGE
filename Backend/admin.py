"""
Admin Blueprint — all routes require login + admin role.

Endpoints:
  POST /admin/test-connection          test DB creds without saving anything
  POST /admin/databases                save a new connected database
  PUT  /admin/databases/<id>           update connection fields
  GET  /admin/databases                list all onboarded databases
  GET  /admin/users                    list all users
  POST /admin/users                    create a new user (any role)
"""
import psycopg2
from flask import Blueprint, g, jsonify, request

from auth import admin_required, login_required
from crypto_utils import encrypt_password
from db import db_connection

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def _ok(data: dict, status: int = 200):
    return jsonify({"status": "ok", **data}), status


def _err(message: str, status: int = 400):
    return jsonify({"status": "error", "message": message}), status


def _test_conn(host, port, dbname, user, password, sslmode="disable"):
    """Try to open a connection and run SELECT 1. Returns (ok, error_msg)."""
    try:
        conn = psycopg2.connect(
            host=host,
            port=int(port),
            dbname=dbname,
            user=user,
            password=password,
            sslmode=sslmode,
            connect_timeout=5,
        )
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
        conn.close()
        return True, None
    except Exception as exc:
        return False, str(exc)


# ─── Test Connection ──────────────────────────────────────────────────────────

@admin_bp.route("/test-connection", methods=["POST"])
@login_required
@admin_required
def test_connection():
    body = request.get_json(silent=True) or {}
    required = ["db_host", "db_port", "db_name", "db_user", "db_password"]
    missing = [f for f in required if not body.get(f)]
    if missing:
        return _err(f"Missing fields: {', '.join(missing)}")

    ok, err = _test_conn(
        host=body["db_host"],
        port=body["db_port"],
        dbname=body["db_name"],
        user=body["db_user"],
        password=body["db_password"],
        sslmode=body.get("db_sslmode", "disable"),
    )
    if ok:
        return _ok({"message": "Connection successful."})
    return _err(f"Connection failed: {err}", 422)


# ─── Databases ────────────────────────────────────────────────────────────────

@admin_bp.route("/databases", methods=["POST"])
@login_required
@admin_required
def create_database():
    body = request.get_json(silent=True) or {}
    required = ["display_name", "db_host", "db_port", "db_name", "db_user", "db_password"]
    missing = [f for f in required if not body.get(f)]
    if missing:
        return _err(f"Missing fields: {', '.join(missing)}")

    sslmode = body.get("db_sslmode", "disable")

    # Validate connection before saving
    ok, err = _test_conn(
        host=body["db_host"],
        port=body["db_port"],
        dbname=body["db_name"],
        user=body["db_user"],
        password=body["db_password"],
        sslmode=sslmode,
    )
    if not ok:
        return _err(f"Cannot save — connection failed: {err}", 422)

    encrypted_pw = encrypt_password(body["db_password"])

    with db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO qb_databases
                    (display_name, db_host, db_port, db_name, db_user,
                     db_password_enc, db_sslmode, created_by)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id, display_name, db_host, db_port, db_name,
                          db_user, db_sslmode, is_active, created_at;
                """,
                (
                    body["display_name"], body["db_host"], body["db_port"],
                    body["db_name"], body["db_user"], encrypted_pw,
                    sslmode, g.current_user["id"],
                ),
            )
            row = cur.fetchone()

    db = {
        "id": row[0], "display_name": row[1], "db_host": row[2],
        "db_port": row[3], "db_name": row[4], "db_user": row[5],
        "db_sslmode": row[6], "is_active": row[7],
        "created_at": row[8].isoformat(),
    }
    return _ok({"database": db}, 201)


@admin_bp.route("/databases", methods=["GET"])
@login_required
@admin_required
def list_databases():
    with db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, display_name, db_host, db_port, db_name,
                       db_user, db_sslmode, is_active, created_at
                FROM qb_databases
                ORDER BY created_at DESC;
                """
            )
            rows = cur.fetchall()

    databases = [
        {
            "id": r[0], "display_name": r[1], "db_host": r[2],
            "db_port": r[3], "db_name": r[4], "db_user": r[5],
            "db_sslmode": r[6], "is_active": r[7],
            "created_at": r[8].isoformat(),
        }
        for r in rows
    ]
    return _ok({"databases": databases})


@admin_bp.route("/databases/<int:db_id>", methods=["PUT"])
@login_required
@admin_required
def update_database(db_id):
    body = request.get_json(silent=True) or {}

    with db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT db_password_enc, db_sslmode FROM qb_databases WHERE id = %s",
                (db_id,),
            )
            existing = cur.fetchone()

    if not existing:
        return _err("Database not found.", 404)

    sslmode = body.get("db_sslmode", existing[1])

    # Only re-encrypt if a new password was supplied
    if body.get("db_password"):
        encrypted_pw = encrypt_password(body["db_password"])
    else:
        encrypted_pw = existing[0]

    with db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE qb_databases
                SET display_name    = COALESCE(%s, display_name),
                    db_host         = COALESCE(%s, db_host),
                    db_port         = COALESCE(%s, db_port),
                    db_name         = COALESCE(%s, db_name),
                    db_user         = COALESCE(%s, db_user),
                    db_password_enc = %s,
                    db_sslmode      = %s,
                    is_active       = COALESCE(%s, is_active)
                WHERE id = %s
                RETURNING id, display_name, db_host, db_port, db_name,
                          db_user, db_sslmode, is_active, created_at;
                """,
                (
                    body.get("display_name"), body.get("db_host"),
                    body.get("db_port"), body.get("db_name"),
                    body.get("db_user"), encrypted_pw, sslmode,
                    body.get("is_active"), db_id,
                ),
            )
            row = cur.fetchone()

    db = {
        "id": row[0], "display_name": row[1], "db_host": row[2],
        "db_port": row[3], "db_name": row[4], "db_user": row[5],
        "db_sslmode": row[6], "is_active": row[7],
        "created_at": row[8].isoformat(),
    }
    return _ok({"database": db})


# ─── Users ────────────────────────────────────────────────────────────────────

@admin_bp.route("/users", methods=["GET"])
@login_required
@admin_required
def list_users():
    with db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, name, email, role, is_active, created_at
                FROM qb_users
                ORDER BY created_at DESC;
                """
            )
            rows = cur.fetchall()

    users = [
        {
            "id": r[0], "name": r[1], "email": r[2],
            "role": r[3], "is_active": r[4],
            "created_at": r[5].isoformat(),
        }
        for r in rows
    ]
    return _ok({"users": users})


# ─── Schema Discovery ─────────────────────────────────────────────────────────

@admin_bp.route("/discover-schema", methods=["POST"])
@login_required
@admin_required
def discover_schema():
    body = request.get_json(silent=True) or {}
    db_id = body.get("database_id")
    if not db_id:
        return _err("database_id is required.")

    with db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT db_host, db_port, db_name, db_user,
                          db_password_enc, db_sslmode
                   FROM qb_databases WHERE id = %s AND is_active = TRUE""",
                (db_id,),
            )
            row = cur.fetchone()

    if not row:
        return _err("Database not found.", 404)

    db_row = {
        "db_host": row[0], "db_port": row[1], "db_name": row[2],
        "db_user": row[3], "db_password_enc": row[4], "db_sslmode": row[5],
    }

    try:
        from db_targets import get_target_connection
        from db import fetch_schema_info
        target_conn = get_target_connection(db_row)
        tables = fetch_schema_info(target_conn)
        target_conn.close()
    except Exception as exc:
        return _err(f"Schema discovery failed: {exc}", 422)

    return _ok({"tables": tables})


# ─── Database Profile ─────────────────────────────────────────────────────────

@admin_bp.route("/databases/<int:db_id>/profile", methods=["PUT"])
@login_required
@admin_required
def save_profile(db_id):
    """
    Save the full AI profile for a database in one request.
    Body: {
      business_rules: str,
      custom_examples: [ {question, sql}, ... ],   max 20
      table_keywords:  [ {table_name, description, keywords}, ... ],
      column_annotations: [ {table_name, column_name, annotation}, ... ]
    }
    """
    body = request.get_json(silent=True) or {}

    with db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM qb_databases WHERE id = %s", (db_id,))
            if not cur.fetchone():
                return _err("Database not found.", 404)

    examples = body.get("custom_examples", [])
    if len(examples) > 20:
        return _err("custom_examples cannot exceed 20 entries.")

    import json
    business_rules = body.get("business_rules", "")
    table_keywords = body.get("table_keywords", [])
    col_annotations = body.get("column_annotations", [])

    with db_connection() as conn:
        conn.autocommit = False
        try:
            with conn.cursor() as cur:
                # Upsert db profile
                cur.execute(
                    """
                    INSERT INTO qb_db_profiles (database_id, business_rules, custom_examples, updated_at)
                    VALUES (%s, %s, %s::jsonb, NOW())
                    ON CONFLICT (database_id) DO UPDATE
                        SET business_rules  = EXCLUDED.business_rules,
                            custom_examples = EXCLUDED.custom_examples,
                            updated_at      = NOW();
                    """,
                    (db_id, business_rules, json.dumps(examples)),
                )

                # Upsert table keywords
                for tk in table_keywords:
                    cur.execute(
                        """
                        INSERT INTO qb_table_keywords
                            (database_id, table_name, description, keywords)
                        VALUES (%s, %s, %s, %s)
                        ON CONFLICT (database_id, table_name) DO UPDATE
                            SET description = EXCLUDED.description,
                                keywords    = EXCLUDED.keywords;
                        """,
                        (db_id, tk.get("table_name"), tk.get("description"), tk.get("keywords")),
                    )

                # Upsert column annotations
                for ca in col_annotations:
                    cur.execute(
                        """
                        INSERT INTO qb_column_annotations
                            (database_id, table_name, column_name, annotation)
                        VALUES (%s, %s, %s, %s)
                        ON CONFLICT (database_id, table_name, column_name) DO UPDATE
                            SET annotation = EXCLUDED.annotation;
                        """,
                        (db_id, ca.get("table_name"), ca.get("column_name"), ca.get("annotation")),
                    )

            conn.commit()
        except Exception as exc:
            conn.rollback()
            return _err(f"Failed to save profile: {exc}", 500)
        finally:
            conn.autocommit = True

    return _ok({"message": "Profile saved."})


@admin_bp.route("/databases/<int:db_id>/profile", methods=["GET"])
@login_required
@admin_required
def get_profile(db_id):
    with db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT business_rules, custom_examples FROM qb_db_profiles WHERE database_id = %s",
                (db_id,),
            )
            profile_row = cur.fetchone()

            cur.execute(
                "SELECT table_name, description, keywords FROM qb_table_keywords WHERE database_id = %s",
                (db_id,),
            )
            table_keywords = [
                {"table_name": r[0], "description": r[1], "keywords": r[2]}
                for r in cur.fetchall()
            ]

            cur.execute(
                "SELECT table_name, column_name, annotation FROM qb_column_annotations WHERE database_id = %s",
                (db_id,),
            )
            col_annotations = [
                {"table_name": r[0], "column_name": r[1], "annotation": r[2]}
                for r in cur.fetchall()
            ]

    return _ok({
        "business_rules": profile_row[0] if profile_row else "",
        "custom_examples": profile_row[1] if profile_row else [],
        "table_keywords": table_keywords,
        "column_annotations": col_annotations,
    })


# ─── Admin History (all users) ───────────────────────────────────────────────

@admin_bp.route("/history", methods=["GET"])
@login_required
@admin_required
def admin_history():
    limit  = min(int(request.args.get("limit", 100)), 500)
    offset = int(request.args.get("offset", 0))

    with db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT h.id, h.question, h.generated_sql, h.was_edited,
                       h.row_count, h.latency_ms, h.rating, h.error_message,
                       h.created_at, d.display_name, u.name, u.email
                FROM qb_query_history h
                JOIN qb_databases d ON h.database_id = d.id
                JOIN qb_users u ON h.user_id = u.id
                ORDER BY h.created_at DESC
                LIMIT %s OFFSET %s;
                """,
                (limit, offset),
            )
            rows = cur.fetchall()

    history = [
        {
            "id":            r[0],
            "question":      r[1],
            "sql":           r[2],
            "was_edited":    r[3],
            "row_count":     r[4],
            "latency_ms":    r[5],
            "rating":        r[6],
            "error_message": r[7],
            "created_at":    r[8].isoformat(),
            "database_name": r[9],
            "user_name":     r[10],
            "user_email":    r[11],
        }
        for r in rows
    ]
    return _ok({"history": history, "count": len(history)})


# ─── Example Candidates (upvoted queries ready for promotion) ─────────────────

@admin_bp.route("/databases/<int:db_id>/candidates", methods=["GET"])
@login_required
@admin_required
def get_candidates(db_id):
    with db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT h.id, h.question, h.generated_sql, h.row_count,
                       h.created_at, u.name
                FROM qb_query_history h
                JOIN qb_users u ON h.user_id = u.id
                WHERE h.database_id = %s
                  AND h.rating = 1
                  AND h.generated_sql IS NOT NULL
                ORDER BY h.created_at DESC
                LIMIT 100;
                """,
                (db_id,),
            )
            rows = cur.fetchall()

    candidates = [
        {
            "id":         r[0],
            "question":   r[1],
            "sql":        r[2],
            "row_count":  r[3],
            "created_at": r[4].isoformat(),
            "user_name":  r[5],
        }
        for r in rows
    ]
    return _ok({"candidates": candidates})


# ─── Promote history entry → custom_examples ─────────────────────────────────

@admin_bp.route("/databases/<int:db_id>/promote", methods=["POST"])
@login_required
@admin_required
def promote_example(db_id):
    import json as _json
    from datetime import datetime

    body     = request.get_json(silent=True) or {}
    question = (body.get("question") or "").strip()
    sql      = (body.get("sql") or "").strip()

    if not question or not sql:
        return _err("question and sql are required.")

    with db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT custom_examples FROM qb_db_profiles WHERE database_id = %s",
                (db_id,),
            )
            row = cur.fetchone()

    if not row:
        return _err("No profile found for this database. Save a profile first.", 404)

    examples = row[0] or []
    if len(examples) >= 20:
        return _err("Cap reached (20 examples). Remove one before promoting.")

    for ex in examples:
        if ex.get("question") == question:
            return _err("This question is already in the curated examples.")

    examples.append({
        "question": question,
        "sql":      sql,
        "added_by": g.current_user["email"],
        "added_at": datetime.now().isoformat(),
    })

    with db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE qb_db_profiles
                SET custom_examples = %s::jsonb, updated_at = NOW()
                WHERE database_id = %s;
                """,
                (_json.dumps(examples), db_id),
            )

    return _ok({"message": "Example promoted.", "total": len(examples)})


@admin_bp.route("/users/<int:user_id>", methods=["DELETE"])
@login_required
@admin_required
def delete_user(user_id):
    if user_id == g.current_user["id"]:
        return _err("You cannot delete your own account.")

    with db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT role FROM qb_users WHERE id = %s", (user_id,))
            row = cur.fetchone()
            if not row:
                return _err("User not found.", 404)

            if row[0] == "admin":
                cur.execute(
                    "SELECT COUNT(*) FROM qb_users WHERE role = 'admin' AND is_active = TRUE"
                )
                if cur.fetchone()[0] <= 1:
                    return _err("Cannot delete the only active admin account.")

            cur.execute("DELETE FROM qb_query_history WHERE user_id = %s", (user_id,))
            cur.execute("DELETE FROM qb_users WHERE id = %s", (user_id,))

    return _ok({"message": "User permanently deleted."})


@admin_bp.route("/users/<int:user_id>/toggle-active", methods=["PATCH"])
@login_required
@admin_required
def toggle_user_active(user_id):
    # Prevent admin from deactivating themselves
    if user_id == g.current_user["id"]:
        return _err("You cannot deactivate your own account.")

    with db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT is_active, role FROM qb_users WHERE id = %s", (user_id,))
            row = cur.fetchone()
            if not row:
                return _err("User not found.", 404)

            currently_active, role = row

            # Prevent deactivating the last active admin
            if role == "admin" and currently_active:
                cur.execute(
                    "SELECT COUNT(*) FROM qb_users WHERE role = 'admin' AND is_active = TRUE"
                )
                count = cur.fetchone()[0]
                if count <= 1:
                    return _err("Cannot deactivate the only active admin account.")

            new_status = not currently_active
            cur.execute(
                "UPDATE qb_users SET is_active = %s WHERE id = %s RETURNING id, is_active",
                (new_status, user_id),
            )
            updated = cur.fetchone()

    return _ok({
        "id":        updated[0],
        "is_active": updated[1],
        "message":   "User activated." if new_status else "User deactivated.",
    })


@admin_bp.route("/databases/<int:db_id>", methods=["DELETE"])
@login_required
@admin_required
def delete_database(db_id):
    with db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT display_name FROM qb_databases WHERE id = %s", (db_id,))
            row = cur.fetchone()
            if not row:
                return _err("Database not found.", 404)

            # Delete all related data in dependency order
            cur.execute("DELETE FROM qb_user_database_access WHERE database_id = %s", (db_id,))
            cur.execute("DELETE FROM qb_query_history WHERE database_id = %s", (db_id,))
            cur.execute("DELETE FROM qb_column_annotations WHERE database_id = %s", (db_id,))
            cur.execute("DELETE FROM qb_table_keywords WHERE database_id = %s", (db_id,))
            cur.execute("DELETE FROM qb_db_profiles WHERE database_id = %s", (db_id,))
            cur.execute("DELETE FROM qb_databases WHERE id = %s", (db_id,))

    return _ok({"message": f"Database '{row[0]}' permanently deleted."})


@admin_bp.route("/users/<int:user_id>/reset-password", methods=["PATCH"])
@login_required
@admin_required
def reset_user_password(user_id):
    from werkzeug.security import generate_password_hash

    body     = request.get_json(silent=True) or {}
    password = body.get("password", "")

    if len(password) < 8:
        return _err("New password must be at least 8 characters.")

    with db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM qb_users WHERE id = %s", (user_id,))
            if not cur.fetchone():
                return _err("User not found.", 404)
            cur.execute(
                "UPDATE qb_users SET password_hash = %s WHERE id = %s",
                (generate_password_hash(password), user_id),
            )

    return _ok({"message": "Password reset successfully."})


@admin_bp.route("/users/<int:user_id>/databases", methods=["GET"])
@login_required
@admin_required
def get_user_databases(user_id):
    with db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM qb_users WHERE id = %s", (user_id,))
            if not cur.fetchone():
                return _err("User not found.", 404)
            cur.execute(
                "SELECT database_id FROM qb_user_database_access WHERE user_id = %s",
                (user_id,),
            )
            rows = cur.fetchall()
    return _ok({"database_ids": [r[0] for r in rows]})


@admin_bp.route("/users/<int:user_id>/databases", methods=["PUT"])
@login_required
@admin_required
def set_user_databases(user_id):
    body = request.get_json(silent=True) or {}
    database_ids = body.get("database_ids", [])

    if not isinstance(database_ids, list):
        return _err("database_ids must be a list.")

    with db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM qb_users WHERE id = %s", (user_id,))
            if not cur.fetchone():
                return _err("User not found.", 404)

            # Replace all access entries for this user
            cur.execute("DELETE FROM qb_user_database_access WHERE user_id = %s", (user_id,))
            for db_id in database_ids:
                cur.execute(
                    """
                    INSERT INTO qb_user_database_access (user_id, database_id, granted_by)
                    VALUES (%s, %s, %s) ON CONFLICT DO NOTHING
                    """,
                    (user_id, db_id, g.current_user["id"]),
                )

    return _ok({"message": "Database access updated.", "database_ids": database_ids})


@admin_bp.route("/users", methods=["POST"])
@login_required
@admin_required
def create_user_admin():
    from auth import create_user
    import psycopg2.errors

    body = request.get_json(silent=True) or {}
    name         = (body.get("name") or "").strip()
    email        = (body.get("email") or "").strip().lower()
    password     = body.get("password") or ""
    role         = body.get("role", "user")
    database_ids = body.get("database_ids", [])

    if len(name) < 2:
        return _err("Name must be at least 2 characters.")
    if "@" not in email or "." not in email:
        return _err("A valid email address is required.")
    if len(password) < 8:
        return _err("Password must be at least 8 characters.")
    if role not in ("user", "admin"):
        return _err("Role must be 'user' or 'admin'.")

    try:
        user = create_user(name, email, password, role=role)
        # Grant database access immediately after creation
        if database_ids:
            with db_connection() as conn:
                with conn.cursor() as cur:
                    for db_id in database_ids:
                        cur.execute(
                            """
                            INSERT INTO qb_user_database_access (user_id, database_id, granted_by)
                            VALUES (%s, %s, %s) ON CONFLICT DO NOTHING
                            """,
                            (user["id"], db_id, g.current_user["id"]),
                        )
        return _ok({"user": user}, 201)
    except psycopg2.errors.UniqueViolation:
        return _err("An account with this email already exists.", 409)
    except Exception as exc:
        return _err(f"Failed to create user: {exc}", 500)
