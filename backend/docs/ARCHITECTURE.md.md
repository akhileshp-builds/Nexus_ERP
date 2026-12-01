# Backend Architecture (`ARCHITECTURE.md.md`)

## Stack
- **Framework**: Python + Django + Django REST Framework (DRF)
- **Authentication**: Custom `users.User` (`AUTH_USER_MODEL`) + `djangorestframework-simplejwt` (JWT access/refresh + token blacklisting)
- **Database**: PostgreSQL (Supabase-hosted or local) via `psycopg`, managed by Django ORM migrations
- **Storage**: Supabase Storage (via backend service using `SUPABASE_SERVICE_ROLE_KEY`)

## Project Layout
```text
backend/
├── core/               # Django settings, URLs, WSGI/ASGI
├── common/             # Shared DRF response envelope, pagination, exception handler
├── users/              # Custom User model & auth endpoints
├── companies/          # Company profile & CompanyUser membership + RBAC
├── partners/           # BusinessPartner master data
├── activity_logs/      # Audit logging service & read-only API
└── manage.py
```

## Multi-Tenancy & Security
- Every company-owned table references `companies.Company`.
- Active company context is resolved on the backend from `CompanyUser` memberships (never trusting an unvalidated `X-Company-ID` header).
- All API responses use the `{ "success", "data", "errors", "meta" }` envelope.
