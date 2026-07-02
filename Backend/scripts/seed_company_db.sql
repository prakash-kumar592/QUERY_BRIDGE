-- ============================================================
-- TechCorp Company Database — Schema + 500-Employee Seed
-- Run against a fresh 'companydb' database
-- ============================================================

DROP TABLE IF EXISTS employee_projects   CASCADE;
DROP TABLE IF EXISTS projects            CASCADE;
DROP TABLE IF EXISTS employees           CASCADE;
DROP TABLE IF EXISTS departments         CASCADE;

-- ── Departments ───────────────────────────────────────────
CREATE TABLE departments (
    department_id   SERIAL PRIMARY KEY,
    name            VARCHAR(100)   NOT NULL,
    location        VARCHAR(100),
    annual_budget   NUMERIC(15,2),
    head_count      INTEGER DEFAULT 0
);

-- ── Employees ─────────────────────────────────────────────
CREATE TABLE employees (
    employee_id   SERIAL PRIMARY KEY,
    emp_code      VARCHAR(10)   UNIQUE NOT NULL,
    first_name    VARCHAR(50)   NOT NULL,
    last_name     VARCHAR(50)   NOT NULL,
    email         VARCHAR(120)  UNIQUE NOT NULL,
    phone         VARCHAR(20),
    department_id INTEGER       NOT NULL REFERENCES departments(department_id),
    job_title     VARCHAR(100)  NOT NULL,
    job_level     VARCHAR(20)   NOT NULL
                  CHECK (job_level IN ('intern','junior','mid','senior','lead','manager','director','c_level')),
    salary        NUMERIC(10,2) NOT NULL,
    hire_date     DATE          NOT NULL,
    status        VARCHAR(20)   DEFAULT 'active'
                  CHECK (status IN ('active','inactive','on_leave')),
    gender        VARCHAR(10),
    age           INTEGER       CHECK (age BETWEEN 18 AND 65),
    manager_id    INTEGER       REFERENCES employees(employee_id)
);

-- ── Projects ──────────────────────────────────────────────
CREATE TABLE projects (
    project_id    SERIAL PRIMARY KEY,
    name          VARCHAR(150)  NOT NULL,
    department_id INTEGER       REFERENCES departments(department_id),
    status        VARCHAR(20)   DEFAULT 'active'
                  CHECK (status IN ('planning','active','completed','on_hold')),
    start_date    DATE,
    deadline      DATE,
    budget        NUMERIC(12,2),
    actual_cost   NUMERIC(12,2) DEFAULT 0
);

-- ── Employee ↔ Project assignments ────────────────────────
CREATE TABLE employee_projects (
    employee_id     INTEGER REFERENCES employees(employee_id) ON DELETE CASCADE,
    project_id      INTEGER REFERENCES projects(project_id)   ON DELETE CASCADE,
    role            VARCHAR(50),
    hours_allocated INTEGER DEFAULT 0,
    PRIMARY KEY (employee_id, project_id)
);

-- ── Static department data ─────────────────────────────────
INSERT INTO departments (name, location, annual_budget) VALUES
    ('Engineering',        'Block A, Floor 3', 8000000.00),
    ('Human Resources',    'Block B, Floor 1',  900000.00),
    ('Finance',            'Block B, Floor 2', 1400000.00),
    ('Marketing',          'Block C, Floor 1', 1600000.00),
    ('Sales',              'Block C, Floor 2', 3000000.00),
    ('Operations',         'Block A, Floor 1', 2000000.00),
    ('Legal',              'Block D, Floor 1', 1100000.00),
    ('Product Management', 'Block A, Floor 4',  700000.00),
    ('Data Science',       'Block A, Floor 3', 1300000.00),
    ('Customer Support',   'Block D, Floor 2',  800000.00);

