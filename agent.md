# AGENT.md — Accounting Software Project

> Project instructions for Google Antigravity and any AI coding agent working in this repository.
> Treat this file as the source of truth for project scope, architecture, rules, and coding conventions.
> If an implementation decision is unclear, inspect the existing code and ask before introducing a new pattern.

## 1. Project goal and scope

Build a multi-company accounting application for small businesses.

### Current modules only

1. Company Profile
2. Dashboard
3. Business Partners (customer, supplier, or both)
4. Item Master
5. Ledger Creation and Account Groups
6. Purchase
7. Supplier Payment
8. Sales
9. Customer Receipt
10. Supporting accounting journal entries and activity logs

Do not add new user-facing modules unless the project owner explicitly requests them. In particular, do not independently add GST/tax filing, inventory management, stock adjustments, purchase returns, sales returns, payroll, banking reconciliation, expense claims, financial-year management, or advanced reporting.

Supporting database models and services are allowed when required to make the listed modules correct (for example, invoice lines, payment allocations, receipt allocations, journal entries, and journal lines). They are not separate UI modules.

## 2. Technology stack

| Layer             | Technology                                                                       | Usage                                    |
| ----------------- | -------------------------------------------------------------------------------- | ---------------------------------------- |
| Frontend          | React                                                                            | Application UI                           |
| Frontend language | React JSX (JavaScript ES6+)                                                      | Component-based UI and API contracts     |
| Backend           | Python + Django                                                                  | Business logic and data access           |
| API               | Django REST Framework                                                            | REST endpoints, serializers, permissions |
| Database          | PostgreSQL                                                                       | Primary relational database              |
| Database hosting  | Supabase                                                                         | Managed PostgreSQL                       |
| File storage      | Supabase Storage                                                                 | Company logos and item images            |
| Authentication    | Django authentication unless an approved Supabase Auth integration is documented | Identity and sessions/tokens             |
| Version control   | Git + GitHub                                                                     | Branches, pull requests, reviews         |

Do not connect React directly to PostgreSQL. React must communicate with Django through the API. Django is the trusted layer for authorization, validation, accounting calculations, and writes.

Use Supabase primarily for hosted PostgreSQL and file storage. Do not introduce Supabase Edge Functions or direct client-side table writes unless the project owner approves the architecture.

## 3. High-level architecture

```text
React application
    |
    | HTTPS / JSON REST API
    v
Django + Django REST Framework
    |
    +-- companies app
    +-- partners app
    +-- items app
    +-- accounts app
    +-- purchases app
    +-- payments app
    +-- sales app
    +-- receipts app
    +-- accounting app
    +-- dashboard app
    +-- activity_logs app
    |
    v
Supabase-hosted PostgreSQL

React upload request -> Django authorization -> Supabase Storage
```

### Backend app responsibilities

| Django app      | Responsibility                                                |
| --------------- | ------------------------------------------------------------- |
| `companies`     | Company profile and company-user membership                   |
| `partners`      | Business partner records and customer/supplier classification |
| `items`         | Units and item master                                         |
| `accounts`      | Account groups and ledgers                                    |
| `purchases`     | Purchase invoices and purchase invoice lines                  |
| `payments`      | Supplier payments and payment allocations                     |
| `sales`         | Sales invoices and sales invoice lines                        |
| `receipts`      | Customer receipts and receipt allocations                     |
| `accounting`    | Journal entries, journal lines, posting and reversal services |
| `dashboard`     | Read-only summaries and sales comparison data                 |
| `activity_logs` | User activity history                                         |

Keep app boundaries clear. Put shared utilities in a small `common` package only when they are genuinely shared. Avoid circular imports; use service functions and documented interfaces.

### Frontend structure

```text
src/
  app/                 # app bootstrap, routing, providers
  components/          # reusable UI components
  features/
    companies/
    dashboard/
    partners/
    items/
    accounts/
    purchases/
    payments/
    sales/
    receipts/
  services/            # API client and shared request handling
  hooks/
  utils/
```

Organize frontend code by business feature, not by a global frontend/backend split.

## 4. Core data relationships

