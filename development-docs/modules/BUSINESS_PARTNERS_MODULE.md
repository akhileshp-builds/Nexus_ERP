# Business Partners Module (`partners`)

## 1. Module Overview
The `partners` Django application manages company-scoped **Business Partners** (Customers, Suppliers, and combined Customer/Supplier entities) for Nexus ERP.

## 2. Business Purpose
Provides a single normalized master-data source for all external trading parties across Sales, Purchases, Customer Receipts, Supplier Payments, and Accounting Journal Lines, while enforcing strict multi-company data isolation and soft deactivation to preserve historical financial records.

## 3. Database Tables and Fields
Table: `business_partners` (`partners.BusinessPartner`)

| Field | Type | Constraints / Notes |
|---|---|---|
| `id` | `UUID` | Primary key (`uuid4`) |
| `company` | `FK (companies.Company)` | `on_delete=models.PROTECT`, required |
| `partner_code` | `varchar(50)` | Required; unique per `company` |
| `name` | `varchar(200)` | Required |
| `partner_type` | `varchar(20)` | `CUSTOMER`, `SUPPLIER`, `BOTH` |
| `email` | `varchar(254)` | Optional |
| `phone` | `varchar(30)` | Optional |
| `address` | `text` | Optional |
| `city` | `varchar(100)` | Optional |
| `state` | `varchar(100)` | Optional |
| `country` | `varchar(100)` | Optional |
| `pincode` | `varchar(20)` | Optional |
| `opening_balance` | `DECIMAL(18, 4)` | Default `0.0000`, `>= 0` |
| `balance_type` | `varchar(10)` | `DEBIT` (default), `CREDIT` |
| `is_active` | `boolean` | Default `True` |
| `created_at` | `timestamp` | Auto-set on create |
| `updated_at` | `timestamp` | Auto-updated on save |

Database constraint: `uq_business_partners_company_code` on `(company, partner_code)`.
Indexes: `(company, partner_code)`, `(company, partner_type)`, `(company, is_active)`.

## 4. Entity Relationships
- `Company` 1 → N `BusinessPartner` (`PROTECT` prevents deleting a company with partners).
- Future consumers (`Purchase`, `Sales`, `Payment`, `Receipt`, `JournalLine`) reference `BusinessPartner` by UUID FK with `PROTECT`.

## 5. API Endpoints
Base path: `/api/v1/partners/`

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/v1/partners/` | List partners (paginated, search, filters) |
| `POST` | `/api/v1/partners/` | Create partner |
| `GET` | `/api/v1/partners/{id}/` | Retrieve partner detail |
| `PUT` | `/api/v1/partners/{id}/` | Full update partner |
| `PATCH` | `/api/v1/partners/{id}/` | Partial update partner |
| `DELETE` | `/api/v1/partners/{id}/` | Soft deactivate partner |
| `POST` | `/api/v1/partners/{id}/activate/` | Activate partner |
| `POST` | `/api/v1/partners/{id}/deactivate/` | Soft deactivate partner |

## 6. Request & Response Examples

**Create Request (`POST /api/v1/partners/`):**
```json
{
  "partner_code": "CUST-001",
  "name": "Acme Retail",
  "partner_type": "CUSTOMER",
  "email": "billing@acmeretail.test",
  "phone": "9876543210",
  "address": "100 Main Street",
  "city": "Pune",
  "state": "MH",
  "country": "India",
  "pincode": "411001",
  "opening_balance": "500.0000",
  "balance_type": "DEBIT"
}
```

**Success Response (`201 Created`):**
```json
{
  "success": true,
  "data": {
    "id": "uuid",
    "company_id": "company-uuid",
    "partner_code": "CUST-001",
    "name": "Acme Retail",
    "partner_type": "CUSTOMER",
    "email": "billing@acmeretail.test",
    "phone": "9876543210",
    "address": "100 Main Street",
    "city": "Pune",
    "state": "MH",
    "country": "India",
    "pincode": "411001",
    "opening_balance": "500.0000",
    "balance_type": "DEBIT",
    "is_active": true,
    "created_at": "2026-12-06T08:00:00Z",
    "updated_at": "2026-12-06T08:00:00Z"
  },
  "errors": null,
  "meta": {}
}
```

## 7. Validation Rules
- `name` and `partner_code` are required and trimmed (non-blank).
- `partner_code` must be unique within the active `company` (case-insensitive check in serializer + DB unique constraint).
- `partner_type` must be `CUSTOMER`, `SUPPLIER`, or `BOTH`.
- `opening_balance` must be a non-negative `Decimal` (`>= 0.0000`).
- `balance_type` must be `DEBIT` or `CREDIT`.

## 8. Permission Rules
Enforced by `CanManagePartners` (`companies.permissions.CanManagePartners`):
- **Read (`GET`, `HEAD`, `OPTIONS`)**: Any authenticated user with an active `CompanyUser` membership in the active company (`Admin`, `Accountant`, `Sales`, `Purchase`, `Viewer`).
- **Write (`POST`, `PUT`, `PATCH`, `DELETE`, `activate`, `deactivate`)**: `Admin` or `Accountant` only.

## 9. Company Isolation Implementation
- `HasActiveCompanyMembership` resolves `request.active_company` by validating `X-Company-ID` (or primary membership) against `CompanyUser(user=request.user, is_active=True, company__is_active=True)`.
- `get_company_partners(company=request.active_company)` filters all queryset operations by `company`.
- Accessing another company's partner UUID returns `404 Not Found`; spoofing an unauthorized `X-Company-ID` returns `403 Forbidden`.

## 10. Backend Folder Structure
```text
backend/partners/
├── __init__.py
├── admin.py
├── apps.py
├── migrations/
│   └── 0001_initial.py
├── models.py
├── permissions.py
├── selectors.py
├── serializers.py
├── services.py
├── test_api.py
├── tests.py
├── urls.py
└── views.py
```

## 11. Integration Points with Other Modules
- **Sales & Customer Receipts**: Query `partners.selectors.get_active_customers(company=...)` (`CUSTOMER` or `BOTH`).
- **Purchases & Supplier Payments**: Query `partners.selectors.get_active_suppliers(company=...)` (`SUPPLIER` or `BOTH`).
- **Activity Logs**: `partners.services` emits `PARTNER_CREATED`, `PARTNER_UPDATED`, `PARTNER_ACTIVATED`, and `PARTNER_DEACTIVATED`.

## 12. Testing Instructions
```powershell
cd E:\Nexus_ERP\backend
$env:USE_SQLITE_FOR_TESTS="True"
.\venv\Scripts\python.exe -m pytest partners/ -v
```
