-- Migration 000: NIT Agartala academic demo schema + seed data
-- This creates the 10 tables that the AI already knows about (from llm.py)
-- and inserts realistic sample data to query against.
-- Safe to re-run: CREATE TABLE IF NOT EXISTS + inserts only when table is empty.

-- ─── Tables ───────────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS institutes (
    institute_id     SERIAL PRIMARY KEY,
    name             VARCHAR(200) NOT NULL,
    short_name       VARCHAR(20)  NOT NULL,
    city             VARCHAR(100) NOT NULL,
    state            VARCHAR(100) NOT NULL,
    established_year INTEGER      NOT NULL,
    institute_type   VARCHAR(50)  NOT NULL,
    website          VARCHAR(200)
);

CREATE TABLE IF NOT EXISTS departments (
    department_id SERIAL PRIMARY KEY,
    institute_id  INTEGER      NOT NULL REFERENCES institutes(institute_id),
    code          VARCHAR(10)  NOT NULL,
    name          VARCHAR(150) NOT NULL,
    building      VARCHAR(100),
    hod_name      VARCHAR(120)
);

CREATE TABLE IF NOT EXISTS programs (
    program_id     SERIAL PRIMARY KEY,
    department_id  INTEGER      NOT NULL REFERENCES departments(department_id),
    degree         VARCHAR(20)  NOT NULL,
    name           VARCHAR(150) NOT NULL,
    duration_years INTEGER      NOT NULL DEFAULT 4,
    total_seats    INTEGER      NOT NULL DEFAULT 60
);

CREATE TABLE IF NOT EXISTS professors (
    professor_id  SERIAL PRIMARY KEY,
    department_id INTEGER      NOT NULL REFERENCES departments(department_id),
    name          VARCHAR(120) NOT NULL,
    designation   VARCHAR(80)  NOT NULL,
    email         VARCHAR(200) UNIQUE NOT NULL,
    specialization VARCHAR(200),
    office_room   VARCHAR(50),
    joining_year  INTEGER
);

CREATE TABLE IF NOT EXISTS students (
    student_id     VARCHAR(20)  PRIMARY KEY,
    program_id     INTEGER      NOT NULL REFERENCES programs(program_id),
    roll_no        VARCHAR(20)  UNIQUE NOT NULL,
    name           VARCHAR(120) NOT NULL,
    gender         VARCHAR(10),
    admission_year INTEGER      NOT NULL,
    current_year   INTEGER      NOT NULL DEFAULT 1,
    section        VARCHAR(5)   NOT NULL DEFAULT 'A',
    email          VARCHAR(200) UNIQUE NOT NULL,
    cgpa           NUMERIC(4,2) CHECK (cgpa BETWEEN 0 AND 10)
);

CREATE TABLE IF NOT EXISTS courses (
    course_id     VARCHAR(20)  PRIMARY KEY,
    department_id INTEGER      NOT NULL REFERENCES departments(department_id),
    course_code   VARCHAR(20)  NOT NULL,
    title         VARCHAR(200) NOT NULL,
    credits       INTEGER      NOT NULL DEFAULT 3,
    semester      INTEGER      NOT NULL
);

CREATE TABLE IF NOT EXISTS class_sections (
    section_id    SERIAL PRIMARY KEY,
    course_id     VARCHAR(20)  NOT NULL REFERENCES courses(course_id),
    professor_id  INTEGER      NOT NULL REFERENCES professors(professor_id),
    academic_year VARCHAR(10)  NOT NULL,
    semester_type VARCHAR(10)  NOT NULL DEFAULT 'ODD',
    section       VARCHAR(5)   NOT NULL DEFAULT 'A',
    room          VARCHAR(50),
    schedule      VARCHAR(200)
);

CREATE TABLE IF NOT EXISTS enrollments (
    enrollment_id    SERIAL PRIMARY KEY,
    student_id       VARCHAR(20) NOT NULL REFERENCES students(student_id),
    section_id       INTEGER     NOT NULL REFERENCES class_sections(section_id),
    attendance_percent NUMERIC(5,2) DEFAULT 0,
    UNIQUE (student_id, section_id)
);

