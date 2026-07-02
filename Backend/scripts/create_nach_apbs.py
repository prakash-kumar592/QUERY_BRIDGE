"""
Creates the nach_apbs database with public and register schemas,
all tables, and realistic mock payment data for QueryBridge demo.

Run with:
  venv\\Scripts\\python scripts\\create_nach_apbs.py
"""
import os
import random
import string
from datetime import datetime, timedelta

import psycopg2
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

PG_HOST     = os.getenv('PG_HOST', '127.0.0.1')
PG_PORT     = os.getenv('PG_PORT', '5432')
PG_USER     = os.getenv('PG_USER', 'postgres')
PG_PASSWORD = os.getenv('PG_PASSWORD', '')


# ── 1. Create the database ────────────────────────────────────────────────────

admin_conn = psycopg2.connect(
    host=PG_HOST, port=PG_PORT, dbname='postgres',
    user=PG_USER, password=PG_PASSWORD,
)
admin_conn.autocommit = True
with admin_conn.cursor() as cur:
    cur.execute("SELECT 1 FROM pg_database WHERE datname = 'nach_apbs'")
    if cur.fetchone():
        print("Dropping existing nach_apbs database...")
        cur.execute("DROP DATABASE nach_apbs")
    cur.execute("CREATE DATABASE nach_apbs")
    print("Created database: nach_apbs")
admin_conn.close()


# ── 2. Connect to nach_apbs ───────────────────────────────────────────────────

conn = psycopg2.connect(
    host=PG_HOST, port=PG_PORT, dbname='nach_apbs',
    user=PG_USER, password=PG_PASSWORD,
)
conn.autocommit = True
cur = conn.cursor()


# ── 3. Create schemas & tables ────────────────────────────────────────────────

cur.execute("CREATE SCHEMA IF NOT EXISTS register;")

cur.execute("""
CREATE TABLE master_reason_code (
    id                 SERIAL PRIMARY KEY,
    reason_code        VARCHAR(10)  UNIQUE NOT NULL,
    reason_description VARCHAR(255) NOT NULL
);
""")

cur.execute("""
CREATE TABLE master_iin_numbers (
    id          SERIAL PRIMARY KEY,
    iin_number  VARCHAR(20) UNIQUE NOT NULL,
    bank_name   VARCHAR(100) NOT NULL,
    ifsc_prefix VARCHAR(20)
);
""")

cur.execute("""
CREATE TABLE master_nach_details (
    id                SERIAL PRIMARY KEY,
    nach_user_number  VARCHAR(20) UNIQUE NOT NULL,
    utility_code      VARCHAR(30),
    sponsor_bank_ifsc VARCHAR(20),
    description       VARCHAR(255)
);
""")

cur.execute("""
CREATE TABLE master_usernumber_schemecode (
    id          SERIAL PRIMARY KEY,
    user_number VARCHAR(20) NOT NULL,
    scheme_code VARCHAR(20) NOT NULL,
    scheme_name VARCHAR(100) NOT NULL
);
""")

cur.execute("""
CREATE TABLE app_registration (
    id            SERIAL PRIMARY KEY,
    dept_name     VARCHAR(100) NOT NULL,
    dept_code     VARCHAR(20)  UNIQUE NOT NULL,
    api_key       VARCHAR(100) UNIQUE NOT NULL,
    registered_on TIMESTAMP    DEFAULT NOW(),
    is_active     BOOLEAN      DEFAULT TRUE
);
""")

cur.execute("""
CREATE TABLE requestlog (
    id                   SERIAL PRIMARY KEY,
    batch_id             VARCHAR(50) UNIQUE NOT NULL,
    dept_code            VARCHAR(20) NOT NULL,
    scheme_code          VARCHAR(20) NOT NULL,
    financial_year       VARCHAR(10) NOT NULL,
    installment_number   INTEGER     NOT NULL,
    total_records        INTEGER     NOT NULL,
    total_amount_paisa   BIGINT      NOT NULL,
    status               VARCHAR(30) NOT NULL,
    sftp_sent_at         TIMESTAMP,
    response_received_at TIMESTAMP,
    created_at           TIMESTAMP   DEFAULT NOW()
);
""")

