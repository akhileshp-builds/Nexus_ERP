# Nexus ERP Database Schema Documentation

## 1. Purpose

This document defines the first database schema for Nexus ERP. It is the starting contract for Django models, migrations, API serializers, and frontend forms.

The MVP uses PostgreSQL. The schema is designed for a small accounting system and must not store calculated totals by copy-pasting values from ledger entries.

## 2. General Conventions

All tables should use these conventions unless explicitly listed otherwise:

- `id`: UUID or Django integer primary key
- `created_at`: timestamp set automatically
- `updated_at`: timestamp updated on every save
- `is_active`: boolean for soft deactivation
- `company`: foreign key required for company-owned records
- Monetary values: `DECIMAL(18, 4)`
- Quantities: `DECIMAL(18, 4)`
- Currency code: ISO 4217, for example `USD` or `INR`
- No deletion should permanently remove posted accounting data. Use cancellation or reverse entries.

## 3. Core Tables

### 3.1 Company

Stores the tenant/company profile.

| Field | Type | Rules |
|---|---|---|
| id | UUID/PK | Required |
| name | varchar(200) | Required |
| legal_name | varchar(200) | Optional |
| tax_number | varchar(100) | Optional, unique within company |
| email | varchar(254) | Optional |
| phone | varchar(30) | Optional |
| address | text | Optional |
| currency_code | varchar(3) | Required, default `USD` |
| fiscal_year_start_month | small integer | 1–12 |
| is_active | boolean | Default true |
| created_at | timestamp | Required |
| updated_at | timestamp | Required |

### 3.2 User

Use Django's default user model or a custom user model created before the first migration.

Additional fields:

| Field | Type | Rules |
|---|---|---|
| company | foreign key | Required for normal users |
| role | foreign key | Required |
| is_active | boolean | Default true |

Add a unique constraint on `(company, username)` or `(company, email)` when a company may contain an identically named account belonging to another company.

### 3.3 Role

| Field | Type | Rules |
|---|---|---|
| id | UUID/PK | Required |
| company | foreign key | Required |
| name | varchar(100) | Required |
| permissions | JSON or many-to-many permissions | Required |

Initial roles:

- `Admin`
- `Accountant`
- `Sales`
- `Purchase`
- `Viewer`

## 4. Master Data

### 4.1 Account

Represents the chart of accounts.

| Field | Type | Rules |
|---|---|---|
| id | UUID/PK | Required |
| company | foreign key | Required |
| code | varchar(50) | Required, unique with company |
| name | varchar(200) | Required |
| account_type | enum | Asset, Liability, Equity, Income, Expense |
| parent | self foreign key | Nullable |
| is_posting_account | boolean | Default true |
| is_active | boolean | Default true |

Recommended reserved accounts:

- Accounts Receivable
- Accounts Payable
- Sales
- Sales Discount
- Purchase
- Purchase Discount
- Inventory
- Cost of Goods Sold
- Cash
- Bank

Do not allow postings to parent/non-posting accounts.

### 4.2 BusinessPartner

Used for customers and suppliers.

| Field | Type | Rules |
|---|---|---|
| id | UUID/PK | Required |
| company | foreign key | Required |
| partner_type | enum | Customer, Supplier, Both |
| name | varchar(200) | Required |
| code | varchar(50) | Unique with company |
| email | varchar(254) | Optional |
| phone | varchar(30) | Optional |
| billing_address | text | Optional |
| shipping_address | text | Optional |
| tax_number | varchar(100) | Optional |
| opening_balance | decimal | Default zero |
| balance_date | date | Required if opening balance is not zero |
| is_active | boolean | Default true |

### 4.3 Item

| Field | Type | Rules |
|---|---|---|
| id | UUID/PK | Required |
| company | foreign key | Required |
| name | varchar(200) | Required |
| code | varchar(50) | Required, unique with company |
| item_type | enum | Goods, Service |
| unit | varchar(30) | Required |
| sales_price | decimal | Default zero |
| purchase_price | decimal | Default zero |
| track_stock | boolean | Default false |
| opening_stock_quantity | decimal | Default zero |
| inventory_account | foreign key | Nullable |
| sales_account | foreign key | Required for goods/services sold |
| purchase_account | foreign key | Required for goods/services purchased |
| is_active | boolean | Default true |

## 5. Transactions

### 5.1 Invoice

Generic invoice table for sales and purchases.

| Field | Type | Rules |
|---|---|---|
| id | UUID/PK | Required |
| company | foreign key | Required |
| invoice_type | enum | Sales, Purchase |
| invoice_number | varchar(100) | Required, unique with company/type |
| partner | foreign key | Required |
| invoice_date | date | Required |
| due_date | date | Required and normally not before invoice date |
| status | enum | Draft, Posted, PartiallyPaid, Paid, Cancelled |
| subtotal | decimal | Computed and validated |
| tax_amount | decimal | Default zero |
| discount_amount | decimal | Default zero |
| grand_total | decimal | Computed and validated |
| paid_amount | decimal | Default zero and derived from allocations |
| reference_number | varchar(100) | Optional |
| notes | text | Optional |
| journal_entry | foreign key | Set after posting |

### 5.2 InvoiceLine

| Field | Type | Rules |
|---|---|---|
| id | UUID/PK | Required |
| invoice | foreign key | Cascade deletion allowed only for draft |
| item | foreign key | Required |
| description | varchar(255) | Optional |
| quantity | decimal | Greater than zero |
| unit_price | decimal | Greater than or equal to zero |
| discount_amount | decimal | Default zero |
| tax_amount | decimal | Default zero |
| line_total | decimal | Computed |