- A company owns its users/memberships, business partners, items, units, account groups, ledgers, and transactions.
- Every company-owned record must contain `company_id` directly or be reachable through a parent record with a validated company relationship.
- A business partner can be a `CUSTOMER`, `SUPPLIER`, or `BOTH`.
- Purchases reference a supplier/business partner.
- Sales reference a customer/business partner.
- Purchase lines and sales lines reference item master records.
- A purchase can have multiple purchase lines; a sale can have multiple sales lines.
- Supplier payments can be allocated across one or more purchase invoices.
- Customer receipts can be allocated across one or more sales invoices.
- Posted financial transactions create balanced journal entries.
- Journal lines reference ledgers and may reference a business partner for partner-level balances.
- Dashboard values are calculated from posted transaction/accounting data. Do not maintain independent editable dashboard totals.

### Business partner address

The Business Partner model must include:

- `address`
- `city`
- `state`
- `country`
- `pincode`

Use nullable/optional address fields unless the product owner specifies otherwise.

### Important accounting design rules

- Use `Decimal` in Python and `NUMERIC`/`DECIMAL` in PostgreSQL for all money and quantities requiring precision. Never use floating-point values for money.
- Store the transaction's unit price and line total on each invoice line. Do not rely on the current item master price to recalculate old invoices.
- Calculate invoice totals on the backend. The frontend may preview totals but is not authoritative.
- A posted journal entry must balance: total debit equals total credit.
- A posted transaction and its journal entries must be written in one database transaction (`transaction.atomic()`).
- Draft transactions must not affect posted accounting balances or dashboard totals.
- Do not silently edit or delete posted financial transactions. Use a controlled reversal/cancellation workflow and preserve the audit trail.
- Payment and receipt allocations must not exceed the unallocated payment/receipt amount or the invoice's remaining balance.
- A cash/bank transaction must identify the appropriate cash or bank ledger/account.
- For immediate cash/bank purchase or sale, create the related settlement/accounting records atomically. For credit transactions, leave the balance outstanding.
- Opening balances must have an explicit debit/credit nature. Do not infer the nature from a positive/negative sign alone.
- Do not assume tax calculations are in scope. Keep the schema extensible, but do not add tax features without approval.

## 5. Multi-company security and data isolation

This application is multi-company. Company isolation is mandatory.

- Derive the active company from the authenticated user's authorized company membership. Never trust a `company_id` supplied by the browser without checking membership.
- Filter every list, detail, update, delete, and aggregate query by the active company.
- Validate that every related object belongs to the same company before saving (partner, item, ledger, invoice, allocation, etc.).
- Prevent users from accessing another company's records by changing a UUID in a URL or request body.
- Apply permission checks on the backend. Hiding a button in React is not authorization.
- Never expose Supabase service-role keys, database credentials, Django secret keys, or private tokens in frontend code or committed files.
- Use environment variables and provide `.env.example` with placeholders only.
- Add tests specifically for cross-company access attempts.

## 6. API conventions

- Use RESTful endpoints and Django REST Framework serializers/viewsets where appropriate.
- Use plural resource names, for example `/api/v1/partners/` and `/api/v1/purchases/`.
- Use JSON request/response bodies.
- Return appropriate HTTP status codes: `200`, `201`, `204`, `400`, `401`, `403`, `404`, `409`, and `500` as applicable.
- Keep response shapes and error formats consistent across apps.
- Validate input in serializers and enforce critical invariants again in service/database layers where appropriate.
- Use pagination and filtering for list endpoints.
- Support search and active/inactive filtering for master data.
- Use explicit transaction action endpoints, such as `POST /api/v1/purchases/{id}/post/`, rather than making a normal update silently post an invoice.
- Document required fields, optional fields, allowed enum values, and error cases.
- Never return stack traces or secrets to the client.

## 7. Coding standards

### Python / Django

