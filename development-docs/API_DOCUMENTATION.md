# Nexus ERP API Documentation

## 1. Purpose

This document defines the initial REST API contract for Nexus ERP. The frontend must follow this contract instead of inventing field names or endpoint behavior.

The first implementation should use Django REST Framework and JWT or token authentication. CORS must permit only approved development/frontend origins.

## 2. API Base Convention

- Local API: `http://127.0.0.1:8000/api/`
- Format: JSON
- Authentication: `Authorization: Bearer <access-token>`
- Standard content type: `application/json`
- API version for the MVP: `/api/v1/`

Example:

```text
http://127.0.0.1:8000/api/v1/companies/
```

## 3. Standard Response Format

Successful response:

```json
{
  "success": true,
  "data": {},
  "errors": null,
  "meta": {}
}
```

Validation or request error:

```json
{
  "success": false,
  "data": null,
  "errors": {
    "field_name": ["This field is required."]
  },
  "meta": {}
}
```

## 4. Pagination

Paginated list response:

```json
{
  "success": true,
  "data": {
    "count": 20,
    "next": "/api/v1/items/?page=2",
    "previous": null,
    "results": []
  },
  "errors": null,
  "meta": {}
}
```

Supported query parameters:

```text
page
page_size
search
ordering
is_active
```

## 5. Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/auth/login/` | Login and return access/refresh tokens |
| POST | `/api/v1/auth/logout/` | Revoke or blacklist the refresh token |
| POST | `/api/v1/auth/refresh/` | Refresh an access token |
| GET | `/api/v1/auth/me/` | Return the current user and permissions |
| POST | `/api/v1/auth/change-password/` | Change the current password |

Login request:

```json
{
  "username": "accountant",
  "password": "example-password"
}
```

Login response:

```json
{
  "success": true,
  "data": {
    "access": "token",
    "refresh": "token",
    "user": {
      "id": "uuid",
      "username": "accountant",
      "role": "Accountant"
    }
  },
  "errors": null,
  "meta": {}
}
```

## 6. Companies

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/company/` | Current company |
| PUT/PATCH | `/api/v1/company/` | Update company |

Example fields:

```json
{
  "name": "Nexus Trading",
  "legal_name": "Nexus Trading Private Limited",
  "tax_number": "GST-123",
  "email": "accounts@nexus.test",
  "phone": "9999999999",
  "address": "Address",
  "currency_code": "INR",
  "fiscal_year_start_month": 4
}
```

## 7. Roles and Users

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/users/` | List users |
| POST | `/api/v1/users/` | Create user |
| GET | `/api/v1/users/{id}/` | Retrieve user |
| PATCH | `/api/v1/users/{id}/` | Update user |
| DELETE | `/api/v1/users/{id}/` | Deactivate user |
| GET | `/api/v1/roles/` | List roles |

Never return password fields in user responses.

## 8. Account Groups & Chart of Accounts

### 8.1 Account Groups

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/account-groups/` | List account groups |
| POST | `/api/v1/account-groups/` | Create account group |
| GET | `/api/v1/account-groups/{id}/` | Retrieve account group |
| PATCH | `/api/v1/account-groups/{id}/` | Update account group |
| DELETE | `/api/v1/account-groups/{id}/` | Delete account group (blocked if referenced by ledgers) |

Query parameters:

```text
group_type   (Asset, Liability, Income, Expense, Equity)
is_active    (true, false)
search       (searches group_name, group_code, description)
ordering     (group_name, group_code, group_type, created_at)
```

Account group request fields:

```json
{
  "group_code": "AST-01",
  "group_name": "Current Assets",
  "group_type": "Asset",
  "description": "Cash, bank, and receivables",
  "is_active": true
}
```

### 8.2 Ledgers

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/ledgers/` | List ledgers |
| POST | `/api/v1/ledgers/` | Create ledger |
| GET | `/api/v1/ledgers/{id}/` | Retrieve ledger |
| PATCH | `/api/v1/ledgers/{id}/` | Update ledger |
| DELETE | `/api/v1/ledgers/{id}/` | Deactivate ledger (soft delete) |

Query parameters:

```text
account_group  (AccountGroup UUID)
balance_type   (Debit, Credit)
is_active      (true, false)
search         (searches ledger_name, ledger_code, notes, account_group__group_name)
ordering       (ledger_name, ledger_code, opening_balance, balance_type, created_at)
```

Ledger request fields:

```json
{
  "ledger_code": "LDG-001",
  "ledger_name": "Cash in Hand",
  "account_group": "account-group-uuid",
  "opening_balance": "10000.0000",
  "balance_type": "Debit",
  "notes": "Main office cash",
  "is_active": true
}
```

## 9. Business Partners

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/partners/` | List partners (paginated, searchable, filterable) |
| POST | `/api/v1/partners/` | Create partner |
| GET | `/api/v1/partners/{id}/` | Retrieve partner |
| PUT | `/api/v1/partners/{id}/` | Full update partner |
| PATCH | `/api/v1/partners/{id}/` | Partial update partner |
| DELETE | `/api/v1/partners/{id}/` | Soft deactivate partner (`is_active=false`) |
| POST | `/api/v1/partners/{id}/activate/` | Reactivate partner (`is_active=true`) |
| POST | `/api/v1/partners/{id}/deactivate/` | Soft deactivate partner (`is_active=false`) |

Query parameters:

```text
page
page_size
search        # matches name, partner_code, email, city
partner_type  # CUSTOMER, SUPPLIER, BOTH
is_active     # true, false
ordering      # name, partner_code, created_at
```

Partner request fields:

```json
{
  "partner_code": "CUST-001",
  "name": "Sample Customer",
  "partner_type": "CUSTOMER",
  "email": "customer@example.com",
  "phone": "1234567890",
  "address": "100 Main Street",
  "city": "Pune",
  "state": "Maharashtra",
  "country": "India",
  "pincode": "411001",
  "opening_balance": "0.0000",
  "balance_type": "DEBIT",
  "is_active": true
}
```

## 10. Items

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/items/` | List items |
| POST | `/api/v1/items/` | Create item |
| GET | `/api/v1/items/{id}/` | Retrieve item |
| PATCH | `/api/v1/items/{id}/` | Update item |
| DELETE | `/api/v1/items/{id}/` | Deactivate item |