### 5.3 Receipt

A customer receipt reduces accounts receivable and increases cash/bank.

| Field | Type | Rules |
|---|---|---|
| id | UUID/PK | Required |
| company | foreign key | Required |
| receipt_number | varchar(100) | Unique with company |
| customer | foreign key | Required |
| receipt_date | date | Required |
| amount | decimal | Greater than zero |
| payment_account | foreign key | Cash or bank account |
| reference_number | varchar(100) | Optional |
| status | enum | Draft, Posted, Cancelled |
| journal_entry | foreign key | Set after posting |

### 5.4 Payment

A supplier payment reduces accounts payable and decreases cash/bank.

| Field | Type | Rules |
|---|---|---|
| id | UUID/PK | Required |
| company | foreign key | Required |
| payment_number | varchar(100) | Unique with company |
| supplier | foreign key | Required |
| payment_date | date | Required |
| amount | decimal | Greater than zero |
| payment_account | foreign key | Cash or bank account |
| reference_number | varchar(100) | Optional |
| status | enum | Draft, Posted, Cancelled |
| journal_entry | foreign key | Set after posting |

### 5.5 InvoiceAllocation

Links a receipt or payment to one or more invoices.

| Field | Type | Rules |
|---|---|---|
| id | UUID/PK | Required |
| transaction_type | enum | Receipt, Payment |
| transaction_id | UUID | Required |
| invoice | foreign key | Required |
| amount | decimal | Greater than zero |

Avoid a database foreign key from a polymorphic `transaction_id`; create separate receipt/payment allocation tables if a strict foreign key is required.

## 6. Accounting Tables

### 6.1 JournalEntry

| Field | Type | Rules |
|---|---|---|
| id | UUID/PK | Required |
| company | foreign key | Required |
| entry_number | varchar(100) | Required, unique with company |
| entry_date | date | Required |
| posting_date | timestamp | Set only when posted |
| status | enum | Draft, Posted, Reversed, Cancelled |
| source_type | varchar(100) | Example: SalesInvoice |
| source_id | UUID | Nullable |
| description | text | Optional |

### 6.2 JournalLine

| Field | Type | Rules |
|---|---|---|
| id | UUID/PK | Required |
| journal_entry | foreign key | Required |
| account | foreign key | Required posting account |
| debit | decimal | Greater than or equal to zero |
| credit | decimal | Greater than or equal to zero |
| partner | foreign key | Optional |

A journal entry is valid only when total debits equal total credits.

## 7. Inventory Table

For the MVP, inventory movement can be recorded separately.

### 7.1 StockMovement

| Field | Type | Rules |
|---|---|---|
| id | UUID/PK | Required |
| company | foreign key | Required |
| item | foreign key | Required |
| movement_type | enum | Opening, Sale, Purchase, Adjustment |
| quantity | decimal | Positive for receipt/increase, negative for issue/decrease |
| unit_cost | decimal | Required for purchases and opening stock |
| movement_date | timestamp | Required |
| source_type | varchar(100) | Example: SalesInvoice |
| source_id | UUID | Required where applicable |

## 8. Relationships

- Company owns users, roles, accounts, partners, items, invoices, receipts, payments, journal entries, and stock movements.
- Partner can have many invoices, receipts, or payments.
- Invoice can have many invoice lines.
- Invoice can have a journal entry.
- Receipt or payment can be allocated to one or more invoices.
- Journal entry can have many journal lines.
- Account can be the parent of another account.
- Item belongs to sales, purchase, and optional inventory accounts.

## 9. Required Constraints

- A journal line cannot have both debit and credit greater than zero.
- Journal entry debit total must equal credit total.
- Invoice line quantity must be greater than zero.
- Invoice number must be unique for `(company, invoice_type, invoice_number)`.
- Receipt/payment amount must not exceed the relevant unallocated amount.
- An invoice allocation cannot exceed the invoice balance.
- Posted or cancelled records cannot be edited; create a cancellation or reversal instead.
- Draft invoices may be deleted. Posted invoices must be cancelled and reversed.
- Foreign keys must use `PROTECT` or `RESTRICT` for posted accounting records.

## 10. Proposed ER Diagram

```mermaid
erDiagram
    COMPANY ||--o{ USER : owns
    COMPANY ||--o{ ROLE : owns
    COMPANY ||--o{ ACCOUNT : owns
    COMPANY ||--o{ BUSINESS_PARTNER : owns
    COMPANY ||--o{ ITEM : owns
    COMPANY ||--o{ INVOICE : owns
    COMPANY ||--o{ RECEIPT : owns
    COMPANY ||--o{ PAYMENT : owns
    COMPANY ||--o{ JOURNAL_ENTRY : owns

    ACCOUNT ||--o{ ACCOUNT : parent
    BUSINESS_PARTNER ||--o{ INVOICE : receives
    INVOICE ||--|{ INVOICE_LINE : contains
    ITEM ||--o{ INVOICE_LINE : appears
    INVOICE ||--o| JOURNAL_ENTRY : posts
    RECEIPT ||--o| JOURNAL_ENTRY : posts
    PAYMENT ||--o| JOURNAL_ENTRY : posts
    JOURNAL_ENTRY ||--|{ JOURNAL_LINE : contains
    ACCOUNT ||--o{ JOURNAL_LINE : used_by
    RECEIPT ||--o{ INVOICE_ALLOCATION : allocates
    PAYMENT ||--o{ INVOICE_ALLOCATION : allocates
    INVOICE ||--o{ INVOICE_ALLOCATION : has
    ITEM ||--o{ STOCK_MOVEMENT : moves
```