-- ── Seed 500 employees ────────────────────────────────────
DO $$
DECLARE
  male_names   TEXT[] := ARRAY[
    'Aarav','Arjun','Ravi','Kunal','Vikram','Rahul','Amit','Suresh','Nitin','Deepak',
    'Rajesh','Manish','Sanjay','Ajay','Vijay','Rohan','Kabir','Dev','Yash','Harsh',
    'Aditya','Karan','Pranav','Varun','Siddharth','Mohit','Gaurav','Akash','Tushar','Piyush'
  ];
  female_names TEXT[] := ARRAY[
    'Priya','Ananya','Sneha','Kavya','Meera','Pooja','Divya','Riya','Nisha','Isha',
    'Shreya','Komal','Neha','Sonal','Swati','Ankita','Pallavi','Sunita','Geeta','Lata',
    'Rekha','Usha','Seema','Nidhi','Tanvi','Kriti','Preeti','Monika','Jyoti','Archana'
  ];
  last_names TEXT[] := ARRAY[
    'Sharma','Patel','Singh','Kumar','Gupta','Verma','Agarwal','Joshi','Shah','Mehta',
    'Reddy','Nair','Pillai','Iyer','Rao','Das','Banerjee','Ghosh','Bose','Chatterjee',
    'Mishra','Pandey','Tiwari','Srivastava','Dubey','Saxena','Malhotra','Kapoor','Chopra','Sethi'
  ];

  -- Job titles per department
  eng_titles   TEXT[] := ARRAY['Junior Software Engineer','Software Engineer','Senior Software Engineer',
                                 'Lead Engineer','Engineering Manager','DevOps Engineer',
                                 'QA Engineer','Backend Engineer','Frontend Engineer','System Architect'];
  hr_titles    TEXT[] := ARRAY['HR Coordinator','HR Specialist','Senior HR Specialist',
                                 'HR Manager','Recruitment Lead','Payroll Officer','Training Coordinator'];
  fin_titles   TEXT[] := ARRAY['Junior Accountant','Accountant','Senior Accountant',
                                 'Finance Manager','Financial Analyst','Tax Specialist','Audit Manager'];
  mkt_titles   TEXT[] := ARRAY['Marketing Coordinator','Marketing Specialist','Senior Marketing Specialist',
                                 'Marketing Manager','Content Writer','SEO Analyst','Brand Manager'];
  sales_titles TEXT[] := ARRAY['Sales Coordinator','Sales Executive','Senior Sales Executive',
                                 'Sales Manager','Business Development Executive','Account Manager','Regional Sales Head'];
  ops_titles   TEXT[] := ARRAY['Operations Coordinator','Operations Analyst','Senior Operations Analyst',
                                 'Operations Manager','Supply Chain Coordinator','Logistics Manager'];
  legal_titles TEXT[] := ARRAY['Legal Assistant','Legal Counsel','Senior Legal Counsel',
                                 'Legal Manager','Compliance Officer'];
  pm_titles    TEXT[] := ARRAY['Product Analyst','Product Manager','Senior Product Manager',
                                 'Product Director','UX Designer'];
  ds_titles    TEXT[] := ARRAY['Data Analyst','Senior Data Analyst','Data Scientist',
                                 'Senior Data Scientist','ML Engineer','Data Science Manager'];
  cs_titles    TEXT[] := ARRAY['Support Specialist','Senior Support Specialist','Support Lead',
                                 'Customer Success Manager','Support Manager'];

  i           INTEGER;
  fname       TEXT;
  lname       TEXT;
  emp_code    TEXT;
  email_addr  TEXT;
  dept_id     INTEGER;
  job_title   TEXT;
  job_level   TEXT;
  salary      NUMERIC;
  hire_dt     DATE;
  emp_status  TEXT;
  gender_val  TEXT;
  age_val     INTEGER;
  title_idx   INTEGER;
  titles_arr  TEXT[];
  title_count INTEGER;
  phone_val   TEXT;