cur.execute("""
CREATE TABLE upload_file_path (
    id                 SERIAL PRIMARY KEY,
    batch_id           VARCHAR(50) NOT NULL,
    input_file_path    VARCHAR(255),
    response_file_path VARCHAR(255),
    upload_status      VARCHAR(30) NOT NULL,
    uploaded_at        TIMESTAMP,
    created_at         TIMESTAMP   DEFAULT NOW()
);
""")

cur.execute("""
CREATE TABLE apbs_input_headers (
    id                 SERIAL PRIMARY KEY,
    batch_id           VARCHAR(50) NOT NULL,
    scheme_code        VARCHAR(20) NOT NULL,
    user_number        VARCHAR(20) NOT NULL,
    financial_year     VARCHAR(10) NOT NULL,
    installment_number INTEGER     NOT NULL,
    total_records      INTEGER     NOT NULL,
    total_amount_paisa BIGINT      NOT NULL,
    created_at         TIMESTAMP   DEFAULT NOW()
);
""")

cur.execute("""
CREATE TABLE apbs_input_records (
    id                    SERIAL PRIMARY KEY,
    batch_id              VARCHAR(50) NOT NULL,
    memberid              VARCHAR(30) NOT NULL,
    user_credit_reference VARCHAR(30) NOT NULL,
    aadhaar_number        VARCHAR(20),
    account_number        VARCHAR(30),
    iin_number            VARCHAR(20),
    scheme_code           VARCHAR(20),
    financial_year        VARCHAR(10),
    installment_number    INTEGER,
    amount_in_paisa       BIGINT NOT NULL,
    created_at            TIMESTAMP DEFAULT NOW()
);
""")

cur.execute("""
CREATE TABLE apbs_response_headers (
    id            SERIAL PRIMARY KEY,
    batch_id      VARCHAR(50) NOT NULL,
    response_date VARCHAR(20),
    total_records INTEGER,
    success_count INTEGER,
    failure_count INTEGER,
    created_at    TIMESTAMP DEFAULT NOW()
);
""")

cur.execute("""
CREATE TABLE apbs_response_records (
    id                    SERIAL PRIMARY KEY,
    batch_id              VARCHAR(50) NOT NULL,
    user_credit_reference VARCHAR(30) NOT NULL,
    reserved_flag_status  VARCHAR(5)  NOT NULL,
    reason_code           VARCHAR(10),
    settlement_date       VARCHAR(20),
    created_at            TIMESTAMP DEFAULT NOW()
);
""")

cur.execute("""
CREATE TABLE beneficiary_list (
    id               SERIAL PRIMARY KEY,
    memberid         VARCHAR(30) UNIQUE NOT NULL,
    beneficiary_name VARCHAR(100) NOT NULL,
    aadhaar_number   VARCHAR(20),
    account_number   VARCHAR(30),
    iin_number       VARCHAR(20),
    scheme_code      VARCHAR(20),
    dept_code        VARCHAR(20),
    is_active        BOOLEAN   DEFAULT TRUE,
    registered_on    TIMESTAMP DEFAULT NOW()
);
""")

cur.execute("""
CREATE TABLE register.dept_master (
    id          SERIAL PRIMARY KEY,
    dept_code   VARCHAR(20) UNIQUE NOT NULL,
    dept_name   VARCHAR(100) NOT NULL,
    parent_code VARCHAR(20),
    dept_level  INTEGER   DEFAULT 1,
    created_at  TIMESTAMP DEFAULT NOW()
);
""")

cur.execute("""
CREATE TABLE register.sign_up (
    id             SERIAL PRIMARY KEY,
    dept_code      VARCHAR(20) UNIQUE NOT NULL,
    dept_name      VARCHAR(100) NOT NULL,
    contact_person VARCHAR(100),
    email          VARCHAR(100),
    phone          VARCHAR(20),
    registered_on  TIMESTAMP DEFAULT NOW(),
    is_active      BOOLEAN   DEFAULT TRUE
);
""")

cur.execute("""
CREATE TABLE register.login_log (
    id         SERIAL PRIMARY KEY,
    dept_code  VARCHAR(20) NOT NULL,
    login_time TIMESTAMP   NOT NULL,
    ip_address VARCHAR(50),
    status     VARCHAR(20) NOT NULL
);
""")