CREATE TABLE IF NOT EXISTS exams (
    exam_id          SERIAL PRIMARY KEY,
    section_id       INTEGER     NOT NULL REFERENCES class_sections(section_id),
    exam_type        VARCHAR(30) NOT NULL,
    exam_date        DATE,
    max_marks        INTEGER     NOT NULL DEFAULT 100,
    weightage_percent INTEGER    NOT NULL DEFAULT 30
);

CREATE TABLE IF NOT EXISTS results (
    result_id      SERIAL PRIMARY KEY,
    enrollment_id  INTEGER NOT NULL REFERENCES enrollments(enrollment_id),
    exam_id        INTEGER NOT NULL REFERENCES exams(exam_id),
    marks_obtained NUMERIC(5,2),
    grade          VARCHAR(5),
    UNIQUE (enrollment_id, exam_id)
);

-- ─── Seed Data (only inserts when tables are empty) ────────────────────────────

DO $$
BEGIN

-- Institutes
IF NOT EXISTS (SELECT 1 FROM institutes LIMIT 1) THEN
    ALTER SEQUENCE institutes_institute_id_seq RESTART WITH 1;
    INSERT INTO institutes (name, short_name, city, state, established_year, institute_type, website) VALUES
    ('National Institute of Technology Agartala', 'NITA', 'Agartala', 'Tripura', 1965, 'NIT', 'https://www.nita.ac.in');
END IF;

-- Departments
IF NOT EXISTS (SELECT 1 FROM departments LIMIT 1) THEN
    ALTER SEQUENCE departments_department_id_seq RESTART WITH 1;
    INSERT INTO departments (institute_id, code, name, building, hod_name) VALUES
    (1, 'CSE', 'Computer Science and Engineering',    'Block A', 'Dr. Rajesh Kumar'),
    (1, 'ECE', 'Electronics and Communication Engineering', 'Block B', 'Dr. Priya Sharma'),
    (1, 'ME',  'Mechanical Engineering',              'Block C', 'Dr. Suresh Nair'),
    (1, 'CE',  'Civil Engineering',                   'Block D', 'Dr. Anita Das'),
    (1, 'EE',  'Electrical Engineering',              'Block E', 'Dr. Mohan Verma');
END IF;

-- Programs
IF NOT EXISTS (SELECT 1 FROM programs LIMIT 1) THEN
    ALTER SEQUENCE programs_program_id_seq RESTART WITH 1;
    INSERT INTO programs (department_id, degree, name, duration_years, total_seats) VALUES
    (1, 'B.Tech', 'B.Tech Computer Science and Engineering',    4, 60),
    (2, 'B.Tech', 'B.Tech Electronics and Communication',       4, 60),
    (3, 'B.Tech', 'B.Tech Mechanical Engineering',              4, 60),
    (4, 'B.Tech', 'B.Tech Civil Engineering',                   4, 60),
    (5, 'B.Tech', 'B.Tech Electrical Engineering',              4, 60);
END IF;

-- Professors
IF NOT EXISTS (SELECT 1 FROM professors LIMIT 1) THEN
    ALTER SEQUENCE professors_professor_id_seq RESTART WITH 1;
    INSERT INTO professors (department_id, name, designation, email, specialization, office_room, joining_year) VALUES
    (1, 'Dr. Rajesh Kumar',   'Professor',           'rajesh.kumar@nita.ac.in',   'Artificial Intelligence, Machine Learning',  'A-101', 2005),
    (1, 'Dr. Sunita Devi',    'Associate Professor', 'sunita.devi@nita.ac.in',    'Database Systems, Cloud Computing',          'A-102', 2010),
    (2, 'Dr. Priya Sharma',   'Professor',           'priya.sharma@nita.ac.in',   'VLSI Design, Embedded Systems',              'B-101', 2008),
    (2, 'Dr. Amit Roy',       'Assistant Professor', 'amit.roy@nita.ac.in',       'Signal Processing, Communications',          'B-102', 2015),
    (3, 'Dr. Suresh Nair',    'Professor',           'suresh.nair@nita.ac.in',    'Thermodynamics, Fluid Mechanics',            'C-101', 2006),
    (3, 'Dr. Kavita Mehta',   'Associate Professor', 'kavita.mehta@nita.ac.in',   'Manufacturing, CAD/CAM',                     'C-102', 2012),
    (4, 'Dr. Anita Das',      'Professor',           'anita.das@nita.ac.in',      'Structural Engineering, Concrete Design',    'D-101', 2007),
    (4, 'Dr. Ramesh Gupta',   'Assistant Professor', 'ramesh.gupta@nita.ac.in',   'Geotechnical Engineering, Soil Mechanics',   'D-102', 2016),
    (5, 'Dr. Mohan Verma',    'Professor',           'mohan.verma@nita.ac.in',    'Power Systems, Control Engineering',         'E-101', 2004),
    (5, 'Dr. Leela Krishnan', 'Associate Professor', 'leela.krishnan@nita.ac.in', 'Power Electronics, Renewable Energy',        'E-102', 2011);
