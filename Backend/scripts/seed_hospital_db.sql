-- ============================================================
-- Hospital Management Database — Schema & Seed Data
-- Run against a fresh 'hospitaldb' database
-- ============================================================

DROP TABLE IF EXISTS prescriptions CASCADE;
DROP TABLE IF EXISTS appointments  CASCADE;
DROP TABLE IF EXISTS patients      CASCADE;
DROP TABLE IF EXISTS doctors       CASCADE;
DROP TABLE IF EXISTS departments   CASCADE;

-- ── Departments ───────────────────────────────────────────
CREATE TABLE departments (
    dept_id      SERIAL PRIMARY KEY,
    name         VARCHAR(100) NOT NULL,
    building     VARCHAR(50),
    floor        INTEGER
);

-- ── Doctors ───────────────────────────────────────────────
CREATE TABLE doctors (
    doctor_id    SERIAL PRIMARY KEY,
    name         VARCHAR(100) NOT NULL,
    email        VARCHAR(120) UNIQUE NOT NULL,
    specialty    VARCHAR(100) NOT NULL,
    dept_id      INTEGER NOT NULL REFERENCES departments(dept_id),
    consultation_fee NUMERIC(8,2) NOT NULL
);

-- ── Patients ──────────────────────────────────────────────
CREATE TABLE patients (
    patient_id   SERIAL PRIMARY KEY,
    name         VARCHAR(100) NOT NULL,
    gender       VARCHAR(10) CHECK (gender IN ('Male', 'Female', 'Other')),
    age          INTEGER CHECK (age BETWEEN 0 AND 120),
    city         VARCHAR(100),
    blood_group  VARCHAR(5)
);

-- ── Appointments ──────────────────────────────────────────
CREATE TABLE appointments (
    appointment_id   SERIAL PRIMARY KEY,
    patient_id       INTEGER NOT NULL REFERENCES patients(patient_id),
    doctor_id        INTEGER NOT NULL REFERENCES doctors(doctor_id),
    appointment_date DATE NOT NULL,
    status           VARCHAR(20) DEFAULT 'Scheduled' CHECK (status IN ('Scheduled', 'Completed', 'Cancelled')),
    visit_type       VARCHAR(20) CHECK (visit_type IN ('First Time', 'Follow-up'))
);

-- ── Prescriptions ─────────────────────────────────────────
CREATE TABLE prescriptions (
    prescription_id  SERIAL PRIMARY KEY,
    appointment_id   INTEGER NOT NULL REFERENCES appointments(appointment_id) ON DELETE CASCADE,
    medication       VARCHAR(150) NOT NULL,
    dosage           VARCHAR(50) NOT NULL,
    duration_days    INTEGER NOT NULL,
    instructions     TEXT
);

-- ── Seed Departments ──────────────────────────────────────
INSERT INTO departments (name, building, floor) VALUES
    ('Cardiology',       'Wing A', 3),
    ('Pediatrics',       'Wing B', 1),
    ('Neurology',        'Wing A', 4),
    ('Orthopedics',      'Wing C', 2),
    ('Dermatology',      'Wing B', 2),
    ('General Medicine', 'Wing D', 1);

-- ── Seed Doctors ──────────────────────────────────────────
INSERT INTO doctors (name, email, specialty, dept_id, consultation_fee) VALUES
    ('Dr. Anil Mehta',      'anil.mehta@hospital.com',      'Cardiologist',   1, 800.00),
    ('Dr. Priya Sharma',    'priya.sharma@hospital.com',    'Pediatrician',   2, 500.00),
    ('Dr. Suresh Nair',     'suresh.nair@hospital.com',     'Neurologist',    3, 1000.00),
    ('Dr. Anita Das',       'anita.das@hospital.com',       'Orthopedist',    4, 600.00),
    ('Dr. Rohan Gupta',     'rohan.gupta@hospital.com',     'Dermatologist',  5, 450.00),
    ('Dr. Sunita Devi',     'sunita.devi@hospital.com',     'Physician',      6, 400.00),
    ('Dr. Vikram Patel',    'vikram.patel@hospital.com',    'Cardiologist',   1, 900.00),
    ('Dr. Ananya Roy',      'ananya.roy@hospital.com',      'Pediatrician',   2, 550.00);

-- ── Seed Patients ─────────────────────────────────────────
INSERT INTO patients (name, gender, age, city, blood_group) VALUES
    ('Aarav Sharma',   'Male',   34, 'Agartala', 'O+'),
    ('Neha Verma',     'Female', 27, 'Agartala', 'A+'),
    ('Rohan Das',      'Male',   45, 'Dharmanagar', 'B+'),
    ('Pooja Singh',    'Female',  8, 'Udaipur',  'AB+'),
    ('Vikram Patel',   'Male',   62, 'Kailashahar', 'O-'),
    ('Ananya Roy',     'Female', 19, 'Agartala', 'A-'),
    ('Kiran Kumar',    'Male',   55, 'Udaipur',  'B-'),
    ('Shreya Nair',    'Female', 31, 'Dharmanagar', 'O+'),
    ('Rahul Krishnan', 'Male',    4, 'Agartala', 'A+'),
    ('Swati Joshi',    'Female', 70, 'Kailashahar', 'AB-');

-- ── Seed Appointments ─────────────────────────────────────
INSERT INTO appointments (patient_id, doctor_id, appointment_date, status, visit_type) VALUES
    (1, 1, '2026-07-01', 'Completed', 'First Time'),
    (1, 1, '2026-07-10', 'Scheduled', 'Follow-up'),
    (2, 5, '2026-07-02', 'Completed', 'First Time'),
    (3, 3, '2026-07-03', 'Completed', 'First Time'),
    (4, 2, '2026-07-04', 'Completed', 'First Time'),
    (5, 7, '2026-07-05', 'Cancelled', 'First Time'),
    (6, 6, '2026-07-06', 'Completed', 'First Time'),
    (7, 4, '2026-07-07', 'Completed', 'First Time'),
    (8, 8, '2026-07-08', 'Completed', 'First Time'),
    (9, 2, '2026-07-09', 'Scheduled', 'First Time'),
    (10, 3, '2026-07-11', 'Scheduled', 'First Time');

-- ── Seed Prescriptions ────────────────────────────────────
INSERT INTO prescriptions (appointment_id, medication, dosage, duration_days, instructions) VALUES
    (1, 'Aspirin', '75mg once daily', 30, 'Take after breakfast'),
    (3, 'Betnovate Cream', 'Apply twice daily', 7, 'For external use only'),
    (4, 'Levetiracetam', '500mg twice daily', 60, 'Do not skip doses'),
    (5, 'Paracetamol Syrup', '5ml thrice daily', 3, 'Give after meals if fever > 100F'),
    (7, 'Cetirizine', '10mg once daily at night', 10, 'May cause drowsiness'),
    (8, 'Calcium carbonate', '500mg once daily', 30, 'Take with water after lunch');
