"""
Auto-fills the QueryBridge AI profile for the hospitaldb database.
Inserts table descriptions, keywords, column annotations, business rules,
and example queries into the querybridge metadata tables.

Run with:
  venv\\Scripts\\python scripts\\seed_hospital_profile.py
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

# ── Find the database_id for hospitaldb ───────────────────────────────────────
cur.execute("SELECT id, display_name FROM qb_databases WHERE db_name = 'hospitaldb' AND is_active = TRUE")
row = cur.fetchone()
if not row:
    print("ERROR: hospitaldb not found in qb_databases.")
    print("Make sure you have added it through the Admin panel first.")
    sys.exit(1)

DB_ID = row[0]
print(f"Found hospitaldb -> database_id = {DB_ID} ({row[1]})")


# ── Table keywords ────────────────────────────────────────────────────────────

TABLE_KEYWORDS = [
    (
        'departments',
        'Stores clinical departments like Cardiology, Pediatrics, Neurology, Orthopedics, and Dermatology',
        'department dept room wing floor location name'
    ),
    (
        'doctors',
        'Stores doctor details including specialty, department ID, and consultation fee',
        'doctor doc md specialist physician fees cardiologist pediatrician orthopedic neurology fee email'
    ),
    (
        'patients',
        'Stores patient registry details including age, gender, city, and blood group',
        'patient age gender blood group city town record name patient_id'
    ),
    (
        'appointments',
        'Stores medical appointments, dates, appointment status, and visit type',
        'appointment date schedule visit consult status cancel complete first time follow up'
    ),
    (
        'prescriptions',
        'Stores medication prescriptions, dosages, durations, and instructions for appointments',
        'prescription medicine medication drug dose daily instructions duration days'
    )
]


# ── Column annotations ────────────────────────────────────────────────────────

COLUMN_ANNOTATIONS = [
    # departments
    ('departments', 'dept_id', 'Primary key of the department'),
    ('departments', 'name', 'Name of the department (e.g. Cardiology, Pediatrics)'),
    ('departments', 'building', 'Hospital building wing'),
    ('departments', 'floor', 'Floor number of the department'),

    # doctors
    ('doctors', 'doctor_id', 'Primary key of the doctor'),
    ('doctors', 'name', 'Name of the doctor'),
    ('doctors', 'email', 'Doctor email address'),
    ('doctors', 'specialty', 'Specialty of the doctor (Cardiologist, Pediatrician, Neurologist, etc.)'),
    ('doctors', 'dept_id', 'Foreign key linking to departments table'),
    ('doctors', 'consultation_fee', 'Consultation fee charged by the doctor for a visit'),

    # patients
    ('patients', 'patient_id', 'Primary key of the patient'),
    ('patients', 'name', 'Name of the patient'),
    ('patients', 'gender', 'Gender of the patient (Male, Female, Other)'),
    ('patients', 'age', 'Age of the patient'),
    ('patients', 'city', 'City of residence of the patient'),
    ('patients', 'blood_group', 'Blood group of the patient (e.g. O+, A-, AB+)'),

    # appointments
    ('appointments', 'appointment_id', 'Primary key of the appointment'),
    ('appointments', 'patient_id', 'Foreign key linking to patients table'),
    ('appointments', 'doctor_id', 'Foreign key linking to doctors table'),
    ('appointments', 'appointment_date', 'Scheduled date of the appointment'),
    ('appointments', 'status', 'Appointment status (Scheduled, Completed, Cancelled)'),
    ('appointments', 'visit_type', 'Visit category (First Time, Follow-up)'),

    # prescriptions
    ('prescriptions', 'prescription_id', 'Primary key of the prescription'),
    ('prescriptions', 'appointment_id', 'Foreign key linking to appointments table'),
    ('prescriptions', 'medication', 'Name of the prescribed medicine'),
    ('prescriptions', 'dosage', 'Dosage instructions (e.g., 500mg twice daily)'),
    ('prescriptions', 'duration_days', 'Number of days the medicine should be taken'),
    ('prescriptions', 'instructions', 'Special instructions for the medication')
]


# ── Business Rules ────────────────────────────────────────────────────────────

BUSINESS_RULES = (
    "1. Always use ILIKE for text/string matching to ensure case-insensitive searches.\n"
    "2. Do not assume primary key columns are named 'id'. Specifically: departments uses dept_id, "
    "doctors uses doctor_id, patients uses patient_id, appointments uses appointment_id, "
    "and prescriptions uses prescription_id.\n"
    "3. Join doctors and departments on dept_id.\n"
    "4. Join appointments and patients on patient_id; join appointments and doctors on doctor_id."
)


# ── Curated Examples ──────────────────────────────────────────────────────────

CUSTOM_EXAMPLES = [
    {
        "question": "Show all doctors in the Cardiology department",
        "sql": (
            "SELECT d.* FROM doctors d "
            "JOIN departments dept ON d.dept_id = dept.dept_id "
            "WHERE dept.name ILIKE 'Cardiology';"
        )
    },
    {
        "question": "Which patients have scheduled appointments?",
        "sql": (
            "SELECT DISTINCT p.* FROM patients p "
            "JOIN appointments a ON p.patient_id = a.patient_id "
            "WHERE a.status = 'Scheduled';"
        )
    },
    {
        "question": "List patients from Agartala who are older than 30",
        "sql": (
            "SELECT * FROM patients "
            "WHERE city ILIKE 'Agartala' AND age > 30;"
        )
    },
    {
        "question": "Find the total consultation fees earned by Dr. Anil Mehta",
        "sql": (
            "SELECT SUM(d.consultation_fee) FROM appointments a "
            "JOIN doctors d ON a.doctor_id = d.doctor_id "
            "WHERE d.name ILIKE '%Anil Mehta%' AND a.status = 'Completed';"
        )
    },
    {
        "question": "Show medications prescribed to patient Rohan Das",
        "sql": (
            "SELECT pr.medication, pr.dosage, pr.instructions FROM prescriptions pr "
            "JOIN appointments a ON pr.appointment_id = a.appointment_id "
            "JOIN patients p ON a.patient_id = p.patient_id "
            "WHERE p.name ILIKE '%Rohan Das%';"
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
    print("Successfully seeded City Hospital DB AI profile details!")

except Exception as exc:
    conn.rollback()
    print(f"Error seeding hospitaldb profile: {exc}")
    sys.exit(1)

finally:
    cur.close()
    conn.close()
