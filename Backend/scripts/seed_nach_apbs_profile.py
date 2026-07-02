"""
Auto-fills the QueryBridge AI profile for the nach_apbs database.
Inserts table descriptions, keywords, column annotations, business rules,
and example queries into the querybridge metadata tables.

Run with:
  venv\\Scripts\\python scripts\\seed_nach_apbs_profile.py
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

# ── Find the database_id for nach_apbs ────────────────────────────────────────
cur.execute("SELECT id, display_name FROM qb_databases WHERE db_name = 'nach_apbs' AND is_active = TRUE")
row = cur.fetchone()
if not row:
    print("ERROR: nach_apbs not found in qb_databases.")
    print("Make sure you have added it through the Admin panel first.")
    sys.exit(1)

DB_ID = row[0]
print(f"Found nach_apbs → database_id = {DB_ID} ({row[1]})")


# ── Table keywords ────────────────────────────────────────────────────────────

TABLE_KEYWORDS = [
    (
        'apbs_input_records',
        'Individual beneficiary payment requests sent to NPCI for processing',
        'payment sent beneficiary amount scheme installment aadhaar bank',
    ),
    (
        'apbs_response_records',
        'NPCI response for each beneficiary — success (1) or failure with reason code',
        'success failed status result response NPCI reserved_flag_status',
    ),
    (
        'apbs_response_headers',
        'Batch-level summary of NPCI response showing total success and failure count',
        'batch response total success failure count summary',
    ),
    (
        'apbs_input_headers',
        'Batch-level header record for the payment file sent to NPCI',
        'batch header total records amount input file',
    ),
    (
        'requestlog',
        'Central batch lifecycle tracker — follows each batch from creation to SFTP to response',
        'batch status pending completed SFTP sent received lifecycle',
    ),
    (
        'beneficiary_list',
        'Master list of all payment recipients with their bank account, Aadhaar, and scheme details',
        'beneficiary name bank account aadhaar scheme department registered',
    ),
    (
        'master_reason_code',
        'NPCI standard reason codes that explain why a payment was rejected or failed',
        'failure reason why rejected error code description',
    ),
    (
        'master_iin_numbers',
        'Maps bank IIN numbers to bank names and IFSC prefix',
        'bank name IIN code IFSC mapping',
    ),
    (
        'master_nach_details',
        'NACH utility account configuration — user numbers and sponsor bank details',
        'NACH utility account configuration sponsor bank',
    ),
    (
        'master_usernumber_schemecode',
        'Maps NACH user numbers to government scheme codes and scheme names',
        'scheme code name user number mapping NACH',
    ),
    (
        'app_registration',
        'Registered government departments with API keys for APBS access',
        'department registered government API key active',
    ),
    (
        'upload_file_path',
        'Tracks file upload and SFTP transfer status for each payment batch',
        'file upload SFTP transfer path status pending',
    ),
    (
        'register.dept_master',
        'Department hierarchy from ministry level down to district level',
        'department ministry state district hierarchy level parent',
    ),
    (
        'register.login_log',
        'Login audit trail recording every department login attempt with timestamp and IP',
        'login audit access who when IP address success failed',
    ),
    (
        'register.sign_up',
        'Department registration records with contact person and email',
        'department signup registration contact email phone',
    ),
    (
        'register.master_sponsor_bank_details',
        'Sponsor bank assigned to each scheme with IFSC and account number',
        'sponsor bank scheme IFSC account',
    ),
    (
        'register.master_sponsorbank_log_details',
        'Audit log of sponsor bank changes — old bank, new bank, reason',
        'sponsor bank change audit log history reason',
    ),
]

for table_name, description, keywords in TABLE_KEYWORDS:
    cur.execute("""
        INSERT INTO qb_table_keywords (database_id, table_name, description, keywords)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (database_id, table_name) DO UPDATE
            SET description = EXCLUDED.description,
                keywords    = EXCLUDED.keywords
    """, (DB_ID, table_name, description, keywords))

print(f"Inserted {len(TABLE_KEYWORDS)} table keyword entries.")


# ── Column annotations ────────────────────────────────────────────────────────

COLUMN_ANNOTATIONS = [
    # apbs_input_records
    ('apbs_input_records', 'batch_id',              'Batch identifier this record belongs to'),
    ('apbs_input_records', 'memberid',              'Unique beneficiary ID — state code + 7 digits e.g. TR0000001'),
    ('apbs_input_records', 'user_credit_reference', 'NPCI reference key — T + memberid[2:]. Used to join with response records'),
    ('apbs_input_records', 'aadhaar_number',        'Aadhaar number of the beneficiary'),
    ('apbs_input_records', 'account_number',        'Bank account number of the beneficiary'),
    ('apbs_input_records', 'iin_number',            'Bank IIN number — join with master_iin_numbers to get bank name'),
    ('apbs_input_records', 'scheme_code',           'Government scheme e.g. PMKISAN, NSAP_OAP, NSP_SCH, PMAY_GR'),
    ('apbs_input_records', 'financial_year',        'Financial year in YYYY format e.g. 2425 = 2024-25, 2526 = 2025-26'),
    ('apbs_input_records', 'installment_number',    'Installment number within the financial year'),
    ('apbs_input_records', 'amount_in_paisa',       'Payment amount in paisa. Divide by 100 for rupees. e.g. 200000 = ₹2000'),

    # apbs_response_records
    ('apbs_response_records', 'batch_id',              'Batch this response belongs to'),
    ('apbs_response_records', 'user_credit_reference', 'NPCI reference — joins with apbs_input_records.user_credit_reference'),
    ('apbs_response_records', 'reserved_flag_status',  'Payment result: 1 = SUCCESS, 0 = FAILURE/REJECTED'),
    ('apbs_response_records', 'reason_code',           'Failure reason code — join with master_reason_code for description. NULL if success'),
    ('apbs_response_records', 'settlement_date',       'Settlement date in DDMMYYYY format e.g. 15062024 = 15 June 2024. NULL if failed'),

    # apbs_response_headers
    ('apbs_response_headers', 'batch_id',       'Batch identifier'),
    ('apbs_response_headers', 'response_date',  'Date NPCI sent the response in DDMMYYYY format'),
    ('apbs_response_headers', 'total_records',  'Total number of records in this batch'),
    ('apbs_response_headers', 'success_count',  'Number of successful payments in this batch'),
    ('apbs_response_headers', 'failure_count',  'Number of failed payments in this batch'),

    # apbs_input_headers
    ('apbs_input_headers', 'batch_id',            'Batch identifier'),
    ('apbs_input_headers', 'scheme_code',         'Government scheme code for this batch'),
    ('apbs_input_headers', 'user_number',         'NACH user number — links to master_usernumber_schemecode'),
    ('apbs_input_headers', 'financial_year',      'Financial year in YYYY format'),
    ('apbs_input_headers', 'installment_number',  'Installment number'),
    ('apbs_input_headers', 'total_records',       'Total beneficiaries in this batch'),
    ('apbs_input_headers', 'total_amount_paisa',  'Total payment amount for the batch in paisa'),

    # requestlog
    ('requestlog', 'batch_id',             'Unique batch identifier'),
    ('requestlog', 'dept_code',            'Department that submitted this batch'),
    ('requestlog', 'scheme_code',          'Government scheme for this batch'),
    ('requestlog', 'financial_year',       'Financial year in YYYY format'),
    ('requestlog', 'installment_number',   'Installment number'),
    ('requestlog', 'total_records',        'Number of beneficiaries in this batch'),
    ('requestlog', 'total_amount_paisa',   'Total batch amount in paisa'),
    ('requestlog', 'status',              'Lifecycle status: PENDING, SFTP_SENT, RESPONSE_RECEIVED, COMPLETED'),
    ('requestlog', 'sftp_sent_at',        'When the file was sent to NPCI via SFTP. NULL if not yet sent'),
    ('requestlog', 'response_received_at','When NPCI response was received. NULL if not yet received'),

    # beneficiary_list
    ('beneficiary_list', 'memberid',          'Unique member ID — state code + 7 digits'),
    ('beneficiary_list', 'beneficiary_name',  'Full name of the beneficiary'),
    ('beneficiary_list', 'aadhaar_number',    '12-digit Aadhaar number'),
    ('beneficiary_list', 'account_number',    'Bank account number'),
    ('beneficiary_list', 'iin_number',        'Bank IIN — join with master_iin_numbers for bank name'),
    ('beneficiary_list', 'scheme_code',       'Government scheme this beneficiary is enrolled in'),
    ('beneficiary_list', 'dept_code',         'Department managing this beneficiary'),
    ('beneficiary_list', 'is_active',         'Whether this beneficiary is currently active'),

    # master_reason_code
    ('master_reason_code', 'reason_code',        'NPCI reason code e.g. 01, 02, 06'),
    ('master_reason_code', 'reason_description', 'Human-readable explanation of the failure reason'),

    # master_iin_numbers
    ('master_iin_numbers', 'iin_number',  'Bank IIN number'),
    ('master_iin_numbers', 'bank_name',   'Full name of the bank'),
    ('master_iin_numbers', 'ifsc_prefix', 'IFSC code prefix for this bank'),

    # app_registration
    ('app_registration', 'dept_code',     'Unique department code'),
    ('app_registration', 'dept_name',     'Full department name'),
    ('app_registration', 'api_key',       'API key issued to this department'),
    ('app_registration', 'is_active',     'Whether this department is currently active'),

    # upload_file_path
    ('upload_file_path', 'batch_id',            'Batch identifier'),
    ('upload_file_path', 'input_file_path',     'Path to the payment input file sent to NPCI'),
    ('upload_file_path', 'response_file_path',  'Path to the NPCI response file. NULL if not received yet'),
    ('upload_file_path', 'upload_status',       'File transfer status: PENDING or UPLOADED'),

    # register.dept_master
    ('register.dept_master', 'dept_code',   'Unique department code'),
    ('register.dept_master', 'dept_name',   'Department full name'),
    ('register.dept_master', 'parent_code', 'Parent department code for hierarchy. NULL for top-level ministry'),
    ('register.dept_master', 'dept_level',  '1 = Ministry, 2 = State office, 3 = District office'),

    # register.login_log
    ('register.login_log', 'dept_code',  'Department that attempted login'),
    ('register.login_log', 'login_time', 'Timestamp of the login attempt'),
    ('register.login_log', 'ip_address', 'IP address of the login attempt'),
    ('register.login_log', 'status',     'LOGIN result: SUCCESS or FAILED'),

    # register.sign_up
    ('register.sign_up', 'dept_code',      'Department code'),
    ('register.sign_up', 'dept_name',      'Department name'),
    ('register.sign_up', 'contact_person', 'Name of the department contact person'),
    ('register.sign_up', 'email',          'Contact email address'),
    ('register.sign_up', 'is_active',      'Whether registration is active'),

    # register.master_sponsor_bank_details
    ('register.master_sponsor_bank_details', 'scheme_code',       'Government scheme'),
    ('register.master_sponsor_bank_details', 'sponsor_bank_name', 'Name of the sponsor bank for this scheme'),
    ('register.master_sponsor_bank_details', 'sponsor_bank_ifsc', 'IFSC code of the sponsor bank'),
    ('register.master_sponsor_bank_details', 'account_number',    'Sponsor bank account number'),

    # register.master_sponsorbank_log_details
    ('register.master_sponsorbank_log_details', 'scheme_code',   'Scheme whose sponsor bank was changed'),
    ('register.master_sponsorbank_log_details', 'old_bank_name', 'Previous sponsor bank'),
    ('register.master_sponsorbank_log_details', 'new_bank_name', 'New sponsor bank'),
    ('register.master_sponsorbank_log_details', 'changed_by',    'Who made the change'),
    ('register.master_sponsorbank_log_details', 'reason',        'Reason for changing the sponsor bank'),
]

for table_name, column_name, annotation in COLUMN_ANNOTATIONS:
    cur.execute("""
        INSERT INTO qb_column_annotations (database_id, table_name, column_name, annotation)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (database_id, table_name, column_name) DO UPDATE
            SET annotation = EXCLUDED.annotation
    """, (DB_ID, table_name, column_name, annotation))

print(f"Inserted {len(COLUMN_ANNOTATIONS)} column annotation entries.")


# ── Business rules + example queries ─────────────────────────────────────────

BUSINESS_RULES = """- reserved_flag_status = '1' means SUCCESS. Any other value ('0') means FAILURE.
- amount_in_paisa stores money in paisa. Divide by 100 to get rupees. Example: 200000 paisa = ₹2000.
- financial_year '2425' means 2024-25. '2526' means 2025-26.
- To join payment input with response: apbs_input_records.user_credit_reference = apbs_response_records.user_credit_reference
- To join beneficiary_list with input records: TRIM(apbs_input_records.user_credit_reference) = ('T' || substring(beneficiary_list.memberid FROM 3))
- status in requestlog: PENDING = not yet sent to NPCI, SFTP_SENT = sent, RESPONSE_RECEIVED = NPCI replied, COMPLETED = fully processed.
- settlement_date in apbs_response_records is stored as DDMMYYYY text e.g. '15062024'.
- Tables in register schema must be referenced with schema prefix: register.dept_master, register.login_log etc."""

EXAMPLES = [
    {
        "question": "How many payments were successful and how many failed?",
        "sql": "SELECT reserved_flag_status, COUNT(*) AS count FROM apbs_response_records GROUP BY reserved_flag_status ORDER BY reserved_flag_status DESC",
    },
    {
        "question": "Show all payment failure reasons with their count",
        "sql": "SELECT m.reason_description, COUNT(*) AS failures FROM apbs_response_records r JOIN master_reason_code m ON r.reason_code = m.reason_code WHERE r.reserved_flag_status != '1' GROUP BY m.reason_description ORDER BY failures DESC",
    },
    {
        "question": "Show total amount paid in rupees per scheme",
        "sql": "SELECT scheme_code, SUM(amount_in_paisa) / 100 AS total_rupees FROM apbs_input_records GROUP BY scheme_code ORDER BY total_rupees DESC",
    },
    {
        "question": "Which batches are still pending or not yet sent to NPCI?",
        "sql": "SELECT batch_id, scheme_code, financial_year, total_records, status, created_at FROM requestlog WHERE status IN ('PENDING', 'SFTP_SENT') ORDER BY created_at DESC",
    },
    {
        "question": "How many beneficiaries are registered under each scheme?",
        "sql": "SELECT scheme_code, COUNT(*) AS beneficiary_count FROM beneficiary_list WHERE is_active = TRUE GROUP BY scheme_code ORDER BY beneficiary_count DESC",
    },
]

cur.execute("""
    INSERT INTO qb_db_profiles (database_id, business_rules, custom_examples, updated_at)
    VALUES (%s, %s, %s::jsonb, NOW())
    ON CONFLICT (database_id) DO UPDATE
        SET business_rules  = EXCLUDED.business_rules,
            custom_examples = EXCLUDED.custom_examples,
            updated_at      = NOW()
""", (DB_ID, BUSINESS_RULES, json.dumps(EXAMPLES)))

print("Business rules and 5 example queries saved.")

conn.commit()
conn.close()

print("\nProfile seeded successfully!")
print(f"  Tables configured : {len(TABLE_KEYWORDS)}")
print(f"  Columns annotated : {len(COLUMN_ANNOTATIONS)}")
print(f"  Example queries   : {len(EXAMPLES)}")
print("\nRefresh the ProfileEditor page to see everything filled in.")