- Follow PEP 8; use clear, descriptive `snake_case` names.
- Use class names in `PascalCase`.
- Add type hints to service functions and non-trivial helpers.
- Keep views/controllers thin. Put business workflows in service functions.
- Use Django ORM; avoid raw SQL unless there is a clear, documented reason.
- Use `select_related` and `prefetch_related` to avoid N+1 queries.
- Add database indexes for common company-scoped filters and foreign keys where useful.
- Use explicit `on_delete` behavior; never choose cascade deletion for posted financial history without review.
- Keep migrations small, reviewed, and committed.
- Do not modify an already-applied migration to change database history. Create a new migration.
- Use `transaction.atomic()` for multi-record financial operations.
- Use `Decimal` and explicit rounding rules.
- Avoid duplicated business logic across views, serializers, and models.

### React / React JSX (JavaScript)

- Use functional components and hooks.
- Use consistent JavaScript/JSX prop conventions and JSDoc comments where helpful for API data and component props.
- Use feature-based folders and reusable components.
- Keep API calls in service modules, not scattered through components.
- Keep business calculations authoritative on the backend; frontend calculations are display previews only.
- Handle loading, empty, success, and error states.
- Validate forms for usability, then rely on backend validation for correctness.
- Do not hardcode API URLs, company IDs, credentials, or financial totals.
- Avoid oversized components; extract reusable form fields, tables, dialogs, and hooks.

### Naming

- Python variables/functions: `snake_case`
- Python classes / React components: `PascalCase`
- React variables/functions: `camelCase`
- Database tables/columns: follow the existing Django naming convention consistently
- API paths: plural, lowercase, hyphen-free resource names
- Constants: `UPPER_SNAKE_CASE`

## 8. Git and collaboration rules

- Use `main` as the protected stable branch.
- Create one feature branch per Jira task, for example `feature/PARTNER-03-address-fields`.
- Keep commits focused and use meaningful messages.
- Do not commit directly to `main`.
- Open a pull request for every completed task.
- A pull request must include: Jira ID, summary, screenshots for UI changes, migration notes, API changes, and tests performed.
- Do not commit `.env`, credentials, generated secrets, or local database files.
- Coordinate shared model and migration changes before merging.
- Rebase/merge the latest agreed base branch before requesting review.
- Resolve conflicts with the owning developer; do not overwrite another developer's work.

## 9. Testing requirements

Every module task should include tests for:

- Model constraints and relationships
- Valid and invalid serializer input
- CRUD API behavior
- Authentication and permissions
- Company data isolation
- Duplicate codes/numbers
- Decimal calculations and rounding
- Draft versus posted behavior
- Relevant accounting entries and balanced journals
- Payment/receipt allocation limits
- React loading, empty, success, and error states for key screens

Use Django's test framework or the team's agreed pytest setup. Use isolated test data; never run tests against production data.

## 10. Required workflow for the AI agent

Before changing code:

1. Inspect the repository structure, existing instructions, and current implementation.
2. Identify the relevant app, models, API, UI, tests, and migrations.
3. Check the Jira task or user request scope.
4. Reuse existing patterns rather than creating parallel implementations.
5. State any assumptions that affect schema, accounting, or security.

While implementing:

1. Make the smallest complete change that satisfies the task.
2. Preserve existing behavior unless the task explicitly changes it.
3. Add or update tests.
4. Update API documentation and `.env.example` when needed.
5. Do not add unrequested modules, dependencies, fields, or architecture.

Before finishing:

1. Run relevant tests and report the exact commands and results.
2. Check migrations and report whether new migrations were created.
3. Check for secrets and accidental debug code.
4. Summarize changed files and any follow-up work.
5. Never claim tests passed if they were not run.

## 11. Decisions requiring team approval

Ask before:

- Adding a new user-facing module.
- Changing the database architecture or authentication provider.
- Changing a posted accounting transaction's behavior.
- Introducing tax, stock/inventory, returns, or financial-year functionality.
- Adding a new third-party dependency with security or hosting implications.
- Changing shared models used by multiple apps.
- Deleting or rewriting financial records.

## 12. Definition of done

A task is complete only when:

- Its model and relationships are implemented.
- Migrations are created and tested.
- API and permissions work.
- React UI is connected where applicable.
- Validation and error handling are implemented.
- Tests cover the important success and failure paths.
- Company isolation is verified.
- Code is committed on the task branch and reviewed through a pull request.
- Any limitations or uncompleted work are clearly reported.
