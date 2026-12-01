# Backend Database ERD (`DATABASE_ERD.md.md`)

See the full Mermaid diagram in [erdiagram.md](erdiagram.md) and [ER-Diagram.png](ER-Diagram.png), as well as the canonical schema specification in [../../development-docs/DATABASE_SCHEMA.md](../../development-docs/DATABASE_SCHEMA.md).

## Implemented Core Tables (Phase 3)

- **`users` (`users.User`)**: Custom `AbstractUser` with UUID PK, unique `email` (`USERNAME_FIELD`), `username`, `full_name`, `created_at`, `updated_at`.
- **`companies` (`companies.Company`)**: Tenant company profile with UUID PK, `name`, `legal_name`, `tax_number`, contact/address fields, `currency_code`, `fiscal_year_start_month`, `logo_url`, `is_active`, `created_at`, `updated_at`.
- **`company_users` (`companies.CompanyUser`)**: Membership join table linking `company` (`CASCADE`) and `user` (`CASCADE`) with `role` (`Admin`, `Accountant`, `Sales`, `Purchase`, `Viewer`), `is_active`, and `UNIQUE (company, user)`.
- **`business_partners` (`partners.BusinessPartner`)**: Company-owned (`PROTECT`) partner master with `partner_code`, `name`, `partner_type` (`CUSTOMER`, `SUPPLIER`, `BOTH`), address fields, `opening_balance` (`DECIMAL(18,4)`), `balance_type` (`DEBIT`, `CREDIT`), `is_active`, and `UNIQUE (company, partner_code)`.
- **`activity_logs` (`activity_logs.ActivityLog`)**: Read-only audit log with nullable `company` (`PROTECT`) and `user` (`SET_NULL`), `action`, `module`, `description`, `entity_type`, `entity_id`, `ip_address`, `created_at`.
