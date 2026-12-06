# Nexus-ERP — Local Development Setup Guide (Windows)

This guide explains how to set up and run **Nexus-ERP** (Django REST Framework + React/Vite + PostgreSQL) on Windows.

---

## 1. Prerequisites

Install the following before starting:

- **Python** 3.12+ (tested on `3.13.7`)
- **Node.js** 20 LTS+ and **npm** 10+ (tested on Node `24.12.0`, npm `11.6.2`)
- **PostgreSQL** 15+ (local PostgreSQL server **or** a Supabase-hosted PostgreSQL database)
- **Git**

---

## 2. Initial Setup

### A. Backend Setup

1. Open PowerShell in the project root (`Nexus_ERP`) and go to `backend`:
   ```powershell
   cd backend
   ```
2. Create and activate a Python virtual environment:
   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
   *(If PowerShell blocks script execution, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first.)*
3. Install Python dependencies:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
4. Create `backend\.env` from `backend\.env.example`:
   ```powershell
   Copy-Item .env.example .env
   ```
   Open `backend\.env` and fill in your actual values (never commit `.env` to Git):
   - `DJANGO_SECRET_KEY`: a long random secret string
   - `POSTGRES_*` **or** `DATABASE_URL`: your PostgreSQL connection details
   - `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_STORAGE_BUCKET`: your Supabase Storage credentials (required for company logo and item image uploads)

### B. Frontend Setup

1. Open a new terminal in `frontend`:
   ```powershell
   cd frontend
   ```
2. Install Node dependencies:
   ```powershell
   npm install
   ```
3. Create `frontend\.env` from `frontend\.env.example`:
   ```powershell
   Copy-Item .env.example .env
   ```
   Confirm `VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1`.

---

## 3. Database Setup (PostgreSQL)

Nexus-ERP uses **PostgreSQL** (`django.db.backends.postgresql`) as its primary database (configured via `DATABASE_URL` or `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT` in `backend\.env`).

1. **If using local PostgreSQL:**
   - Ensure the PostgreSQL Windows service is running.
   - Create the database and user (via `psql` or pgAdmin):
     ```sql
     CREATE DATABASE nexus_erp_dev;
     CREATE USER nexus_erp WITH PASSWORD 'your-password';
     GRANT ALL PRIVILEGES ON DATABASE nexus_erp_dev TO nexus_erp;
     ```
2. **If using Supabase PostgreSQL:**
   - Copy your Supabase PostgreSQL connection string into `DATABASE_URL` in `backend\.env`.
3. **Verify database connectivity and apply migrations** (inside `backend` with `.venv` activated):
   ```powershell
   python manage.py check
   python manage.py migrate
   ```
4. **Create a Django superuser (optional, for `/admin/`):**
   ```powershell
   python manage.py createsuperuser
   ```

---

## 4. Running the Backend

From `Nexus_ERP\backend` (with `.venv` activated):

```powershell
python manage.py runserver 127.0.0.1:8000
```

---

## 5. Running the Frontend

From `Nexus_ERP\frontend`:

```powershell
npm run dev
```

*(You can also double-click `run-dev.bat` in the project root to launch both servers in separate terminal windows.)*

---

## 6. Accessing the Application

| Service | URL |
|---|---|
| **Frontend (React + Vite)** | `http://127.0.0.1:5173/` |
| **Backend API Base** | `http://127.0.0.1:8000/api/v1/` |
| **Health Check** | `http://127.0.0.1:8000/api/v1/health/` |
| **Swagger API Docs** | `http://127.0.0.1:8000/api/docs/` |
| **Django Admin** | `http://127.0.0.1:8000/admin/` |

---

## 7. Running Tests

- **Backend tests** (uses SQLite in-memory when `USE_SQLITE_FOR_TESTS=True` so PostgreSQL is not required for unit tests):
  ```powershell
  cd backend
  $env:USE_SQLITE_FOR_TESTS="True"
  pytest -v
  ```
- **Frontend tests & production build:**
  ```powershell
  cd frontend
  npm test
  npm run build
  ```

---

## 8. Troubleshooting

- **Database connection failure:** Check that PostgreSQL is running, `POSTGRES_*` or `DATABASE_URL` in `backend\.env` is accurate, and firewall/port `5432` is reachable.
- **Missing Python packages:** Activate `backend\.venv` and run `pip install -r requirements.txt`.
- **Missing `node_modules`:** Run `npm install` inside `frontend`.
- **Port already in use (`8000` or `5173`):** Stop the other process using that port, or pass a different port to `runserver`.
- **Migration errors:** Run `python manage.py showmigrations` to inspect applied migrations before running `python manage.py migrate`.
- **CORS errors:** Confirm `CORS_ALLOWED_ORIGINS` in `backend\.env` includes `http://127.0.0.1:5173,http://localhost:5173` and `frontend\.env` has `VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1`.
- **Supabase Storage errors:** Verify `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, and `SUPABASE_STORAGE_BUCKET` are set in `backend\.env` and that the bucket exists in Supabase.

---

## 9. Stopping the Application

Press `Ctrl + C` in each terminal window (backend and frontend), then close the windows.
