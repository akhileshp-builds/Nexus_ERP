# Backend Module Guide (`MODULE_GUIDE.md.md`)

| Django App | Responsibility | Key Models |
|---|---|---|
| `users` | Custom user identity and authentication | `User` |
| `companies` | Company profiles, memberships, and RBAC roles | `Company`, `CompanyUser` |
| `partners` | Customer, supplier, and combined partner master data | `BusinessPartner` |
| `items` | Measurement units and item master (with Supabase image upload) | `Unit`, `Item` |
| `accounts` | Account groups and ledgers (chart of accounts) | `AccountGroup`, `Ledger` |
| `activity_logs` | Backend-generated audit trail | `ActivityLog` |
| `common` | Standard `{success, data, errors, meta}` response & pagination | — |
