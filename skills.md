# SKILLS.md — Skills Required for the Accounting Software Project

This file lists the technical and domain skills needed to build and maintain this project. It is a project skills checklist for developers and AI coding agents, not a list of extra product modules.

## 1. Required skills by area

### A. React and React JSX (JavaScript)

**Required skills**

- React functional components, hooks, props, and state management
- React JSX (JavaScript ES6+) components, props, and state patterns
- React Router or the routing library already installed
- Form handling and client-side validation
- Reusable tables, forms, modals, dropdowns, and layout components
- API integration using the existing HTTP client
- Loading, empty, success, and error states
- Authentication-aware and company-aware UI
- Responsive layouts and accessibility basics

**Used for**

- Company profile
- Business Partner pages
- Item Master
- Ledger and Account Group pages
- Purchase and Sales forms
- Payment and Receipt forms
- Dashboard

### B. Python and Django

**Required skills**

- Python fundamentals, functions, classes, exceptions, and type hints
- Django project and app structure
- Django models, relationships, constraints, indexes, and migrations
- Django ORM querying and optimization
- Django REST Framework serializers, views/viewsets, routers, and permissions
- Authentication and authorization
- Service-layer business logic
- Database transactions with `transaction.atomic()`
- File upload handling and secure storage integration
- Automated testing

**Used for**

- All backend apps and APIs
- Business validation
- Company data isolation
- Transaction posting and allocation workflows

### C. PostgreSQL and database design

**Required skills**

- Relational database design and ER diagrams
- Primary keys, foreign keys, unique constraints, and check constraints
- One-to-one, one-to-many, and many-to-many relationships
- Normalization and avoiding duplicate data
- Transactions, locking basics, and referential integrity
- Indexes and query performance
- `NUMERIC`/`DECIMAL` precision for money
- UUID usage
- Database backup and migration awareness

**Used for**

- Company and user relationships
- Business Partners, Items, Units, Account Groups, and Ledgers
- Purchase/Sales invoices and lines
- Payment/Receipt allocations
- Journal entries and journal lines
- Dashboard queries

### D. Supabase

**Required skills**

- Supabase project setup and PostgreSQL connection
- Secure connection configuration from Django
- Supabase Storage buckets and object paths
- Uploading and retrieving company logos and item images
- Public versus private bucket decisions
- Signed URLs where private files are required
- Environment variable and secret management
- Understanding that service-role keys must never be exposed to React

**Used for**

- Hosted PostgreSQL
- Company logo storage
- Item image storage

### E. Accounting domain knowledge

**Required skills**

- Debit and credit fundamentals
- Assets, liabilities, equity, income, and expenses
- Chart of accounts and ledger groups
- Opening balances and debit/credit balance nature
- Customer receivables and supplier payables
- Cash, bank, and credit transactions
- Purchase and sales invoice lifecycle
- Payment and receipt allocation
- Outstanding balance calculations
- Double-entry bookkeeping
- Journal entries and balanced journal lines
- Draft, posted, and cancelled/reversed transaction states
- Basic reconciliation of invoice totals and allocations

**Used for**

- Ledger Creation
- Purchase and Sales posting
- Supplier Payments and Customer Receipts
- Accounting integration
- Dashboard financial figures

**Important:** Accounting behavior must be agreed by the team before implementation. Do not invent posting rules or assume that a payment method automatically means an invoice is fully settled without creating the corresponding settlement record.

### F. API design and integration

**Required skills**

- REST API conventions
- JSON request and response design
- HTTP status codes
- Pagination, filtering, and search
- Serializer validation and error handling
- API documentation
- CORS and environment configuration
- Frontend/backend contract coordination
- Testing endpoints with the team's API client or an API testing tool

**Used for**

- React-to-Django communication
- Consistent contracts between developers
- Integration of all modules

### G. Git and team collaboration

**Required skills**

- Git clone, status, add, commit, pull, push, fetch, merge, and rebase
- Feature branches linked to Jira tasks
- Pull requests and code reviews
- Merge conflict resolution
- Coordinating shared models and migrations
- Keeping commits focused and readable

**Used for**