BEGIN
  FOR i IN 1..500 LOOP

    -- Gender & first name (alternating)
    IF i % 2 = 0 THEN
      gender_val := 'Female';
      fname := female_names[((i / 2 - 1) % 30) + 1];
    ELSE
      gender_val := 'Male';
      fname := male_names[(((i - 1) / 2) % 30) + 1];
    END IF;

    lname      := last_names[((i - 1) % 30) + 1];
    emp_code   := 'EMP' || LPAD(i::TEXT, 4, '0');
    email_addr := LOWER(fname) || '.' || LOWER(lname) || i::TEXT || '@techcorp.in';
    phone_val  := '+91-' || (9000000000 + i * 97)::BIGINT::TEXT;

    -- Department distribution totaling 500
    -- Eng:120  Support:80  Sales:70  Ops:60  Fin:40  Mkt:40  HR:35  DS:30  PM:15  Legal:10
    IF    i <=  120 THEN dept_id := 1;  titles_arr := eng_titles;
    ELSIF i <=  200 THEN dept_id := 10; titles_arr := cs_titles;
    ELSIF i <=  270 THEN dept_id := 5;  titles_arr := sales_titles;
    ELSIF i <=  330 THEN dept_id := 6;  titles_arr := ops_titles;
    ELSIF i <=  370 THEN dept_id := 3;  titles_arr := fin_titles;
    ELSIF i <=  410 THEN dept_id := 4;  titles_arr := mkt_titles;
    ELSIF i <=  445 THEN dept_id := 2;  titles_arr := hr_titles;
    ELSIF i <=  475 THEN dept_id := 9;  titles_arr := ds_titles;
    ELSIF i <=  490 THEN dept_id := 8;  titles_arr := pm_titles;
    ELSE                 dept_id := 7;  titles_arr := legal_titles;
    END IF;

    title_count := array_length(titles_arr, 1);
    title_idx   := ((i - 1) % title_count) + 1;
    job_title   := titles_arr[title_idx];

    -- Level & salary based on the actual title text (not position)
    IF job_title ILIKE '%junior%' OR job_title ILIKE '%coordinator%' OR job_title ILIKE '%assistant%' THEN
      job_level := 'junior';
      salary    := 350000 + ((i * 13) % 100000);
    ELSIF job_title ILIKE '%senior%' OR job_title ILIKE '%specialist%' OR job_title ILIKE '%analyst%'
       OR job_title ILIKE '%engineer%' OR job_title ILIKE '%counsel%' OR job_title ILIKE '%designer%'
       OR job_title ILIKE '%architect%' OR job_title ILIKE '%scientist%' OR job_title ILIKE '%officer%'
       OR job_title ILIKE '%executive%' OR job_title ILIKE '%writer%' THEN
      job_level := 'mid';
      salary    := 600000 + ((i * 17) % 200000);
    ELSIF job_title ILIKE '%lead%' OR job_title ILIKE '%head%' THEN
      job_level := 'lead';
      salary    := 1200000 + ((i * 23) % 300000);
    ELSIF job_title ILIKE '%manager%' THEN
      job_level := 'manager';
      salary    := 1600000 + ((i * 29) % 400000);
    ELSIF job_title ILIKE '%director%' OR job_title ILIKE '%vp%' THEN
      job_level := 'director';
      salary    := 2200000 + ((i * 31) % 500000);
    ELSE
      job_level := 'mid';
      salary    := 700000 + ((i * 19) % 150000);
    END IF;

    -- Hire date: spread across last 10 years
    hire_dt := CURRENT_DATE - ((i * 7 + 30) % 3650)::INTEGER;

    -- Status: 90% active, 5% on_leave, 5% inactive
    emp_status := CASE
      WHEN i % 20 = 0 THEN 'inactive'
      WHEN i % 15 = 0 THEN 'on_leave'
      ELSE 'active'
    END;

    -- Age: 22–61 spread
    age_val := 22 + ((i * 3 + 7) % 40);

    INSERT INTO employees
      (emp_code, first_name, last_name, email, phone,
       department_id, job_title, job_level, salary,
       hire_date, status, gender, age)
    VALUES
      (emp_code, fname, lname, email_addr, phone_val,
       dept_id, job_title, job_level, salary,
       hire_dt, emp_status, gender_val, age_val);

  END LOOP;

  RAISE NOTICE 'Inserted 500 employees.';
END;
$$;

-- ── Assign managers (first manager-level employee in each dept) ───
DO $$
DECLARE
  mgr_id  INTEGER;
  d       INTEGER;
BEGIN
  FOR d IN 1..10 LOOP
    SELECT employee_id INTO mgr_id
      FROM employees
     WHERE department_id = d AND job_level IN ('manager','director','c_level')
     ORDER BY employee_id LIMIT 1;

    IF mgr_id IS NOT NULL THEN
      UPDATE employees
         SET manager_id = mgr_id
       WHERE department_id = d
         AND employee_id  != mgr_id
         AND manager_id IS NULL;
    END IF;
  END LOOP;
  RAISE NOTICE 'Managers assigned.';
