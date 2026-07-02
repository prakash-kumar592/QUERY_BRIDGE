"""
Auto-fills the QueryBridge AI profile for the companydb database.
Inserts table descriptions, keywords, column annotations, business rules,
and example queries into the querybridge metadata tables.

Run with:
  venv\\Scripts\\python scripts\\seed_company_db_profile.py
"""
import json
import os
import sys

import psycopg2
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

PG_HOST     = os.getenv('PG_HOST', '127.0.0.1')
PG_PORT     = os.getenv('PG_PORT', '5432')
PG_USER     = os.getenv('PG_USER', 'postgres')
PG_PASSWORD = os.getenv('PG_PASSWORD', '')

conn = psycopg2.connect(
    host=PG_HOST, port=PG_PORT, dbname='querybridge',
    user=PG_USER, password=PG_PASSWORD,
)
conn.autocommit = False
cur = conn.cursor()

# ── Find the database_id for companydb ────────────────────────────────────────
cur.execute("SELECT id, display_name FROM qb_databases WHERE db_name = 'companydb' AND is_active = TRUE")
row = cur.fetchone()
if not row:
    print("ERROR: companydb not found in qb_databases.")
    print("Make sure you have added it through the Admin panel first.")
    sys.exit(1)

DB_ID = row[0]
print(f"Found companydb -> database_id = {DB_ID} ({row[1]})")


# ── Table keywords ────────────────────────────────────────────────────────────

TABLE_KEYWORDS = [
    (
        'departments',
        'Stores department details including name, location, and annual budget',
        'department dept location budget head count name'
    ),
    (
        'employees',
        'Stores employee personal information, job details, salary, hire date, status, and manager ID',
        'employee worker staff salary hire date status job title level age gender manager code first last name'
    ),
    (
        'projects',
        'Stores project details including name, status, start date, deadline, budget, and actual cost',
        'project status deadline budget cost active completed planning'
    ),
    (
        'employee_projects',
        'Maps employees to the projects they are assigned to, along with their role and allocated hours',
        'employee project assignment role hours allocated link match association'
    )
]


# ── Column annotations ────────────────────────────────────────────────────────

COLUMN_ANNOTATIONS = [
    # departments
    ('departments', 'department_id', 'Primary key of the department'),
    ('departments', 'name', 'Name of the department'),
    ('departments', 'location', 'Physical location or floor of the department office'),
    ('departments', 'annual_budget', 'Annual budget of the department'),
    ('departments', 'head_count', 'Number of employees in this department'),

    # employees
    ('employees', 'employee_id', 'Primary key of the employee'),
    ('employees', 'emp_code', 'Unique code or ID of the employee'),
    ('employees', 'first_name', 'First name of the employee'),
    ('employees', 'last_name', 'Last name of the employee'),
    ('employees', 'email', 'Email address of the employee'),
    ('employees', 'phone', 'Phone number of the employee'),
    ('employees', 'department_id', 'Foreign key linking to departments table'),
    ('employees', 'job_title', 'Job title or designation of the employee'),
    ('employees', 'job_level', 'Job level (intern, junior, mid, senior, lead, manager, director, c_level)'),
    ('employees', 'salary', 'Monthly or annual salary of the employee'),
    ('employees', 'hire_date', 'Date the employee was hired'),
    ('employees', 'status', 'Employee status (active, inactive, on_leave)'),
    ('employees', 'gender', 'Gender of the employee'),
    ('employees', 'age', 'Age of the employee'),
    ('employees', 'manager_id', 'Self-referencing foreign key pointing to the employee_id of their manager'),

    # projects
    ('projects', 'project_id', 'Primary key of the project'),
    ('projects', 'name', 'Name of the project'),
    ('projects', 'department_id', 'Foreign key linking to the department managing this project'),
    ('projects', 'status', 'Project status (planning, active, completed, on_hold)'),
    ('projects', 'start_date', 'Project start date'),
    ('projects', 'deadline', 'Project deadline or target end date'),
    ('projects', 'budget', 'Total budget allocated for the project'),
    ('projects', 'actual_cost', 'Actual cost incurred for the project so far'),

    # employee_projects
    ('employee_projects', 'employee_id', 'Foreign key linking to employees table'),
    ('employee_projects', 'project_id', 'Foreign key linking to projects table'),
    ('employee_projects', 'role', 'Specific role of the employee in this project'),
    ('employee_projects', 'hours_allocated', 'Number of hours allocated for the employee on this project')
]


# ── Business Rules ────────────────────────────────────────────────────────────

BUSINESS_RULES = (
    "1. Always use ILIKE for text/string matching to ensure case-insensitive searches.\n"
    "2. Do not assume primary key columns are named 'id'. For example, departments uses department_id, "
    "employees uses employee_id, and projects uses project_id.\n"
    "3. Join employees and departments on department_id."
)


# ── Curated Examples ──────────────────────────────────────────────────────────

CUSTOM_EXAMPLES = [
    {
        "question": "Show all employees in the Engineering department",
        "sql": (
            "SELECT e.* FROM employees e "
            "JOIN departments d ON e.department_id = d.department_id "
            "WHERE d.name ILIKE 'Engineering';"
        )
    },
    {
        "question": "Who is the highest paid manager?",
        "sql": (
            "SELECT * FROM employees "
            "WHERE job_title ILIKE '%manager%' "
            "ORDER BY salary DESC LIMIT 1;"
        )
    },
    {
        "question": "List active projects with a budget over 50000",
        "sql": (
            "SELECT * FROM projects "
            "WHERE status = 'active' AND budget > 50000;"
        )
    },
    {
        "question": "Show the headcount of each department",
        "sql": (
            "SELECT name, head_count FROM departments;"
        )
    },
    {
        "question": "Find the total cost of all completed projects",
        "sql": (
            "SELECT SUM(actual_cost) FROM projects "
            "WHERE status = 'completed';"
        )
    }
]


try:
    # 1. Clean existing records for this database
    cur.execute("DELETE FROM qb_table_keywords WHERE database_id = %s", (DB_ID,))
    cur.execute("DELETE FROM qb_column_annotations WHERE database_id = %s", (DB_ID,))

    # 2. Insert table keywords
    for table_name, desc, keywords in TABLE_KEYWORDS:
        cur.execute(
            """
            INSERT INTO qb_table_keywords (database_id, table_name, description, keywords)
            VALUES (%s, %s, %s, %s)
            """,
            (DB_ID, table_name, desc, keywords)
        )

    # 3. Insert column annotations
    for table_name, col_name, annotation in COLUMN_ANNOTATIONS:
        cur.execute(
            """
            INSERT INTO qb_column_annotations (database_id, table_name, column_name, annotation)
            VALUES (%s, %s, %s, %s)
            """,
            (DB_ID, table_name, col_name, annotation)
        )

    # 4. Insert db profile
    cur.execute(
        """
        INSERT INTO qb_db_profiles (database_id, business_rules, custom_examples, updated_at)
        VALUES (%s, %s, %s::jsonb, NOW())
        ON CONFLICT (database_id) DO UPDATE
            SET business_rules  = EXCLUDED.business_rules,
                custom_examples = EXCLUDED.custom_examples,
                updated_at      = NOW();
        """,
        (DB_ID, BUSINESS_RULES, json.dumps(CUSTOM_EXAMPLES))
    )

    conn.commit()
    print("Successfully seeded TechCorp companydb AI profile details!")

except Exception as exc:
    conn.rollback()
    print(f"Error seeding companydb profile: {exc}")
    sys.exit(1)

finally:
    cur.close()
    conn.close()
