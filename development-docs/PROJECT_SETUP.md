# Nexus ERP Project Setup Documentation

## 1. Prerequisites

Install:

- Git
- Python 3.12 or a compatible supported Python 3 version
- Node.js 20 LTS
- npm 10 or compatible npm
- PostgreSQL 15 or compatible PostgreSQL
- Visual Studio Code

The team should use the same major versions where practical. Record actual installed versions in pull requests when setup dependencies change.

## 2. Repository Structure

```text
Nexus_ERP/
├── backend/
│   ├── core/
│   ├── accounts/
│   ├── docs/
│   ├── manage.py
│   └── requirements.txt
├── frontend/
│   ├── public/
│   ├── src/
│   └── package.json
├── ui-designs/
├── development-docs/
└── README.md
```

## 3. Clone the Project

```powershell
git clone <repository-url>
cd nexus-erp
```

Confirm the repository root:

```powershell
git status
```

## 4. PostgreSQL Setup

Open PostgreSQL shell or pgAdmin and create a development database and user:

```sql
CREATE DATABASE nexus_erp_dev;
CREATE USER nexus_erp WITH PASSWORD 'change-me';
GRANT ALL PRIVILEGES ON DATABASE nexus_erp_dev TO nexus_erp;
```

Do not commit real passwords. Use a local secret in `.env`.

## 5. Backend Setup

Change to the backend directory:

```powershell
cd Nexus_ERP\backend
```

Create and activate a virtual environment:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

If script execution is blocked:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Install dependencies:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create `.env` from `.env.example`:

```dotenv
DJANGO_SECRET_KEY=replace-this-secret
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost

POSTGRES_DB=nexus_erp_dev
POSTGRES_USER=nexus_erp
POSTGRES_PASSWORD=change-me
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432

CORS_ALLOWED_ORIGINS=http://127.0.0.1:5173,http://localhost:5173

# Supabase Storage (Backend only — NEVER expose service_role key to frontend)
SUPABASE_URL=https://zmykuurcydsunciiugbw.supabase.co
SUPABASE_SERVICE_ROLE_KEY=replace-with-new-supabase-service-role-key
SUPABASE_STORAGE_BUCKET=company-logos
```

### 5.1 Supabase Storage Setup (`company-logos` Bucket)

1. Open your Supabase project (`zmykuurcydsunciiugbw`) in the Supabase Dashboard.
2. Navigate to **Storage -> Buckets -> New bucket**.
3. Enter bucket name **`company-logos`**.
4. Set **Public bucket** enabled only if company logos are meant to be loaded directly via public URLs in `<img src="..." />` (or keep private and use signed URLs if logos must be restricted).
5. Add your newly generated **service_role / secret key** to `backend/.env` as `SUPABASE_SERVICE_ROLE_KEY` (never commit `.env` or expose this key in `frontend/`).

### 5.2 Image Upload Workflow

- Frontend (`CompanyLogoUploader.jsx`) sends `FormData` (`logo` field) to `POST /api/v1/companies/logo/` without manually hardcoding `Content-Type: multipart/form-data`, allowing Axios/browser to set the multipart boundary.
- Backend (`common/storage.py` & `companies/services.py`) validates image extension (`.png`, `.jpg`, `.jpeg`, `.webp`), MIME type, size (`<= 2 MB`), and Pillow image integrity, then uploads to `companies/{company_uuid}/logo/{unique_filename}` via the official `supabase` Python SDK.
- Database updates (`logo_url` + `ActivityLog`) run inside `transaction.atomic()`, with compensation cleanup deleting the newly uploaded object if the database transaction fails, and removing the previous logo only after the replacement succeeds.

### 5.3 Render Production Deployment Environment Variables

On Render (backend Web Service -> **Environment**), configure:

```text
SUPABASE_URL=https://zmykuurcydsunciiugbw.supabase.co
SUPABASE_SERVICE_ROLE_KEY=<your-new-supabase-service-role-key>
SUPABASE_STORAGE_BUCKET=company-logos
```

Local `.env` files are not deployed to Render; all production secrets must be entered in Render's Environment settings.

Create the Django project only if `manage.py` does not already exist:

```powershell
django-admin startproject core .
python manage.py startapp accounts
```

Apply migrations:

```powershell
python manage.py makemigrations
python manage.py migrate
```

Create a superuser:

```powershell
python manage.py createsuperuser
```

Start the backend:

```powershell
python manage.py runserver
```

The backend is available at:

```text
http://127.0.0.1:8000/
```

API root:

```text
http://127.0.0.1:8000/api/v1/
```

## 6. Frontend Setup

Open a second terminal:

```powershell
cd Nexus_ERP\frontend
npm install
npm run dev
```

Create `frontend/.env` from `frontend/.env.example`:

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1
```

The frontend is normally available at:

```text
http://127.0.0.1:5173/
```

## 7. Environment File Rules

Never commit:

- `.env`
- Database passwords
- Django secret keys
- API keys
- Access tokens

Commit only `.env.example` and document required variables.

## 8. Recommended Django Packages

Initial backend dependencies:

```text
Django
djangorestframework
django-cors-headers
psycopg[binary]
django-filter
python-dotenv
djangorestframework-simplejwt
pytest
pytest-django
drf-spectacular
```

Do not add package requirements manually unless the implementation has been tested. Update `requirements.txt` and document the command used.

## 9. Frontend Setup Guidance

The frontend should use:

- React
- React Router DOM
- Axios or Fetch
- A shared API service module
- Reusable layout and form components
- Tailwind, Bootstrap, or plain CSS, but only one primary approach

Do not create direct API calls independently in every page. Put URL and response handling in shared service modules.

## 10. Seed Data

Create a Django seed command or fixture that provides:

- One test company
- One Admin user
- Accountant, Sales, and Purchase roles
- A basic chart of accounts
- Cash and bank accounts
- Accounts receivable and payable
- One customer
- One supplier
- Two items

Run seed data only in development:

```powershell
python manage.py seed_mvp
```

The command and fixture data must never contain real credentials.

## 11. Tests

Backend tests:

```powershell
python manage.py test
pytest
```

Frontend tests:

```powershell
npm test
npm run test:coverage
```

Build frontend:

```powershell
npm run build
```

Before opening a pull request, run the smallest tests covering changed behavior plus the project build or migration check.

## 12. Database Reset in Development

Resetting the local database is safe only for development.

```powershell
python manage.py flush
python manage.py migrate
python manage.py seed_mvp
```

Do not use destructive database commands on shared or production databases.

## 13. Common Setup Problems

### Backend cannot connect to PostgreSQL

Check:

- PostgreSQL service is running
- Database name exists
- Credentials match `.env`
- Host and port are correct
- Firewall or port settings allow local connections

### Frontend cannot call backend

Check:

- Both servers are running
- `VITE_API_BASE_URL` is correct
- Django CORS settings allow the frontend origin
- Authentication token is present

### Migration errors

Stop and inspect migration dependencies before deleting migration files. Never delete applied migrations from a shared branch.

## 14. Day-One Verification Checklist

- `git status` is clean after setup
- PostgreSQL database exists
- Django migrations apply
- Backend server starts
- React server starts
- Frontend can reach `/api/v1/`
- Login can be tested
- `.env` files are ignored
- Team member can create a feature branch