END IF;

-- Students (4 per department)
IF NOT EXISTS (SELECT 1 FROM students LIMIT 1) THEN
    INSERT INTO students (student_id, program_id, roll_no, name, gender, admission_year, current_year, section, email, cgpa) VALUES
    -- CSE students
    ('NIT21CSE001', 1, '21CSE001', 'Arun Sharma',     'Male',   2021, 4, 'A', 'arun.sharma@student.nita.ac.in',     9.2),
    ('NIT21CSE002', 1, '21CSE002', 'Neha Verma',      'Female', 2021, 4, 'A', 'neha.verma@student.nita.ac.in',      8.7),
    ('NIT22CSE001', 1, '22CSE001', 'Rohan Das',       'Male',   2022, 3, 'A', 'rohan.das@student.nita.ac.in',       7.9),
    ('NIT22CSE002', 1, '22CSE002', 'Pooja Singh',     'Female', 2022, 3, 'B', 'pooja.singh@student.nita.ac.in',     8.5),
    -- ECE students
    ('NIT21ECE001', 2, '21ECE001', 'Vikram Patel',    'Male',   2021, 4, 'A', 'vikram.patel@student.nita.ac.in',    8.1),
    ('NIT21ECE002', 2, '21ECE002', 'Ananya Roy',      'Female', 2021, 4, 'A', 'ananya.roy@student.nita.ac.in',      8.9),
    ('NIT22ECE001', 2, '22ECE001', 'Kiran Kumar',     'Male',   2022, 3, 'A', 'kiran.kumar@student.nita.ac.in',     7.5),
    ('NIT22ECE002', 2, '22ECE002', 'Shreya Nair',     'Female', 2022, 3, 'A', 'shreya.nair@student.nita.ac.in',     8.3),
    -- ME students
    ('NIT21ME001',  3, '21ME001',  'Arjun Mehta',     'Male',   2021, 4, 'A', 'arjun.mehta@student.nita.ac.in',     7.8),
    ('NIT21ME002',  3, '21ME002',  'Divya Gupta',     'Female', 2021, 4, 'A', 'divya.gupta@student.nita.ac.in',     8.4),
    ('NIT22ME001',  3, '22ME001',  'Siddharth Rao',   'Male',   2022, 3, 'A', 'siddharth.rao@student.nita.ac.in',   7.2),
    ('NIT22ME002',  3, '22ME002',  'Priyanka Iyer',   'Female', 2022, 3, 'B', 'priyanka.iyer@student.nita.ac.in',   8.0),
    -- CE students
    ('NIT21CE001',  4, '21CE001',  'Manish Das',      'Male',   2021, 4, 'A', 'manish.das@student.nita.ac.in',      7.6),
    ('NIT21CE002',  4, '21CE002',  'Ritu Sharma',     'Female', 2021, 4, 'A', 'ritu.sharma@student.nita.ac.in',     8.2),
    ('NIT22CE001',  4, '22CE001',  'Suraj Bose',      'Male',   2022, 3, 'A', 'suraj.bose@student.nita.ac.in',      7.4),
    ('NIT22CE002',  4, '22CE002',  'Aisha Khan',      'Female', 2022, 3, 'A', 'aisha.khan@student.nita.ac.in',      8.6),
    -- EE students
    ('NIT21EE001',  5, '21EE001',  'Rahul Krishnan',  'Male',   2021, 4, 'A', 'rahul.krishnan@student.nita.ac.in',  8.0),
    ('NIT21EE002',  5, '21EE002',  'Swati Joshi',     'Female', 2021, 4, 'A', 'swati.joshi@student.nita.ac.in',     8.8),
    ('NIT22EE001',  5, '22EE001',  'Deepak Tiwari',   'Male',   2022, 3, 'A', 'deepak.tiwari@student.nita.ac.in',   7.3),
    ('NIT22EE002',  5, '22EE002',  'Prerna Mishra',   'Female', 2022, 3, 'B', 'prerna.mishra@student.nita.ac.in',   8.1);