cur.execute("""
CREATE TABLE register.master_sponsor_bank_details (
    id                SERIAL PRIMARY KEY,
    scheme_code       VARCHAR(20) UNIQUE NOT NULL,
    sponsor_bank_name VARCHAR(100) NOT NULL,
    sponsor_bank_ifsc VARCHAR(20)  NOT NULL,
    account_number    VARCHAR(30),
    created_at        TIMESTAMP DEFAULT NOW()
);
""")

cur.execute("""
CREATE TABLE register.master_sponsorbank_log_details (
    id            SERIAL PRIMARY KEY,
    scheme_code   VARCHAR(20) NOT NULL,
    old_bank_name VARCHAR(100),
    new_bank_name VARCHAR(100),
    changed_by    VARCHAR(50),
    changed_at    TIMESTAMP DEFAULT NOW(),
    reason        VARCHAR(255)
);
""")

print("All tables created.")


# ── 4. Master / lookup data ───────────────────────────────────────────────────

cur.executemany(
    "INSERT INTO master_reason_code (reason_code, reason_description) VALUES (%s, %s)",
    [
        ('01', 'Funds insufficient'),
        ('02', 'Account closed'),
        ('03', 'Account does not exist or frozen'),
        ('04', 'Beneficiary bank not available'),
        ('05', 'Invalid Aadhaar number'),
        ('06', 'Aadhaar not seeded with bank account'),
        ('07', 'Account transferred to another bank'),
        ('08', 'Wrong account type'),
        ('09', 'Transaction not permitted to account'),
        ('10', 'Beneficiary deceased'),
    ],
)

BANKS = [
    ('508505', 'State Bank of India',     'SBIN'),
    ('607153', 'Punjab National Bank',    'PUNB'),
    ('508649', 'Bank of Baroda',          'BARB'),
    ('607060', 'Axis Bank',               'UTIB'),
    ('607012', 'HDFC Bank',               'HDFC'),
    ('508622', 'Canara Bank',             'CNRB'),
    ('508604', 'Union Bank of India',     'UBIN'),
    ('508547', 'Bank of India',           'BKID'),
    ('608185', 'ICICI Bank',              'ICIC'),
    ('607597', 'Kotak Mahindra Bank',     'KKBK'),
]
cur.executemany(
    "INSERT INTO master_iin_numbers (iin_number, bank_name, ifsc_prefix) VALUES (%s, %s, %s)",
    BANKS,
)

cur.executemany(
    "INSERT INTO master_nach_details (nach_user_number, utility_code, sponsor_bank_ifsc, description) VALUES (%s, %s, %s, %s)",
    [
        ('NACH00000001', 'APBSUTIL001', 'SBIN0000001', 'SBI NACH Utility Account'),
        ('NACH00000002', 'APBSUTIL002', 'PUNB0000001', 'PNB NACH Utility Account'),
    ],
)

SCHEMES = [
    ('NACH00000001', 'PMKISAN',  'PM Kisan Samman Nidhi'),
    ('NACH00000001', 'NSAP_OAP', 'National Social Assistance – Old Age Pension'),
    ('NACH00000002', 'NSP_SCH',  'National Scholarship Programme'),
    ('NACH00000002', 'PMAY_GR',  'PM Awas Yojana – Gramin'),
]
cur.executemany(
    "INSERT INTO master_usernumber_schemecode (user_number, scheme_code, scheme_name) VALUES (%s, %s, %s)",
    SCHEMES,
)

DEPTS = [
    ('AGRI001',   'Department of Agriculture & Farmers Welfare'),
    ('SOCSEC001', 'Ministry of Social Justice and Empowerment'),
    ('EDU001',    'Department of Higher Education'),
    ('RURAL001',  'Ministry of Rural Development'),
    ('WOMEN001',  'Ministry of Women & Child Development'),
]
for dept_code, dept_name in DEPTS:
    api_key = ''.join(random.choices(string.ascii_uppercase + string.digits, k=32))
    cur.execute(
        "INSERT INTO app_registration (dept_code, dept_name, api_key) VALUES (%s, %s, %s)",
        (dept_code, dept_name, api_key),
    )

