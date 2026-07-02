import random
import psycopg2
from dotenv import load_dotenv
import os

load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

conn = psycopg2.connect(
    host=os.getenv('PG_HOST', '127.0.0.1'),
    port=os.getenv('PG_PORT', '5432'),
    dbname='querybridge',
    user=os.getenv('PG_USER', 'postgres'),
    password=os.getenv('PG_PASSWORD'),
)
cur = conn.cursor()

cur.execute("DROP TABLE IF EXISTS placements;")
cur.execute("""
CREATE TABLE placements (
    id SERIAL PRIMARY KEY,
    student_name  VARCHAR(100),
    roll_no       VARCHAR(20),
    branch        VARCHAR(50),
    company       VARCHAR(100),
    package_lpa   NUMERIC(5,2),
    placement_type VARCHAR(20),
    year          INTEGER
);
""")

FIRST_NAMES = [
    'Rahul','Priya','Amit','Sneha','Rohit','Anjali','Vikram','Neha','Arjun','Divya',
    'Kiran','Saurav','Pooja','Manish','Riya','Deepak','Swati','Nikhil','Shreya','Aakash',
    'Tanvi','Gaurav','Meera','Vishal','Ananya','Rajesh','Kavya','Suresh','Pallavi','Mohit',
    'Nidhi','Aman','Rekha','Varun','Simran','Abhinav','Kritika','Harsh','Ankita','Shubham',
    'Preeti','Yash','Rashmi','Rohan','Sonal','Abhishek','Tanya','Naveen','Payal','Kartik',
]

LAST_NAMES = [
    'Sharma','Mehta','Singh','Das','Kumar','Roy','Nair','Gupta','Bose','Verma',
    'Patel','Rao','Joshi','Iyer','Mishra','Chatterjee','Reddy','Pillai','Shah','Tiwari',
    'Banerjee','Saxena','Chaudhary','Pandey','Dubey','Kapoor','Malhotra','Sinha','Ghosh','Jain',
]

BRANCHES = {
    'CSE': ('CS', 120),
    'ECE': ('EC', 100),
    'ME':  ('ME', 90),
    'CE':  ('CE', 80),
    'EE':  ('EE', 70),
    'IT':  ('IT', 60),
}

COMPANIES = [
    ('Google',         42.00, 'On-Campus'),
    ('Microsoft',      35.00, 'On-Campus'),
    ('Amazon',         36.00, 'On-Campus'),
    ('Flipkart',       22.00, 'On-Campus'),
    ('Infosys',        10.00, 'On-Campus'),
    ('TCS',             7.00, 'On-Campus'),
    ('Wipro',           6.50, 'On-Campus'),
    ('Cognizant',       7.50, 'On-Campus'),
    ('HCL',             6.00, 'On-Campus'),
    ('Qualcomm',       28.00, 'On-Campus'),
    ('Intel',          30.00, 'On-Campus'),
    ('Samsung R&D',    25.00, 'On-Campus'),
    ('Tata Motors',    12.00, 'On-Campus'),
    ('L&T',            11.50, 'On-Campus'),
    ('Siemens',        14.00, 'On-Campus'),
    ('BHEL',            8.50, 'On-Campus'),
    ('NTPC',            9.00, 'On-Campus'),
    ('Accenture',       8.00, 'On-Campus'),
    ('Capgemini',       7.00, 'On-Campus'),
    ('Deloitte',       11.00, 'On-Campus'),
    ('Goldman Sachs',  32.00, 'On-Campus'),
    ('JP Morgan',      28.00, 'On-Campus'),
    ('Oracle',         18.00, 'On-Campus'),
    ('Adobe',          24.00, 'On-Campus'),
    ('Zomato',         16.00, 'Off-Campus'),
    ('Swiggy',         14.00, 'Off-Campus'),
    ('Paytm',          12.00, 'Off-Campus'),
    ('Ola',            13.00, 'Off-Campus'),
    ('DRDO',           10.00, 'On-Campus'),
    ('ISRO',           11.00, 'On-Campus'),
]

# Which companies recruit from which branches
BRANCH_COMPANIES = {
    'CSE': ['Google','Microsoft','Amazon','Flipkart','Infosys','TCS','Wipro','Cognizant',
            'HCL','Accenture','Capgemini','Deloitte','Goldman Sachs','JP Morgan','Oracle',
            'Adobe','Zomato','Swiggy','Paytm','Ola'],
    'IT':  ['Infosys','TCS','Wipro','Cognizant','HCL','Accenture','Capgemini','Amazon',
            'Flipkart','Oracle','Deloitte','Paytm'],
    'ECE': ['Qualcomm','Intel','Samsung R&D','Infosys','TCS','Wipro','DRDO','ISRO',
            'HCL','Cognizant','Accenture'],
    'EE':  ['Siemens','BHEL','NTPC','L&T','Tata Motors','DRDO','ISRO','Wipro','HCL'],
    'ME':  ['Tata Motors','L&T','Siemens','BHEL','NTPC','DRDO','ISRO','Accenture'],
    'CE':  ['L&T','NTPC','BHEL','Accenture','TCS','Wipro','Deloitte'],
}

company_map = {c[0]: c for c in COMPANIES}

records = []
used_rolls = set()
used_names = set()

for branch, (code, total_students) in BRANCHES.items():
    placed_count = int(total_students * random.uniform(0.55, 0.75))
    available_companies = BRANCH_COMPANIES[branch]

    for i in range(placed_count):
        year_batch = random.choice([2022, 2023, 2024])
        roll = f"{code}{str(year_batch)[-2:]}{str(i+1).zfill(3)}"
        while roll in used_rolls:
            roll = f"{code}{str(year_batch)[-2:]}{str(random.randint(1,999)).zfill(3)}"
        used_rolls.add(roll)

        name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
        company_name = random.choice(available_companies)
        comp = company_map[company_name]

        # Add small random variation to package (±10%)
        package = round(comp[1] * random.uniform(0.92, 1.10), 2)

        records.append((name, roll, branch, company_name, package, comp[2], year_batch))

random.shuffle(records)

cur.executemany("""
    INSERT INTO placements (student_name, roll_no, branch, company, package_lpa, placement_type, year)
    VALUES (%s, %s, %s, %s, %s, %s, %s)
""", records)

conn.commit()
cur.close()
conn.close()

print(f"Done. Inserted {len(records)} placement records.")