END IF;

-- Courses (2 per department)
IF NOT EXISTS (SELECT 1 FROM courses LIMIT 1) THEN
    INSERT INTO courses (course_id, department_id, course_code, title, credits, semester) VALUES
    ('CS301', 1, 'CS-301', 'Data Structures and Algorithms', 4, 3),
    ('CS401', 1, 'CS-401', 'Database Management Systems',    4, 4),
    ('EC301', 2, 'EC-301', 'Digital Signal Processing',      3, 3),
    ('EC401', 2, 'EC-401', 'VLSI Design',                    3, 4),
    ('ME301', 3, 'ME-301', 'Thermodynamics',                 4, 3),
    ('ME401', 3, 'ME-401', 'Machine Design',                 3, 4),
    ('CE301', 4, 'CE-301', 'Structural Analysis',            4, 3),
    ('CE401', 4, 'CE-401', 'Geotechnical Engineering',       3, 4),
    ('EE301', 5, 'EE-301', 'Power Systems',                  4, 3),
    ('EE401', 5, 'EE-401', 'Control Systems',                3, 4);
END IF;

-- Class Sections (1 per course for academic year 2024-25)
IF NOT EXISTS (SELECT 1 FROM class_sections LIMIT 1) THEN
    ALTER SEQUENCE class_sections_section_id_seq RESTART WITH 1;
    INSERT INTO class_sections (course_id, professor_id, academic_year, semester_type, section, room, schedule) VALUES
    ('CS301', 1, '2024-25', 'ODD',  'A', 'LH-101', 'Mon/Wed/Fri 9:00-10:00'),
    ('CS401', 2, '2024-25', 'EVEN', 'A', 'LH-102', 'Tue/Thu 10:00-12:00'),
    ('EC301', 3, '2024-25', 'ODD',  'A', 'LH-201', 'Mon/Wed/Fri 10:00-11:00'),
    ('EC401', 4, '2024-25', 'EVEN', 'A', 'LH-202', 'Tue/Thu 14:00-16:00'),
    ('ME301', 5, '2024-25', 'ODD',  'A', 'LH-301', 'Mon/Wed/Fri 11:00-12:00'),
    ('ME401', 6, '2024-25', 'EVEN', 'A', 'LH-302', 'Tue/Thu 9:00-11:00'),
    ('CE301', 7, '2024-25', 'ODD',  'A', 'LH-401', 'Mon/Wed/Fri 14:00-15:00'),
    ('CE401', 8, '2024-25', 'EVEN', 'A', 'LH-402', 'Tue/Thu 11:00-13:00'),
    ('EE301', 9, '2024-25', 'ODD',  'A', 'LH-501', 'Mon/Wed/Fri 15:00-16:00'),
    ('EE401', 10,'2024-25', 'EVEN', 'A', 'LH-502', 'Tue/Thu 15:00-17:00');
END IF;