cur.executemany(
    "INSERT INTO register.dept_master (dept_code, dept_name, parent_code, dept_level) VALUES (%s, %s, %s, %s)",
    [
        ('AGRI001',      'Department of Agriculture & Farmers Welfare', None,       1),
        ('AGRI001_ST',   'State Agriculture Office – Tripura',          'AGRI001',  2),
        ('AGRI001_DT',   'District Agriculture – West Tripura',         'AGRI001_ST', 3),
        ('SOCSEC001',    'Ministry of Social Justice',                  None,       1),
        ('SOCSEC001_ST', 'State Social Welfare – Tripura',              'SOCSEC001', 2),
        ('EDU001',       'Department of Higher Education',              None,       1),
        ('EDU001_ST',    'State Education Board – Tripura',             'EDU001',   2),
        ('RURAL001',     'Ministry of Rural Development',               None,       1),
        ('RURAL001_ST',  'State Rural Development – Tripura',           'RURAL001', 2),
        ('WOMEN001',     'Ministry of Women & Child Development',       None,       1),
    ],
)

cur.executemany(
    "INSERT INTO register.sign_up (dept_code, dept_name, contact_person, email, phone) VALUES (%s, %s, %s, %s, %s)",
    [
        ('AGRI001',   'Department of Agriculture', 'Rajesh Sharma',  'agri@gov.in',    '9876543201'),
        ('SOCSEC001', 'Social Justice Ministry',   'Priya Nair',     'socsec@gov.in',  '9876543202'),
        ('EDU001',    'Higher Education Dept',     'Amit Kumar',     'edu@gov.in',     '9876543203'),
        ('RURAL001',  'Rural Development Min.',    'Sunita Devi',    'rural@gov.in',   '9876543204'),
        ('WOMEN001',  'Women & Child Dev. Min.',   'Kavita Roy',     'women@gov.in',   '9876543205'),
    ],
)

cur.executemany(
    "INSERT INTO register.master_sponsor_bank_details (scheme_code, sponsor_bank_name, sponsor_bank_ifsc, account_number) VALUES (%s, %s, %s, %s)",
    [
        ('PMKISAN',  'State Bank of India',   'SBIN0000001', '00000011234567890'),
        ('NSAP_OAP', 'Punjab National Bank',  'PUNB0000001', '00000021234567890'),
        ('NSP_SCH',  'Bank of Baroda',        'BARB0000001', '00000031234567890'),
        ('PMAY_GR',  'Union Bank of India',   'UBIN0000001', '00000041234567890'),
    ],
)

cur.execute("""
    INSERT INTO register.master_sponsorbank_log_details
        (scheme_code, old_bank_name, new_bank_name, changed_by, reason)
    VALUES
        ('PMKISAN', 'Punjab National Bank', 'State Bank of India',
         'admin@gov.in', 'Better rural network coverage'),
        ('NSAP_OAP', 'Bank of Baroda', 'Punjab National Bank',
         'admin@gov.in', 'Lower transaction charges for senior citizens')
""")

print("Master data seeded.")


# ── 5. Beneficiaries ──────────────────────────────────────────────────────────

FIRST = ['Ravi', 'Sunita', 'Mohan', 'Geeta', 'Arun', 'Meena', 'Suresh', 'Kavita',
         'Deepak', 'Anjali', 'Rajesh', 'Priya', 'Vikram', 'Nirmala', 'Gopal',
         'Savita', 'Ramesh', 'Lalita', 'Mahesh', 'Radha', 'Kishan', 'Sita',
         'Bharat', 'Champa', 'Dinesh', 'Pushpa', 'Jagdish', 'Kamla', 'Naresh',
         'Usha', 'Vinod', 'Sarla', 'Ashok', 'Rekha', 'Prem', 'Shanti']
LAST  = ['Sharma', 'Yadav', 'Singh', 'Devi', 'Kumar', 'Das', 'Patel', 'Nair',
         'Roy', 'Gupta', 'Verma', 'Pandey', 'Mishra', 'Tiwari', 'Reddy',
         'Joshi', 'Dubey', 'Sinha', 'Ghosh', 'Bose', 'Mehta', 'Shah']

