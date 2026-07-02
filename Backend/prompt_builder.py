"""
Builds the AI system prompt dynamically from the metadata stored in the
qb_* tables, instead of using the old hardcoded DB_SCHEMA_DESCRIPTION string.

How relevance scoring works (intentionally simple per the design doc):
  score = number of words the question and the text have in common
The top 2-3 tables by score are included; within them the top 3-5 examples
are ordered least-to-most relevant so the most relevant example sits right
before the user's question (addressing the "lost in the middle" problem).
"""
import json
import logging

from db import db_connection
from llm import BASE_SYSTEM_INSTRUCTION, count_tokens

logger = logging.getLogger(__name__)

_WARN_TOKENS  = 2500
_TARGET_TOKENS = 2000
_MAX_TABLES    = 5
_MAX_EXAMPLES  = 5


def score_text(question: str, text: str) -> int:
    """Count how many words the question and a piece of text share."""
    if not text:
        return 0
    q_words = set(question.lower().split())
    t_words = set(text.lower().split())
    return len(q_words & t_words)


def build_prompt(question: str, database_id: int) -> str:
    """
    Assemble a complete system prompt for the given question + database.
    Returns the full prompt string ready to pass to the LLM.
    """
    with db_connection() as conn:
        with conn.cursor() as cur:
            # Load business rules and curated examples
            cur.execute(
                "SELECT business_rules, custom_examples FROM qb_db_profiles WHERE database_id = %s",
                (database_id,),
            )
            profile_row = cur.fetchone()

            # Load all table keywords for this database
            cur.execute(
                "SELECT table_name, description, keywords FROM qb_table_keywords WHERE database_id = %s",
                (database_id,),
            )
            table_rows = cur.fetchall()

            # Load column annotations for this database
            cur.execute(
                "SELECT table_name, column_name, annotation FROM qb_column_annotations WHERE database_id = %s",
                (database_id,),
            )
            col_rows = cur.fetchall()

    business_rules   = profile_row[0] if profile_row else ""
    all_examples     = profile_row[1] if profile_row else []

    # ── Score and pick the top tables ────────────────────────────────────────
    scored_tables = []
    for table_name, description, keywords in table_rows:
        combined = f"{description or ''} {keywords or ''}"
        score = score_text(question, combined)
        scored_tables.append((score, table_name, description, keywords))

    scored_tables.sort(key=lambda x: x[0], reverse=True)
    top_tables = scored_tables[:_MAX_TABLES]

    # ── Build column section for the chosen tables only ───────────────────────
    top_table_names = {t[1] for t in top_tables}
    cols_by_table: dict[str, list[str]] = {}
    for table_name, column_name, annotation in col_rows:
        if table_name in top_table_names:
            cols_by_table.setdefault(table_name, []).append(
                f"    {column_name}: {annotation}" if annotation else f"    {column_name}"
            )

    schema_section = "Database schema (most relevant tables):\n"
    for _, table_name, description, keywords in top_tables:
        schema_section += f"\n{table_name}"
        if description:
            schema_section += f" — {description}"
        schema_section += "\n"
        for col_line in cols_by_table.get(table_name, []):
            schema_section += col_line + "\n"

    # ── Score and pick the top examples (ordered least→most relevant) ─────────
    if all_examples:
        scored_examples = []
        for ex in all_examples:
            q_text = ex.get("question", "")
            score = score_text(question, q_text)
            scored_examples.append((score, ex))

        scored_examples.sort(key=lambda x: x[0])           # ascending = least relevant first
        top_examples = scored_examples[-_MAX_EXAMPLES:]     # keep top N, already in right order

        examples_section = "\nExamples (study these, then answer the final question):\n"
        for _, ex in top_examples:
            examples_section += f"\nQ: {ex['question']}\nSQL: {ex['sql']}\n"
    else:
        examples_section = ""

    # ── Assemble final prompt ─────────────────────────────────────────────────
    parts = [BASE_SYSTEM_INSTRUCTION]
    if business_rules:
        parts.append(f"\nBusiness rules:\n{business_rules}")
    parts.append(f"\n{schema_section}")
    if examples_section:
        parts.append(examples_section)

    system_prompt = "\n".join(parts)
    tokens = count_tokens(system_prompt, question)

    if tokens > _WARN_TOKENS:
        logger.warning(
            "Prompt for database_id=%s is large (~%d tokens). Consider pruning examples or descriptions.",
            database_id, tokens,
        )

    return system_prompt
