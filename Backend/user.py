"""
User Blueprint — history and database list for logged-in users.

Endpoints:
  GET /user/history       server-side query history for the current user
  GET /user/databases     list of active databases the user can query
"""
from flask import Blueprint, g, jsonify, request

from auth import login_required
from db import db_connection

user_bp = Blueprint("user", __name__, url_prefix="/user")


def _ok(data: dict, status: int = 200):
    return jsonify({"status": "ok", **data}), status


@user_bp.route("/history", methods=["GET"])
@login_required
def get_history():
    limit  = min(int(request.args.get("limit", 50)), 200)
    offset = int(request.args.get("offset", 0))

    with db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT h.id, h.question, h.generated_sql, h.was_edited,
                       h.row_count, h.latency_ms, h.rating, h.error_message,
                       h.created_at, d.display_name, h.database_id
                FROM qb_query_history h
                JOIN qb_databases d ON h.database_id = d.id
                WHERE h.user_id = %s
                ORDER BY h.created_at DESC
                LIMIT %s OFFSET %s;
                """,
                (g.current_user["id"], limit, offset),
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
            "database_id":   r[10],
        }
        for r in rows
    ]
    return _ok({"history": history, "count": len(history)})


@user_bp.route("/databases", methods=["GET"])
@login_required
def get_databases():
    with db_connection() as conn:
        with conn.cursor() as cur:
            if g.current_user["role"] == "admin":
                cur.execute(
                    """
                    SELECT d.id, d.display_name, d.db_name, d.db_host,
                           p.custom_examples
                    FROM qb_databases d
                    LEFT JOIN qb_db_profiles p ON p.database_id = d.id
                    WHERE d.is_active = TRUE
                    ORDER BY d.display_name;
                    """
                )
            else:
                cur.execute(
                    """
                    SELECT d.id, d.display_name, d.db_name, d.db_host,
                           p.custom_examples
                    FROM qb_databases d
                    JOIN qb_user_database_access a ON a.database_id = d.id
                    LEFT JOIN qb_db_profiles p ON p.database_id = d.id
                    WHERE d.is_active = TRUE AND a.user_id = %s
                    ORDER BY d.display_name;
                    """,
                    (g.current_user["id"],),
                )
            rows = cur.fetchall()

    databases = []
    for r in rows:
        examples = r[4] or []
        suggestions = [ex["question"] for ex in examples[:4] if ex.get("question")]
        databases.append({
            "id":           r[0],
            "display_name": r[1],
            "db_name":      r[2],
            "db_host":      r[3],
            "suggestions":  suggestions,
        })
    return _ok({"databases": databases})