STATE_CODES   = ['TR', 'WB', 'UP', 'MP', 'RJ', 'BR', 'OR', 'AS']
SCHEME_DEPT   = {'PMKISAN': 'AGRI001', 'NSAP_OAP': 'SOCSEC001', 'NSP_SCH': 'EDU001', 'PMAY_GR': 'RURAL001'}
SCHEME_COUNTS = {'PMKISAN': 70, 'NSAP_OAP': 50, 'NSP_SCH': 45, 'PMAY_GR': 55}
IIN_LIST      = [b[0] for b in BANKS]

beneficiaries = []
counter = 1
for scheme_code, count in SCHEME_COUNTS.items():
    dept_code = SCHEME_DEPT[scheme_code]
    for _ in range(count):
        state    = random.choice(STATE_CODES)
        num      = str(counter).zfill(7)
        memberid = f"{state}{num}"
        counter += 1
        name     = f"{random.choice(FIRST)} {random.choice(LAST)}"
        aadhaar  = ''.join(random.choices('0123456789', k=12))
        account  = ''.join(random.choices('0123456789', k=12))
        iin      = random.choice(IIN_LIST)
        beneficiaries.append((memberid, name, aadhaar, account, iin, scheme_code, dept_code))

cur.executemany(
    """INSERT INTO beneficiary_list
       (memberid, beneficiary_name, aadhaar_number, account_number,
        iin_number, scheme_code, dept_code)
       VALUES (%s, %s, %s, %s, %s, %s, %s)""",
    beneficiaries,
)
print(f"Inserted {len(beneficiaries)} beneficiaries.")


# ── 6. Batches + records ──────────────────────────────────────────────────────

SCHEME_AMOUNT = {
    'PMKISAN':  200000,   # ₹2,000 per installment
    'NSAP_OAP':  60000,   # ₹600/month pension
    'NSP_SCH':  500000,   # ₹5,000 scholarship
    'PMAY_GR':  4000000,  # ₹40,000 housing instalment
}
SCHEME_USER = {
    'PMKISAN':  'NACH00000001',
    'NSAP_OAP': 'NACH00000001',
    'NSP_SCH':  'NACH00000002',
    'PMAY_GR':  'NACH00000002',
}

BATCH_CONFIGS = [
    # (scheme, financial_year, installment, batch_date)
    ('PMKISAN',  '2425', 1, datetime(2024,  6, 15)),
    ('PMKISAN',  '2425', 2, datetime(2024, 12, 10)),
    ('PMKISAN',  '2526', 1, datetime(2025,  6, 20)),
    ('NSAP_OAP', '2425', 1, datetime(2024,  5, 20)),
    ('NSAP_OAP', '2425', 2, datetime(2024, 11, 18)),
    ('NSAP_OAP', '2526', 1, datetime(2025,  5, 25)),
    ('NSP_SCH',  '2425', 1, datetime(2024,  9,  5)),
    ('NSP_SCH',  '2526', 1, datetime(2025,  9, 10)),
    ('PMAY_GR',  '2425', 1, datetime(2024,  8, 12)),
    ('PMAY_GR',  '2526', 1, datetime(2025,  8, 15)),
]

FAIL_CODES = ['01', '02', '03', '05', '06', '07', '08', '09']

input_records    = []
response_records = []

