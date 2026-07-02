-- Migration 003: Expand students to 100 per branch (Section A: 50, Section B: 50)
-- Total: 5 branches × 100 students = 500 students
-- Clears existing student/enrollment/result data (CASCADE) then re-inserts.

DO $$
DECLARE
    branch_ids   INT[]  := ARRAY[1, 2, 3, 4, 5];
    branch_codes TEXT[] := ARRAY['CSE', 'ECE', 'ME', 'CE', 'EE'];

    male_names TEXT[] := ARRAY[
        'Arun',    'Rahul',   'Vikram',  'Rohan',    'Arjun',
        'Manish',  'Deepak',  'Suraj',   'Nikhil',   'Siddharth',
        'Rajesh',  'Amit',    'Pradeep', 'Varun',    'Tushar',
        'Gaurav',  'Harsh',   'Mohit',   'Ajay',     'Vikas',
        'Ravi',    'Sachin',  'Dinesh',  'Pankaj',   'Kiran'
    ];
    female_names TEXT[] := ARRAY[
        'Neha',    'Pooja',   'Ananya',  'Shreya',   'Divya',
        'Ritu',    'Aisha',   'Swati',   'Prerna',   'Priyanka',
        'Sneha',   'Kavya',   'Sonal',   'Anjali',   'Meera',
        'Nisha',   'Rekha',   'Shweta',  'Tanvi',    'Pallavi',
        'Mona',    'Shalini', 'Rashmi',  'Aarti',    'Komal'
    ];
    last_names TEXT[] := ARRAY[
        'Sharma',       'Verma',        'Das',          'Singh',        'Patel',
        'Roy',          'Kumar',        'Gupta',        'Mehta',        'Nair',
        'Iyer',         'Krishnan',     'Joshi',        'Mishra',       'Tiwari',
        'Bose',         'Khan',         'Rao',          'Pillai',       'Reddy',
        'Chandra',      'Bhatt',        'Shah',         'Malhotra',     'Kapoor',
        'Sinha',        'Pandey',       'Dubey',        'Tripathi',     'Agarwal',
        'Saxena',       'Choudhary',    'Banerjee',     'Mukherjee',    'Ghosh',
        'Dutta',        'Chatterjee',   'Biswas',       'Mandal',       'Sarkar',
        'Basu',         'Chakraborty',  'Bhattacharya', 'Mahato',       'Murmu',
        'Hansda',       'Kisku',        'Munda',        'Nanda',        'Pradhan'
    ];

    b       INT;
    yr      INT;
    s       INT;
    pid     INT;
    bcode   TEXT;
    yrshort TEXT;
    yrcurr  INT;
    sec     TEXT;
    fname   TEXT;
    lname   TEXT;
    gen     TEXT;
    sid     TEXT;
    rno     TEXT;
    eml     TEXT;
    cgpa    NUMERIC;
    ni      INT;
    li      INT;
BEGIN
    -- Drop dependent rows first, then students
    TRUNCATE students CASCADE;

    FOR b IN 1..5 LOOP
        pid   := branch_ids[b];
        bcode := branch_codes[b];

        -- Two admission batches: 2021 (4th year) and 2022 (3rd year)
        FOR yr IN 2021..2022 LOOP
            yrshort := LPAD((yr - 2000)::TEXT, 2, '0');
            yrcurr  := CASE yr WHEN 2021 THEN 4 ELSE 3 END;

            -- 50 students per year: 1-25 → Section A, 26-50 → Section B
            FOR s IN 1..50 LOOP
                sec := CASE WHEN s <= 25 THEN 'A' ELSE 'B' END;

                -- Alternate gender: odd position = Male, even = Female
                IF s % 2 = 1 THEN
                    gen  := 'Male';
                    ni   := ((s - 1) / 2) % 25 + 1;
                    fname := male_names[ni];
                ELSE
                    gen  := 'Female';
                    ni   := ((s - 2) / 2) % 25 + 1;
                    fname := female_names[ni];
                END IF;

                -- Spread last names across branches and positions to avoid repetition
                li    := ((b - 1) * 10 + s - 1) % 50 + 1;
                lname := last_names[li];

                sid  := 'NIT' || yrshort || bcode || LPAD(s::TEXT, 3, '0');
                rno  := yrshort || bcode || LPAD(s::TEXT, 3, '0');

                -- Unique email: firstname.lastname.rollno@student.nita.ac.in
                eml  := LOWER(fname) || '.' || LOWER(lname) || '.'
                        || LOWER(rno) || '@student.nita.ac.in';

                -- CGPA spread 6.5–10.0 using deterministic but varied formula
                cgpa := ROUND(
                    (6.5 + ((b * 7 + s * 3 + (yr - 2021) * 13) % 36) / 10.0)::NUMERIC,
                    1
                );

                INSERT INTO students
                    (student_id, program_id, roll_no, name, gender,
                     admission_year, current_year, section, email, cgpa)
                VALUES
                    (sid, pid, rno, fname || ' ' || lname, gen,
                     yr, yrcurr, sec, eml, cgpa);
            END LOOP;
        END LOOP;
    END LOOP;

    RAISE NOTICE 'Inserted 500 students (100 per branch, 50 per section).';
END;
$$;
