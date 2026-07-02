# QueryBridge

<div align="center">

**Bridge Between Human Language and Databases**

[![React](https://img.shields.io/badge/React-19-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)](https://react.dev/)
[![Flask](https://img.shields.io/badge/Flask-3.1-000000?style=for-the-badge&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Ollama](https://img.shields.io/badge/Ollama-Local_AI-black?style=for-the-badge)](https://ollama.com/)
[![TailwindCSS](https://img.shields.io/badge/Tailwind_CSS-v4-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)

</div>

---

## What is QueryBridge?

QueryBridge is a full-stack **Natural Language to SQL** platform. Non-technical users type questions in plain English — QueryBridge translates them into SQL using a local AI model (Ollama) and runs them against any connected PostgreSQL database in real time.

**Example:**
> User types: *"Show all payment failure reasons with their count"*
>
> QueryBridge generates: `SELECT m.reason_description, COUNT(*) AS failures FROM apbs_response_records r JOIN master_reason_code m ON r.reason_code = m.reason_code WHERE r.reserved_flag_status != '1' GROUP BY m.reason_description ORDER BY failures DESC`
>
> Then runs it and shows the results instantly.

No SQL knowledge required.

---

## Features

### For Users
- Ask questions in plain English and get instant results
- **Voice input** — speak your question using the microphone
- Switch between multiple connected databases from one interface
- **Query history** — every query is saved server-side with latency, row count, timestamp
- **Rate queries** — thumbs up / thumbs down to flag good and bad results
- **CSV export** — download results with a column picker (choose which columns to include)
- Re-run any past query from the History page

### For Admins
- **Database onboarding wizard** — 4-step wizard to connect any PostgreSQL database
- Test connection before saving
- **Automatic schema discovery** — discovers all tables and columns across multiple schemas
- **AI Profile Editor** per database:
  - Table descriptions and search keywords
  - Column-level annotations (explain what each column means)
  - Business rules (e.g. *"amount is stored in paisa, divide by 100 for rupees"*)
  - Curated example question→SQL pairs (up to 20)
- **User management** — create users, assign database access, reset passwords, activate/deactivate
- **Promote queries** — promote highly-rated user queries into curated examples
- Full history view across all users and all databases

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 19, Vite, Tailwind CSS v4, Framer Motion |
| Backend | Python 3.11, Flask 3.1, psycopg2 |
| AI / LLM | Ollama — `qwen2.5-coder:7b` (runs fully locally, no internet required) |
| Database | PostgreSQL 16 |
| Authentication | Custom HMAC-SHA256 tokens, Werkzeug password hashing |
| Encryption | Fernet symmetric encryption for stored database passwords |

---

## Architecture

```
Browser (React)
     │
     │  REST API (JSON)
     ▼
Flask Backend (:5000)
     │
     ├── /api/auth/*         →  Login, token validation
     ├── /admin/*            →  Database & user management (admin only)
     ├── /query/generate     →  Translates question → SQL via Ollama
     ├── /query/execute      →  Runs SQL on target DB, writes to history
     └── /user/*             →  History, database list for current user
     │
     ├──► Metadata DB (querybridge)
     │    PostgreSQL — stores users, DB configs, AI profiles, query history
     │
     ├──► Ollama (local)
     │    Model: qwen2.5-coder:7b
     │    Receives: schema + business rules + examples + question
     │    Returns: SQL query
     │
     └──► Target DB (any PostgreSQL)
          The actual database being queried
          e.g. nach_apbs, NIT Agartala academic tables
```

### How the AI prompt works

When a user asks a question, QueryBridge does NOT dump the entire database schema into the AI. Instead:

1. Tables are **scored by relevance** — word overlap between the question and each table's configured keywords
2. Only the **top 5 most relevant tables** are included
3. The most relevant **curated examples** are appended in order
4. The assembled prompt goes to Ollama — typically under 2000 tokens
5. Returned SQL is **validated** (must be SELECT only) then executed

This keeps prompts small, fast, and accurate.

---

## Included Demo Databases

### NIT Agartala Academic DB
10-table academic schema — institutes, departments, programs, professors, students, courses, class sections, enrollments, exams, results. 500 students across 5 branches.

Try asking:
- *Show CSE students with CGPA above 8.5*
- *Which branch has the highest average CGPA?*
- *List all professors in the ECE department*
- *How many students passed CS301?*

### NACH APBS Payment System
Simulates a government NPCI NACH/APBS (Aadhaar Payment Bridge System) database used for Direct Benefit Transfer. Two schemas: `public` and `register`. Covers 4 government schemes (PM Kisan, NSAP Old Age Pension, National Scholarship, PM Awas Yojana).

| Table | What it contains |
|---|---|
| `apbs_input_records` | Payment requests sent to NPCI |
| `apbs_response_records` | NPCI response per beneficiary (success/failure) |
| `requestlog` | Batch lifecycle tracking |
| `beneficiary_list` | Master list of payment recipients |
| `master_reason_code` | Why payments fail |
| `register.dept_master` | Department hierarchy |

Try asking:
- *How many payments were successful and how many failed?*
- *Show all payment failure reasons with their count*
- *Which scheme has the highest total payment amount in rupees?*
- *Which batches are still pending?*
- *Which bank has the most payment failures?*

---

## Project Structure

```
QueryBridge-main/
├── Backend/
│   ├── app.py                    Flask app entry point
│   ├── auth.py                   Token auth, decorators
│   ├── config.py                 All settings from .env
│   ├── db.py                     Connection pool, multi-schema discovery
│   ├── db_targets.py             Connects to user-added databases
│   ├── llm.py                    Ollama API, SQL cleaning and validation
│   ├── prompt_builder.py         Dynamic prompt assembly from DB profile
│   ├── query.py                  /query/* blueprint
│   ├── admin.py                  /admin/* blueprint
│   ├── user.py                   /user/* blueprint
│   ├── crypto_utils.py           Fernet encrypt/decrypt for DB passwords
│   ├── requirements.txt
│   ├── env.example               Copy this to .env and fill in values
│   │
│   ├── migrations/               Auto-run on startup in filename order
│   │   ├── 000_seed_academic_demo.sql
│   │   ├── 001_metadata_schema.sql
│   │   ├── 002_rename_auth_users.sql
│   │   ├── 003_expand_students.sql
│   │   └── 004_user_database_access.sql
│   │
│   └── scripts/
│       ├── seed_admin.py              Create first admin account
│       ├── create_nach_apbs.py        Build the NACH APBS demo database
│       ├── seed_nach_apbs_profile.py  Auto-fill AI profile for nach_apbs
│       └── run_migrations.py          Run migrations manually
│
└── QueryBridge-frontend/
    ├── src/
    │   ├── App.jsx
    │   ├── pages/
    │   │   ├── Home.jsx               Main query interface
    │   │   ├── Auth.jsx               Login page
    │   │   ├── History.jsx            Query history
    │   │   ├── About.jsx              Platform info
    │   │   └── admin/
    │   │       ├── AdminHome.jsx
    │   │       ├── DatabaseOnboarding.jsx
    │   │       ├── ProfileEditor.jsx
    │   │       ├── UserManagement.jsx
    │   │       └── AdminHistory.jsx
    │   ├── components/
    │   │   ├── InputBox.jsx           Query input + voice + suggestions
    │   │   ├── QueryCard.jsx          SQL display with syntax highlighting
    │   │   ├── ResultTable.jsx        Results table + CSV export
    │   │   ├── Navbar.jsx
    │   │   ├── Loader.jsx
    │   │   └── FloatingBackground.jsx
    │   └── services/
    │       └── adminApi.js            All API calls
    └── package.json
```

---

## Setup & Installation

### Prerequisites

| Tool | Version | Download |
|---|---|---|
| Python | 3.11+ | https://python.org |
| Node.js | 22+ | https://nodejs.org |
| PostgreSQL | 16 | https://postgresql.org/download |
| Ollama | Latest | https://ollama.com/download |

---

### Step 1 — Pull the AI model

```powershell
ollama pull qwen2.5-coder:7b
```

This is a one-time download (~4 GB).

---

### Step 2 — Backend setup

```powershell
cd Backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

---

### Step 3 — Create .env file

```powershell
copy env.example .env
```

Edit `.env` with your values:

```env
FLASK_HOST=127.0.0.1
FLASK_PORT=5000
FLASK_DEBUG=true

SECRET_KEY=your-random-64-char-hex-string-here

PG_HOST=127.0.0.1
PG_PORT=5432
PG_DATABASE=querybridge
PG_USER=postgres
PG_PASSWORD=your_postgres_password
PG_SSLMODE=disable

OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=qwen2.5-coder:7b
OLLAMA_TIMEOUT=180

FERNET_KEY=your-fernet-key-here

CORS_ORIGINS=http://localhost:5173
```

**Generate a Fernet key** (run once, copy the output into `.env`):
```powershell
venv\Scripts\python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

---

### Step 4 — Create the database

```powershell
& "C:\Program Files\PostgreSQL\16\bin\psql.exe" -U postgres -c "CREATE DATABASE querybridge;"
```

---

### Step 5 — Create the admin account

```powershell
venv\Scripts\python scripts\seed_admin.py
```

Default credentials:
- Email: `admin@querybridge.local`
- Password: `Admin123!`

> Change the password after first login.

---

### Step 6 — Frontend setup

```powershell
cd QueryBridge-frontend
npm install
```

---

### Step 7 — (Optional) Set up NACH APBS demo database

```powershell
cd Backend

# Create database with mock payment data (~2200 records)
venv\Scripts\python scripts\create_nach_apbs.py
```

Then add `nach_apbs` through the Admin panel, and run the profile seeder:
```powershell
venv\Scripts\python scripts\seed_nach_apbs_profile.py
```

---

## Running the Project

Start these three in order every time:

**Terminal 1 — Ollama**
```powershell
ollama serve
```

**Terminal 2 — Flask backend**
```powershell
cd Backend
venv\Scripts\python app.py
```

**Terminal 3 — React frontend**
```powershell
cd QueryBridge-frontend
npm run dev
```

Open: **http://localhost:5173**

---

## API Reference

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/api/auth/login` | None | Login, returns token |
| GET | `/api/auth/me` | User | Get current user |
| GET | `/api/health` | None | Health check |
| GET | `/user/databases` | User | Databases accessible to user |
| GET | `/user/history` | User | Current user's query history |
| POST | `/query/generate` | User | Translate question → SQL |
| POST | `/query/execute` | User | Execute SQL, write history |
| PATCH | `/query/history/:id/rating` | User | Rate a query (-1, 0, 1) |
| GET | `/admin/databases` | Admin | List all databases |
| POST | `/admin/databases` | Admin | Add new database |
| PUT | `/admin/databases/:id` | Admin | Update database |
| DELETE | `/admin/databases/:id` | Admin | Delete database |
| POST | `/admin/discover-schema` | Admin | Discover tables from database |
| PUT | `/admin/databases/:id/profile` | Admin | Save AI profile |
| GET | `/admin/databases/:id/profile` | Admin | Get AI profile |
| GET | `/admin/users` | Admin | List all users |
| POST | `/admin/users` | Admin | Create user |
| PATCH | `/admin/users/:id/toggle-active` | Admin | Activate/deactivate user |
| PATCH | `/admin/users/:id/reset-password` | Admin | Reset user password |
| PUT | `/admin/users/:id/databases` | Admin | Set user's database access |
| GET | `/admin/history` | Admin | All users' query history |
| GET | `/admin/databases/:id/candidates` | Admin | Upvoted queries for promotion |
| POST | `/admin/databases/:id/promote` | Admin | Promote query to examples |

---

## Configuration Reference

| Variable | Description |
|---|---|
| `SECRET_KEY` | HMAC signing key for auth tokens — must be secret |
| `FERNET_KEY` | Symmetric encryption key for stored database passwords — must be secret |
| `PG_DATABASE` | Name of the QueryBridge metadata database |
| `OLLAMA_MODEL` | Ollama model to use (default: `qwen2.5-coder:7b`) |
| `OLLAMA_TIMEOUT` | Max seconds to wait for AI response (default: 180) |
| `AUTH_TOKEN_TTL_SECONDS` | Token validity period (default: 604800 = 7 days) |
| `CORS_ORIGINS` | Comma-separated list of allowed frontend origins |

---

## Security Notes

- `.env` is listed in `.gitignore` — never commit it
- Database passwords are stored Fernet-encrypted in PostgreSQL — never in plain text
- All admin routes require both a valid token and `role = 'admin'`
- SQL validation blocks DROP, DELETE, TRUNCATE, ALTER, INSERT, UPDATE, CREATE, GRANT, REVOKE
- Self-registration is disabled — only admins can create user accounts

---


