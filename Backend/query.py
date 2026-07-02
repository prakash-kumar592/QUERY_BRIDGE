"""
Query Blueprint — generate SQL from a question and execute it.

Endpoints:
  POST /query/generate          translate question → SQL (no execution, no history write)
  POST /query/execute           validate + execute SQL, always writes to qb_query_history
  PATCH /query/history/<id>/rating   thumbs up (+1) / down (-1) / neutral (0) on a past query
"""
import time
import psycopg2

from flask import Blueprint, g, jsonify, request

from auth import login_required
from db import db_connection
from db_targets import get_target_connection
from llm import generate_sql_from_prompt, _validate_sql, count_tokens
from prompt_builder import build_prompt

query_bp = Blueprint("query", __name__, url_prefix="/query")


def _ok(data: dict, status: int = 200):
    return jsonify({"status": "ok", **data}), status


def _err(message: str, status: int = 400):
    return jsonify({"status": "error", "message": message}), status


def _has_db_access(user_id: int, role: str, database_id: int) -> bool:
    if role == "admin":
        return True
    with db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM qb_user_database_access WHERE user_id = %s AND database_id = %s",
                (user_id, database_id),
            )
            return cur.fetchone() is not None


def _get_db_row(database_id: int) -> dict | None:
    with db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT id, db_host, db_port, db_name, db_user,
                          db_password_enc, db_sslmode
                   FROM qb_databases WHERE id = %s AND is_active = TRUE""",
                (database_id,),
            )
            row = cur.fetchone()
    if not row:
        return None
    return {
        "id": row[0], "db_host": row[1], "db_port": row[2],
        "db_name": row[3], "db_user": row[4],
        "db_password_enc": row[5], "db_sslmode": row[6],
    }


# ─── Generate (preview only, no execution) ───────────────────────────────────

@query_bp.route("/generate", methods=["POST"])
@login_required
def generate():
    body = request.get_json(silent=True) or {}
    database_id = body.get("database_id")
    question    = (body.get("question") or "").strip()

    if not database_id:
        return _err("database_id is required.")
    if not question:
        return _err("question is required.")

    db_row = _get_db_row(database_id)
    if not db_row:
        return _err("Database not found or inactive.", 404)

    if not _has_db_access(g.current_user["id"], g.current_user["role"], database_id):
        return _err("You do not have access to this database.", 403)

    try:
        system_prompt = build_prompt(question, database_id)
        sql = generate_sql_from_prompt(system_prompt, question)
        tokens_used = count_tokens(system_prompt, sql)
    except (ValueError, RuntimeError) as exc:
        return _err(str(exc), 422)
    except Exception as exc:
        return _err(f"Generation failed: {exc}", 500)

    return _ok({"sql": sql, "tokens_used": tokens_used})


# ─── Execute (run SQL, write history) ────────────────────────────────────────

@query_bp.route("/execute", methods=["POST"])
@login_required
def execute():
    body = request.get_json(silent=True) or {}
    database_id = body.get("database_id")
    question    = (body.get("question") or "").strip()
    sql         = (body.get("sql") or "").strip()
    was_edited  = bool(body.get("was_edited", False))

    if not database_id or not question or not sql:
        return _err("database_id, question, and sql are all required.")

    db_row = _get_db_row(database_id)
    if not db_row:
        return _err("Database not found or inactive.", 404)

    if not _has_db_access(g.current_user["id"], g.current_user["role"], database_id):
        return _err("You do not have access to this database.", 403)

    # Always validate SQL before running — especially important for user-edited SQL
    try:
        _validate_sql(sql)
    except ValueError as exc:
        return _err(str(exc), 422)

    columns, rows, row_count, latency_ms, error_message = [], [], 0, 0, None

    start = time.perf_counter()
    try:
        target_conn = get_target_connection(db_row)
        with target_conn.cursor() as cur:
            cur.execute(sql)
            if cur.description:
                columns = [desc[0] for desc in cur.description]
                raw_rows = cur.fetchall()
                rows = [dict(zip(columns, r)) for r in raw_rows]
                row_count = len(rows)
        target_conn.close()
    except Exception as exc:
        error_message = str(exc)
    finally:
        latency_ms = int((time.perf_counter() - start) * 1000)

    # Always write to history regardless of success/failure
    with db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO qb_query_history
                    (user_id, database_id, question, generated_sql,
                     was_edited, row_count, latency_ms, error_message)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id;
                """,
                (
                    g.current_user["id"], database_id, question, sql,
                    was_edited, row_count, latency_ms, error_message,
                ),
            )
            history_id = cur.fetchone()[0]

    if error_message:
        return _err(f"Query execution failed: {error_message}", 422)

    return _ok({
        "columns":    columns,
        "rows":       rows,
        "row_count":  row_count,
        "latency":    f"{latency_ms}ms",
        "history_id": history_id,
    })


# ─── Rating ──────────────────────────────────────────────────────────────────

@query_bp.route("/history/<int:history_id>/rating", methods=["PATCH"])
@login_required
def rate_query(history_id):
    body = request.get_json(silent=True) or {}
    rating = body.get("rating")

    if rating not in (-1, 0, 1):
        return _err("rating must be -1, 0, or 1.")

    with db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE qb_query_history
                SET rating = %s
                WHERE id = %s AND user_id = %s
                RETURNING id;
                """,
                (rating, history_id, g.current_user["id"]),
            )
            if not cur.fetchone():
                return _err("History entry not found or not yours.", 404)

    return _ok({"message": "Rating saved."})