- Parallel development by four team members
- Integration and release management

### H. Testing and quality assurance

**Required skills**

- Django model and API tests
- Serializer validation tests
- Permission and company-isolation tests
- React component and form tests using the project's chosen test tools
- API integration testing
- Financial calculation and rounding tests
- Testing invalid inputs and edge cases
- Regression testing after integration

**Used for**

- Verifying each Jira task
- Preventing incorrect balances and cross-company data access
- Confirming the end-to-end purchase/payment and sales/receipt flows

## 2. Skills mapped to the four developers

| Developer                                 | Primary skills to focus on                                                                          | Shared skills                        |
| ----------------------------------------- | --------------------------------------------------------------------------------------------------- | ------------------------------------ |
| Developer 1 — Company & Partners          | Django models, DRF CRUD, authentication, permissions, React forms, Supabase Storage                 | PostgreSQL, Git, testing             |
| Developer 2 — Items & Ledger              | Database design, Django ORM, constraints, React master-data screens, accounting ledger concepts     | PostgreSQL, Git, testing             |
| Developer 3 — Purchase & Payments         | Invoice workflows, Decimal calculations, allocations, database transactions, supplier payable logic | DRF, React, accounting, Git, testing |
| Developer 4 — Sales, Receipts & Dashboard | Sales workflows, receipt allocations, journal posting, dashboard queries, receivable logic          | DRF, React, accounting, Git, testing |

All four developers should understand the full request-to-database flow, even when they own different modules.

## 3. Skills the AI coding agent should apply

When working on a task, the agent should select the relevant skills below.

| Skill name                   | Apply when                                                                           |
| ---------------------------- | ------------------------------------------------------------------------------------ |
| `react-feature-development`  | Creating or modifying a React feature, page, form, or component                      |
| `django-app-development`     | Creating or modifying a Django app, model, serializer, view, or service              |
| `postgresql-schema-design`   | Designing tables, relationships, constraints, indexes, or migrations                 |
| `supabase-integration`       | Configuring Supabase PostgreSQL or Storage                                           |
| `rest-api-design`            | Creating or changing API endpoints and contracts                                     |
| `accounting-business-logic`  | Implementing ledgers, debit/credit, invoice posting, payments, receipts, or balances |
| `financial-calculations`     | Calculating money, invoice totals, outstanding balances, and allocations             |
| `multi-tenant-security`      | Implementing company scoping, permissions, or access control                         |
| `testing-and-validation`     | Adding tests or validating a feature before completion                               |
| `git-jira-workflow`          | Creating task branches, commits, pull requests, or coordinating task work            |
| `dashboard-data-aggregation` | Building dashboard cards, activity feeds, and sales comparisons                      |

These are skill categories and recommended agent capabilities. Create separate reusable skill instruction files only if the Antigravity workspace is configured to load them.

## 4. Suggested learning order for beginners

1. Git and GitHub collaboration
2. Python fundamentals
3. Django project and app structure
4. PostgreSQL tables and relationships
5. Django REST Framework
6. React and React JSX (JavaScript)
7. React-to-Django API integration
8. Supabase PostgreSQL and Storage
9. Accounting fundamentals: ledgers, debit, credit, receivables, and payables
10. Financial transaction posting and automated testing

## 5. Project-wide skill acceptance checklist

A developer or AI agent should be able to:

- [ ] Explain the module's database relationships.
- [ ] Create or update Django models and migrations safely.
- [ ] Build and validate REST APIs.
- [ ] Connect React forms and tables to the APIs.
- [ ] Enforce company-level data isolation.
- [ ] Use Decimal values for monetary calculations.
- [ ] Explain the debit and credit impact of a posted transaction.
- [ ] Prevent over-allocation of payments and receipts.
- [ ] Write tests for success, invalid input, and permission failures.
- [ ] Work through a Jira task branch and pull request.
- [ ] Report what was tested and what remains incomplete.

## 6. Out of scope for the current skills plan

Do not spend implementation time on skills for unapproved modules such as payroll, tax filing, inventory/warehouse management, returns, or advanced banking reconciliation. Those can be assessed if the project scope expands later.