Recommended item payload:

```json
{
  "name": "Laptop",
  "code": "ITEM-001",
  "item_type": "Goods",
  "unit": "pcs",
  "sales_price": "50000.0000",
  "purchase_price": "42000.0000",
  "track_stock": true,
  "opening_stock_quantity": "10.0000",
  "inventory_account": "account-uuid",
  "sales_account": "account-uuid",
  "purchase_account": "account-uuid",
  "is_active": true
}
```

## 11. Sales Invoices

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/sales-invoices/` | List sales invoices |
| POST | `/api/v1/sales-invoices/` | Create draft sales invoice |
| GET | `/api/v1/sales-invoices/{id}/` | Retrieve invoice |
| PATCH | `/api/v1/sales-invoices/{id}/` | Update draft invoice |
| POST | `/api/v1/sales-invoices/{id}/post/` | Post invoice |
| POST | `/api/v1/sales-invoices/{id}/cancel/` | Cancel and reverse invoice |

Example create payload:

```json
{
  "invoice_number": "SALE-001",
  "partner": "partner-uuid",
  "invoice_date": "2026-11-28",
  "due_date": "2026-12-28",
  "discount_amount": "0.0000",
  "tax_amount": "0.0000",
  "reference_number": "",
  "notes": "",
  "lines": [
    {
      "item": "item-uuid",
      "description": "Laptop",
      "quantity": "2.0000",
      "unit_price": "50000.0000",
      "discount_amount": "0.0000",
      "tax_amount": "18000.0000"
    }
  ]
}
```

## 12. Purchase Bills

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/purchase-bills/` | List purchase bills |
| POST | `/api/v1/purchase-bills/` | Create draft purchase bill |
| GET | `/api/v1/purchase-bills/{id}/` | Retrieve purchase bill |
| PATCH | `/api/v1/purchase-bills/{id}/` | Update draft purchase bill |
| POST | `/api/v1/purchase-bills/{id}/post/` | Post purchase bill |
| POST | `/api/v1/purchase-bills/{id}/cancel/` | Cancel and reverse purchase bill |

## 13. Receipts

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/receipts/` | List receipts |
| POST | `/api/v1/receipts/` | Create and post receipt |
| GET | `/api/v1/receipts/{id}/` | Retrieve receipt |
| POST | `/api/v1/receipts/{id}/cancel/` | Cancel receipt |

Payload:

```json
{
  "receipt_number": "REC-001",
  "customer": "partner-uuid",
  "receipt_date": "2026-11-28",
  "amount": "100000.0000",
  "payment_account": "account-uuid",
  "reference_number": "NEFT-123",
  "allocations": [
    {
      "invoice": "invoice-uuid",
      "amount": "100000.0000"
    }
  ]
}
```

## 14. Payments

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/payments/` | List payments |
| POST | `/api/v1/payments/` | Create and post payment |
| GET | `/api/v1/payments/{id}/` | Retrieve payment |
| POST | `/api/v1/payments/{id}/cancel/` | Cancel payment |

The payment payload follows the same structure as a receipt, with `supplier` instead of `customer`.

## 15. Ledgers and Reports

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/reports/ledger/` | Account or partner ledger |
| GET | `/api/v1/reports/trial-balance/` | Trial balance |
| GET | `/api/v1/reports/profit-loss/` | Profit and Loss |
| GET | `/api/v1/reports/balance-sheet/` | Balance Sheet |
| GET | `/api/v1/reports/item-stock/` | Item stock summary |
| GET | `/api/v1/reports/receivables/` | Receivables aging |
| GET | `/api/v1/reports/payables/` | Payables aging |

Report query parameters:

```text
from_date
to_date
account
partner
item
```

## 16. HTTP Status Codes

| Status | Meaning |
|---|---|
| 200 | Request succeeded |
| 201 | Resource created |
| 204 | Resource deleted/deactivated successfully |
| 400 | Invalid request or validation failure |
| 401 | Missing or invalid authentication |
| 403 | Authenticated but not permitted |
| 404 | Resource not found or not in the company |
| 409 | State conflict, for example editing a posted invoice |
| 500 | Unexpected server error |

## 17. Permissions

The MVP permissions should include:

| Action | Minimum Role |
|---|---|
| View master data | Viewer |
| Create/update master data | Accountant |
| Create sales invoice | Sales |
| Create purchase bill | Purchase |
| Post/cancel accounting document | Accountant or Admin |
| View reports | Accountant or Admin |
| Manage users | Admin |
| Change company setup | Admin |

Every object query must be filtered by the authenticated user's company.

## 18. API Testing Examples

The first test cases must cover:

- Login with valid and invalid credentials
- Access denied without a token
- Access denied outside the user's company
- Create and update draft invoices
- Reject editing posted invoices
- Successful posting creates one balanced journal entry
- Cancellation reverses the original journal entry
- Receipt allocation cannot exceed invoice or receipt balance
- Payment allocation cannot exceed purchase bill or payment balance
- Profit and Loss and Balance Sheet totals reconcile