for scheme_code, fy, inst_num, batch_date in BATCH_CONFIGS:
    dept_code  = SCHEME_DEPT[scheme_code]
    batch_id   = f"BATCH_{scheme_code}_{fy}_INST{inst_num:02d}"
    user_num   = SCHEME_USER[scheme_code]
    amt_paisa  = SCHEME_AMOUNT[scheme_code]

    scheme_bens = [b for b in beneficiaries if b[5] == scheme_code]
    total_amt   = len(scheme_bens) * amt_paisa

    sftp_time     = batch_date + timedelta(hours=2)
    response_time = batch_date + timedelta(hours=5)

    if batch_date < datetime(2025, 1, 1):
        status = 'COMPLETED'
    elif batch_date < datetime(2025, 7, 1):
        status = 'RESPONSE_RECEIVED'
    else:
        status = random.choice(['SFTP_SENT', 'PENDING'])

    cur.execute("""
        INSERT INTO requestlog
        (batch_id, dept_code, scheme_code, financial_year, installment_number,
         total_records, total_amount_paisa, status, sftp_sent_at, response_received_at, created_at)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, (
        batch_id, dept_code, scheme_code, fy, inst_num,
        len(scheme_bens), total_amt, status,
        sftp_time     if status != 'PENDING'                         else None,
        response_time if status in ('RESPONSE_RECEIVED', 'COMPLETED') else None,
        batch_date,
    ))

    cur.execute("""
        INSERT INTO upload_file_path
        (batch_id, input_file_path, response_file_path, upload_status, uploaded_at, created_at)
        VALUES (%s,%s,%s,%s,%s,%s)
    """, (
        batch_id,
        f"/apbs/input/{batch_id}.txt",
        f"/apbs/response/{batch_id}_resp.txt" if status in ('RESPONSE_RECEIVED', 'COMPLETED') else None,
        'UPLOADED' if status != 'PENDING' else 'PENDING',
        sftp_time if status != 'PENDING' else None,
        batch_date,
    ))

    cur.execute("""
        INSERT INTO apbs_input_headers
        (batch_id, scheme_code, user_number, financial_year,
         installment_number, total_records, total_amount_paisa, created_at)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
    """, (batch_id, scheme_code, user_num, fy, inst_num, len(scheme_bens), total_amt, batch_date))

    for memberid, name, aadhaar, account, iin, sch, dept in scheme_bens:
        # join key: TRIM(user_credit_reference) = 'T' || substring(memberid FROM 3)
        ucr = 'T' + memberid[2:]
        input_records.append((
            batch_id, memberid, ucr, aadhaar, account, iin,
            scheme_code, fy, inst_num, amt_paisa,
        ))

    if status in ('RESPONSE_RECEIVED', 'COMPLETED'):
        settle_date  = (response_time).strftime('%d%m%Y')
        success_ct   = 0
        failure_ct   = 0
        for memberid, *_ in scheme_bens:
            ucr = 'T' + memberid[2:]
            if random.random() < 0.82:
                response_records.append((batch_id, ucr, '1', None,                         settle_date))
                success_ct += 1
            else:
                response_records.append((batch_id, ucr, '0', random.choice(FAIL_CODES), None))
                failure_ct += 1

        cur.execute("""
            INSERT INTO apbs_response_headers
            (batch_id, response_date, total_records, success_count, failure_count, created_at)
            VALUES (%s,%s,%s,%s,%s,%s)
        """, (batch_id, settle_date, len(scheme_bens), success_ct, failure_ct, response_time))

cur.executemany("""
    INSERT INTO apbs_input_records
    (batch_id, memberid, user_credit_reference, aadhaar_number, account_number,
     iin_number, scheme_code, financial_year, installment_number, amount_in_paisa)
    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
""", input_records)

cur.executemany("""
    INSERT INTO apbs_response_records
    (batch_id, user_credit_reference, reserved_flag_status, reason_code, settlement_date)
    VALUES (%s,%s,%s,%s,%s)
""", response_records)


# ── 7. Login audit logs ───────────────────────────────────────────────────────

dept_codes = [d[0] for d in DEPTS]
login_logs = []
for _ in range(120):
    dept      = random.choice(dept_codes)
    login_dt  = datetime.now() - timedelta(days=random.randint(1, 180), hours=random.randint(0, 23))
    ip        = f"192.168.{random.randint(1,5)}.{random.randint(10, 250)}"
    status    = 'SUCCESS' if random.random() > 0.1 else 'FAILED'
    login_logs.append((dept, login_dt, ip, status))

cur.executemany(
    "INSERT INTO register.login_log (dept_code, login_time, ip_address, status) VALUES (%s,%s,%s,%s)",
    login_logs,
)

conn.close()

print(f"Done! Summary:")
print(f"  Beneficiaries    : {len(beneficiaries)}")
print(f"  Batches          : {len(BATCH_CONFIGS)}")
print(f"  Input records    : {len(input_records)}")
print(f"  Response records : {len(response_records)}")
print(f"  Login log entries: {len(login_logs)}")
print(f"\nnach_apbs is ready. Add it to QueryBridge:")
print(f"  Host: {PG_HOST}  Port: {PG_PORT}  DB: nach_apbs  User: {PG_USER}")