-- Enrollments (each student enrolled in their department's 2 courses)
IF NOT EXISTS (SELECT 1 FROM enrollments LIMIT 1) THEN
    ALTER SEQUENCE enrollments_enrollment_id_seq RESTART WITH 1;
    INSERT INTO enrollments (student_id, section_id, attendance_percent) VALUES
    -- CSE students in CS301 (section 1) and CS401 (section 2)
    ('NIT21CSE001', 1, 92.5), ('NIT21CSE001', 2, 88.0),
    ('NIT21CSE002', 1, 87.0), ('NIT21CSE002', 2, 91.5),
    ('NIT22CSE001', 1, 76.0), ('NIT22CSE001', 2, 80.0),
    ('NIT22CSE002', 1, 95.0), ('NIT22CSE002', 2, 78.5),
    -- ECE students in EC301 (section 3) and EC401 (section 4)
    ('NIT21ECE001', 3, 85.0), ('NIT21ECE001', 4, 89.0),
    ('NIT21ECE002', 3, 93.0), ('NIT21ECE002', 4, 90.0),
    ('NIT22ECE001', 3, 72.0), ('NIT22ECE001', 4, 75.0),
    ('NIT22ECE002', 3, 88.5), ('NIT22ECE002', 4, 82.0),
    -- ME students in ME301 (section 5) and ME401 (section 6)
    ('NIT21ME001',  5, 81.0), ('NIT21ME001',  6, 84.0),
    ('NIT21ME002',  5, 90.0), ('NIT21ME002',  6, 87.5),
    ('NIT22ME001',  5, 70.0), ('NIT22ME001',  6, 73.0),
    ('NIT22ME002',  5, 86.0), ('NIT22ME002',  6, 79.0),
    -- CE students in CE301 (section 7) and CE401 (section 8)
    ('NIT21CE001',  7, 83.0), ('NIT21CE001',  8, 85.0),
    ('NIT21CE002',  7, 91.0), ('NIT21CE002',  8, 89.0),
    ('NIT22CE001',  7, 74.0), ('NIT22CE001',  8, 77.0),
    ('NIT22CE002',  7, 96.0), ('NIT22CE002',  8, 93.0),
    -- EE students in EE301 (section 9) and EE401 (section 10)
    ('NIT21EE001',  9, 88.0), ('NIT21EE001', 10, 85.0),
    ('NIT21EE002',  9, 94.0), ('NIT21EE002', 10, 91.0),
    ('NIT22EE001',  9, 71.0), ('NIT22EE001', 10, 68.0),
    ('NIT22EE002',  9, 89.0), ('NIT22EE002', 10, 86.0);
END IF;

-- Exams (mid-term + end-term per section)
IF NOT EXISTS (SELECT 1 FROM exams LIMIT 1) THEN
    ALTER SEQUENCE exams_exam_id_seq RESTART WITH 1;
    INSERT INTO exams (section_id, exam_type, exam_date, max_marks, weightage_percent) VALUES
    (1,  'Mid-Term', '2024-10-15', 30,  30), (1,  'End-Term', '2024-12-10', 70,  70),
    (2,  'Mid-Term', '2025-03-12', 30,  30), (2,  'End-Term', '2025-05-08', 70,  70),
    (3,  'Mid-Term', '2024-10-16', 30,  30), (3,  'End-Term', '2024-12-11', 70,  70),
    (4,  'Mid-Term', '2025-03-13', 30,  30), (4,  'End-Term', '2025-05-09', 70,  70),
    (5,  'Mid-Term', '2024-10-17', 30,  30), (5,  'End-Term', '2024-12-12', 70,  70),
    (6,  'Mid-Term', '2025-03-14', 30,  30), (6,  'End-Term', '2025-05-10', 70,  70),
    (7,  'Mid-Term', '2024-10-18', 30,  30), (7,  'End-Term', '2024-12-13', 70,  70),
    (8,  'Mid-Term', '2025-03-15', 30,  30), (8,  'End-Term', '2025-05-11', 70,  70),
    (9,  'Mid-Term', '2024-10-19', 30,  30), (9,  'End-Term', '2024-12-14', 70,  70),
    (10, 'Mid-Term', '2025-03-16', 30,  30), (10, 'End-Term', '2025-05-12', 70,  70);
END IF;

-- Results (mid-term results for enrolled students)
IF NOT EXISTS (SELECT 1 FROM results LIMIT 1) THEN
    ALTER SEQUENCE results_result_id_seq RESTART WITH 1;
    INSERT INTO results (enrollment_id, exam_id, marks_obtained, grade) VALUES
    -- enrollment 1 (NIT21CSE001 in CS301 section): mid=1, end=2
    (1,  1,  27, 'A+'), (1,  2,  62, 'A+'),
    -- enrollment 2 (NIT21CSE001 in CS401 section): mid=3, end=4
    (2,  3,  25, 'A'),  (2,  4,  58, 'A'),
    -- enrollment 3 (NIT21CSE002 in CS301): mid=1, end=2
    (3,  1,  24, 'A'),  (3,  2,  57, 'A'),
    -- enrollment 4 (NIT21CSE002 in CS401): mid=3, end=4
    (4,  3,  26, 'A+'), (4,  4,  60, 'A+'),
    -- enrollment 5 (NIT22CSE001 in CS301): mid=1, end=2
    (5,  1,  19, 'B'),  (5,  2,  48, 'B+'),
    -- enrollment 6 (NIT22CSE001 in CS401): mid=3, end=4
    (6,  3,  20, 'B+'), (6,  4,  50, 'B+'),
    -- enrollment 7 (NIT22CSE002 in CS301): mid=1, end=2
    (7,  1,  28, 'A+'), (7,  2,  64, 'A+'),
    -- enrollment 8 (NIT22CSE002 in CS401): mid=3, end=4
    (8,  3,  22, 'A'),  (8,  4,  52, 'A'),
    -- ECE students
    (9,  5,  23, 'A'),  (9,  6,  55, 'A'),
    (10, 7,  24, 'A'),  (10, 8,  56, 'A'),
    (11, 5,  27, 'A+'), (11, 6,  63, 'A+'),
    (12, 7,  26, 'A+'), (12, 8,  61, 'A+'),
    (13, 5,  18, 'B'),  (13, 6,  44, 'B'),
    (14, 7,  17, 'B'),  (14, 8,  42, 'C+'),
    (15, 5,  22, 'A'),  (15, 6,  53, 'A'),
    (16, 7,  23, 'A'),  (16, 8,  54, 'A'),
    -- ME students
    (17, 9,  21, 'B+'), (17, 10, 50, 'B+'),
    (18, 11, 22, 'A'),  (18, 12, 51, 'A'),
    (19, 9,  25, 'A'),  (19, 10, 59, 'A+'),
    (20, 11, 24, 'A'),  (20, 12, 57, 'A'),
    (21, 9,  16, 'C+'), (21, 10, 40, 'C+'),
    (22, 11, 17, 'B'),  (22, 12, 43, 'B'),
    (23, 9,  22, 'A'),  (23, 10, 53, 'A'),
    (24, 11, 20, 'B+'), (24, 12, 49, 'B+'),
    -- CE students
    (25, 13, 22, 'A'),  (25, 14, 53, 'A'),
    (26, 15, 21, 'B+'), (26, 16, 51, 'B+'),
    (27, 13, 26, 'A+'), (27, 14, 62, 'A+'),
    (28, 15, 25, 'A+'), (28, 16, 60, 'A+'),
    (29, 13, 19, 'B'),  (29, 14, 46, 'B'),
    (30, 15, 20, 'B+'), (30, 16, 48, 'B+'),
    (31, 13, 28, 'A+'), (31, 14, 65, 'A+'),
    (32, 15, 27, 'A+'), (32, 16, 63, 'A+'),
    -- EE students
    (33, 17, 24, 'A'),  (33, 18, 57, 'A'),
    (34, 19, 23, 'A'),  (34, 20, 54, 'A'),
    (35, 17, 27, 'A+'), (35, 18, 64, 'A+'),
    (36, 19, 28, 'A+'), (36, 20, 66, 'A+'),
    (37, 17, 18, 'B'),  (37, 18, 43, 'B'),
    (38, 19, 17, 'C+'), (38, 20, 41, 'C+'),
    (39, 17, 23, 'A'),  (39, 18, 55, 'A'),
    (40, 19, 22, 'A'),  (40, 20, 52, 'A');
END IF;

END $$;
