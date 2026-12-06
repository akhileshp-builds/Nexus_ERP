# Nexus ERP MVP and Module Scope

## 1. Product Goal

Build a simple modular accounting ERP that allows a small organization to:

- Configure its company and chart of accounts
- Maintain customers, suppliers, and inventory items
- Create sales and purchase documents
- Record receipts and payments
- Generate accounting ledgers and basic financial reports

The MVP is an accounting learning project, not a complete commercial ERP.

## 2. MVP Definition

The first usable release must include all of the following:

1. Secure login and role-based access
2. Company setup
3. Chart-of-account creation
4. Customer and supplier creation
5. Item creation
6. Sales invoice creation and posting
7. Purchase bill creation and posting
8. Receipt and payment creation
9. Invoice allocation
10. Ledger postings
11. Trial balance
12. Profit and Loss
13. Balance Sheet
14. Basic item stock report
15. Shared test data and automated tests

A team may demo the MVP once an Accountant can create master data, post sales and purchases, record payment activity, and view reconciled reports.

## 3. Modules

### 3.1 Authentication and Users

Included:

- Login and logout
- Access and refresh token handling
- Current-user profile
- Password change
- Basic roles and permissions
- Company access isolation

Deferred:

- Single sign-on
- Password reset through email
- Two-factor authentication
- Advanced permission matrix

### 3.2 Company and Settings

Included:

- Company details
- Address and tax number
- Base currency
- Fiscal year start month
- Basic system configuration

Deferred:

- Multi-company switching
- Branch management
- Multi-currency accounting
- Automated tax configuration

### 3.3 Chart of Accounts

Included:

- Account code and name
- Account types
- Optional account hierarchy
- Account activation/deactivation

Deferred:

- Import/export templates
- Complex consolidation
- Multiple accounting dimensions

### 3.4 Business Partners

Status: **Backend API & Models Implemented** (`partners` app)

Included:

- Customer records (`CUSTOMER`)
- Supplier records (`SUPPLIER`)
- Customer/supplier combined records (`BOTH`)
- Opening balance (`DECIMAL(18,4)`) and balance type (`DEBIT`/`CREDIT`)
- Contact and address fields (`address`, `city`, `state`, `country`, `pincode`)
- Soft activation/deactivation (`is_active`) and company-scoped `partner_code` uniqueness

Deferred:

- Credit limits
- Price lists
- Customer/supplier statements by email
- Complex address books

### 3.5 Items

Included:

- Goods and services
- Item code and unit
- Sales and purchase prices
- Optional stock tracking
- Opening stock
- Item account mapping

Deferred:

- Variants
- Product bundles
- Serial/batch tracking
- Multiple warehouses
- Purchase/sales tax classes

### 3.6 Sales

Included:

- Draft sales invoice
- Invoice posting
- Invoice cancellation and reversal
- Customer invoice balance
- Basic discount and tax fields
- Stock decrease for tracked goods

Deferred:

- Quotations
- Sales orders
- Recurring invoices
- E-invoicing
- Shipping documents

### 3.7 Purchases

Included:

- Draft purchase bill
- Bill posting
- Bill cancellation and reversal
- Supplier bill balance
- Basic discount and tax fields
- Stock increase for tracked goods

Deferred:

- Purchase requisitions
- Purchase orders
- Goods received notes
- Vendor credit notes

### 3.8 Receipts and Payments

Included:

- Customer receipt
- Supplier payment
- Cash/bank account selection
- Allocation to one or more open documents
- Cancellation

Deferred:

- Bank reconciliation
- Bank feeds
- Cheque management
- Payment gateway integration

### 3.9 Accounting

Included:

- Journal entries
- Balanced debit/credit lines
- Posting and reversal
- Trial balance
- Ledger

Deferred:

- Manual recurring journals
- Budgets
- Cost centres
- Accounting periods and locks
- Foreign-currency revaluation

### 3.10 Reports

Included:

- Ledger
- Trial balance
- Profit and Loss
- Balance Sheet
- Item stock summary
- Receivables/payables list

Deferred:

- PDF and Excel export
- Scheduled reports
- Cash-flow statement
- Aging charts
- Custom report builder

## 4. MVP User Stories

### Authentication

- As an Admin, I can create a user and assign a role.
- As a user, I can log in and access only my company.
- As a user, I can log out.

### Company and Masters

- As an Accountant, I can configure company information.
- As an Accountant, I can create account codes.
- As a Sales user, I can create customers and items.
- As a Purchase user, I can create suppliers and items.

### Transactions

- As a Sales user, I can create a draft invoice.
- As an Accountant, I can post or cancel a sales invoice.
- As a Purchase user, I can create a draft purchase bill.
- As an Accountant, I can post or cancel a purchase bill.
- As an Accountant, I can allocate a receipt to open invoices.
- As an Accountant, I can allocate a payment to open purchase bills.

### Reports

- As an Accountant, I can view the ledger for an account.
- As an Accountant, I can view a trial balance.
- As an Accountant, I can view Profit and Loss and Balance Sheet reports.
- As an Accountant, I can view outstanding receivables and payables.

## 5. Acceptance Criteria for Release 1

Release 1 is complete when:

- All MVP user stories pass manual testing.
- Backend API tests pass.
- React component tests pass for major forms.
- Sales and purchase posting create balanced journal entries.
- A cancelled document creates an opposite reversing entry.
- Ledger and reports update immediately after posting.
- No posted transaction can be modified directly.
- Receipt/payment allocations cannot exceed balances.
- Two companies cannot see or modify each other's records.
- Django migrations run from an empty PostgreSQL database.
- Setup, database, API, accounting, and contribution documentation is up to date.

## 6. Release Plan

### Release 1

- Authentication
- Company and account setup
- Customers, suppliers, and items
- Sales and purchases
- Receipts and payments
- Ledger and basic reports

### Release 2

- Opening balances
- Receivables/payables aging
- PDF/Excel reports
- Purchase/sales orders
- Better inventory valuation

### Release 3

- Bank reconciliation
- Approval workflows
- Audit logs
- Multi-currency
- Branch or multi-company support