END;
$$;

-- ── Projects (20 realistic ones) ──────────────────────────
INSERT INTO projects (name, department_id, status, start_date, deadline, budget, actual_cost) VALUES
  ('Cloud Migration Initiative',     1, 'active',    '2025-01-15', '2026-06-30', 15000000,  7800000),
  ('Mobile App v3.0',                1, 'active',    '2025-03-01', '2025-12-31',  8000000,  4200000),
  ('HR Portal Redesign',             2, 'completed', '2024-06-01', '2025-01-31',  2000000,  1950000),
  ('Annual Statutory Audit 2025',    3, 'active',    '2025-04-01', '2025-08-30',  1500000,   600000),
  ('Q3 Brand Campaign',              4, 'active',    '2025-07-01', '2025-09-30',  5000000,  1200000),
  ('Enterprise Sales Expansion',     5, 'active',    '2025-01-01', '2025-12-31', 20000000, 12000000),
  ('Warehouse Automation Phase 1',   6, 'planning',  '2025-09-01', '2026-03-31', 30000000,        0),
  ('Legal Compliance Framework',     7, 'active',    '2025-02-01', '2025-10-31',  4000000,  2800000),
  ('Product Roadmap 2026',           8, 'active',    '2025-06-01', '2025-11-30',  1000000,   450000),
  ('Customer Churn Prediction Model',9, 'active',    '2025-04-01', '2025-10-31',  6000000,  3100000),
  ('Support Ticket System Upgrade', 10, 'active',    '2025-05-01', '2025-09-30',  2500000,  1800000),
  ('API Gateway Overhaul',           1, 'on_hold',   '2025-03-01', '2025-12-31',  7000000,  1500000),
  ('Talent Acquisition Drive 2025',  2, 'active',    '2025-07-01', '2025-12-31',  3000000,   900000),
  ('Cost Reduction Analysis',        3, 'completed', '2024-11-01', '2025-03-31',   800000,   750000),
  ('Brand Identity Refresh',         4, 'planning',  '2025-10-01', '2026-02-28',  3500000,        0),
  ('International Sales Push',       5, 'active',    '2025-06-01', '2025-12-31', 15000000,  6000000),
  ('ERP Implementation',             6, 'active',    '2025-01-01', '2026-01-31', 50000000, 28000000),
  ('AI Recommendation Engine',       9, 'active',    '2025-05-01', '2026-01-31',  9000000,  4000000),
  ('Customer Feedback Platform',    10, 'completed', '2024-09-01', '2025-02-28',  1800000,  1750000),
  ('Security & Compliance Audit',    7, 'active',    '2025-07-01', '2025-10-31',  2000000,   800000);

-- ── Assign some employees to projects ─────────────────────
DO $$
DECLARE
  proj    RECORD;
  emp_id  INTEGER;
  roles   TEXT[] := ARRAY['Developer','Reviewer','Lead','Analyst','Coordinator','Tester','Consultant'];
  r       INTEGER := 0;
BEGIN
  FOR proj IN SELECT project_id, department_id FROM projects LOOP
    FOR emp_id IN
      SELECT employee_id FROM employees
       WHERE department_id = proj.department_id
         AND status = 'active'
       ORDER BY employee_id
       LIMIT 15
    LOOP
      r := r + 1;
      INSERT INTO employee_projects (employee_id, project_id, role, hours_allocated)
      VALUES (emp_id, proj.project_id, roles[(r % 7) + 1], 20 + (r % 120))
      ON CONFLICT DO NOTHING;
    END LOOP;
  END LOOP;
  RAISE NOTICE 'Project assignments done.';
END;
$$;

-- ── Update head counts ─────────────────────────────────────
UPDATE departments d
   SET head_count = (
     SELECT COUNT(*) FROM employees e
      WHERE e.department_id = d.department_id
        AND e.status = 'active'
   );

SELECT 'Company database seeded: ' || COUNT(*) || ' employees.' AS result FROM employees;
