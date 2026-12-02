"""PostgreSQL migration for the Nexus ERP database.

Run this script from the backend directory:

    python migration.py up
    python migration.py down

Database settings are read from DATABASE_URL or the POSTGRES_* environment
variables. A local .env file is loaded automatically when python-dotenv is
installed.
"""

from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path
from typing import Iterable

try:
    import psycopg
except ImportError:
    try:
        import psycopg2 as psycopg
    except ImportError as exc:
        raise SystemExit(
            "PostgreSQL driver is missing. Install psycopg[binary] first."
        ) from exc

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None


if load_dotenv is not None:
    load_dotenv(Path(__file__).with_name(".env"))


MIGRATION_NAME = "0001_initial_nexus_erp"


UP_SQL: tuple[str, ...] = (
    'CREATE EXTENSION IF NOT EXISTS "pgcrypto"',
    """
    CREATE TABLE IF NOT EXISTS migration_history (
        name VARCHAR(255) PRIMARY KEY,
        checksum VARCHAR(64) NOT NULL,
        applied_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS companies (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        company_name VARCHAR(200) NOT NULL,
        email VARCHAR(254),
        phone VARCHAR(30),
        address TEXT,
        city VARCHAR(100),
        state VARCHAR(100),
        country VARCHAR(100),
        pincode VARCHAR(20),
        currency VARCHAR(3) NOT NULL DEFAULT 'USD',
        is_active BOOLEAN NOT NULL DEFAULT TRUE,
        created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS users (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        username VARCHAR(150) NOT NULL,
        email VARCHAR(254),
        CONSTRAINT uq_users_username UNIQUE (username),
        CONSTRAINT uq_users_email UNIQUE (email)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS company_users (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        company_id UUID NOT NULL REFERENCES companies(id) ON DELETE RESTRICT,
        user_id UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
        role VARCHAR(50) NOT NULL,
        CONSTRAINT uq_company_users UNIQUE (company_id, user_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS business_partners (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        company_id UUID NOT NULL REFERENCES companies(id) ON DELETE RESTRICT,
        partner_code VARCHAR(50) NOT NULL,
        name VARCHAR(200) NOT NULL,
        partner_type VARCHAR(20) NOT NULL,
        phone VARCHAR(30),
        email VARCHAR(254),
        address TEXT,
        city VARCHAR(100),
        state VARCHAR(100),
        country VARCHAR(100),
        pincode VARCHAR(20),
        opening_balance NUMERIC(18, 4) NOT NULL DEFAULT 0,
        balance_type VARCHAR(10) NOT NULL DEFAULT 'Debit',
        is_active BOOLEAN NOT NULL DEFAULT TRUE,
        created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
        CONSTRAINT uq_business_partners_code UNIQUE (company_id, partner_code),
        CONSTRAINT ck_business_partner_type
            CHECK (partner_type IN ('Customer', 'Supplier', 'Both')),
        CONSTRAINT ck_business_partner_balance_type
            CHECK (balance_type IN ('Debit', 'Credit'))
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS units (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        company_id UUID NOT NULL REFERENCES companies(id) ON DELETE RESTRICT,
        unit_name VARCHAR(100) NOT NULL,
        symbol VARCHAR(20) NOT NULL,
        CONSTRAINT uq_units_symbol UNIQUE (company_id, symbol)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS items (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        company_id UUID NOT NULL REFERENCES companies(id) ON DELETE RESTRICT,
        unit_id UUID NOT NULL REFERENCES units(id) ON DELETE RESTRICT,
        item_code VARCHAR(50) NOT NULL,
        item_name VARCHAR(200) NOT NULL,
        base_price NUMERIC(18, 4) NOT NULL DEFAULT 0,
        image_url TEXT,
        is_active BOOLEAN NOT NULL DEFAULT TRUE,
        CONSTRAINT uq_items_code UNIQUE (company_id, item_code),
        CONSTRAINT ck_items_base_price CHECK (base_price >= 0)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS account_groups (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        company_id UUID NOT NULL REFERENCES companies(id) ON DELETE RESTRICT,
        group_code VARCHAR(50) NOT NULL,
        group_name VARCHAR(200) NOT NULL,
        group_type VARCHAR(20) NOT NULL,
        description TEXT NOT NULL DEFAULT '',
        is_active BOOLEAN NOT NULL DEFAULT TRUE,
        created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
        CONSTRAINT uq_account_groups_company_code UNIQUE (company_id, group_code),
        CONSTRAINT uq_account_groups_company_name UNIQUE (company_id, group_name),
        CONSTRAINT ck_account_group_type CHECK (
            group_type IN ('Asset', 'Liability', 'Equity', 'Income', 'Expense')
        )
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS ledgers (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        company_id UUID NOT NULL REFERENCES companies(id) ON DELETE RESTRICT,
        account_group_id UUID NOT NULL
            REFERENCES account_groups(id) ON DELETE RESTRICT,
        ledger_code VARCHAR(50) NOT NULL,
        ledger_name VARCHAR(200) NOT NULL,
        opening_balance NUMERIC(18, 4) NOT NULL DEFAULT 0,
        balance_type VARCHAR(10) NOT NULL DEFAULT 'Debit',
        notes TEXT NOT NULL DEFAULT '',
        is_active BOOLEAN NOT NULL DEFAULT TRUE,
        created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
        CONSTRAINT uq_ledgers_company_code UNIQUE (company_id, ledger_code),
        CONSTRAINT ck_ledgers_opening_balance CHECK (opening_balance >= 0),
        CONSTRAINT ck_ledgers_balance_type CHECK (balance_type IN ('Debit', 'Credit'))
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS purchases (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        company_id UUID NOT NULL REFERENCES companies(id) ON DELETE RESTRICT,
        supplier_id UUID NOT NULL
            REFERENCES business_partners(id) ON DELETE RESTRICT,
        invoice_number VARCHAR(100) NOT NULL,
        purchase_date DATE NOT NULL,
        due_date DATE,
        payment_type VARCHAR(20) NOT NULL DEFAULT 'Credit',
        subtotal NUMERIC(18, 4) NOT NULL DEFAULT 0,
        discount NUMERIC(18, 4) NOT NULL DEFAULT 0,
        total_amount NUMERIC(18, 4) NOT NULL DEFAULT 0,
        status VARCHAR(20) NOT NULL DEFAULT 'Draft',
        CONSTRAINT uq_purchases_invoice UNIQUE (company_id, invoice_number),
        CONSTRAINT ck_purchase_dates CHECK (due_date IS NULL OR due_date >= purchase_date),
        CONSTRAINT ck_purchase_status CHECK (
            status IN ('Draft', 'Posted', 'PartiallyPaid', 'Paid', 'Cancelled')
        )
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS purchase_items (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        purchase_id UUID NOT NULL
            REFERENCES purchases(id) ON DELETE CASCADE,
        item_id UUID NOT NULL REFERENCES items(id) ON DELETE RESTRICT,
        quantity NUMERIC(18, 4) NOT NULL,
        unit_price NUMERIC(18, 4) NOT NULL,
        total_price NUMERIC(18, 4) NOT NULL,
        CONSTRAINT ck_purchase_quantity CHECK (quantity > 0),
        CONSTRAINT ck_purchase_unit_price CHECK (unit_price >= 0),
        CONSTRAINT ck_purchase_total_price CHECK (total_price >= 0)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS payments (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        company_id UUID NOT NULL REFERENCES companies(id) ON DELETE RESTRICT,
        supplier_id UUID NOT NULL
            REFERENCES business_partners(id) ON DELETE RESTRICT,
        ledger_id UUID NOT NULL REFERENCES ledgers(id) ON DELETE RESTRICT,
        payment_number VARCHAR(100) NOT NULL,
        payment_date DATE NOT NULL,
        payment_method VARCHAR(50) NOT NULL,
        reference_number VARCHAR(100),
        amount NUMERIC(18, 4) NOT NULL,
        status VARCHAR(20) NOT NULL DEFAULT 'Draft',
        CONSTRAINT uq_payments_number UNIQUE (company_id, payment_number),
        CONSTRAINT ck_payment_amount CHECK (amount > 0),
        CONSTRAINT ck_payment_status CHECK (status IN ('Draft', 'Posted', 'Cancelled'))
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS payment_allocations (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        payment_id UUID NOT NULL REFERENCES payments(id) ON DELETE RESTRICT,
        purchase_id UUID NOT NULL
            REFERENCES purchases(id) ON DELETE RESTRICT,
        allocated_amount NUMERIC(18, 4) NOT NULL,
        CONSTRAINT uq_payment_purchase UNIQUE (payment_id, purchase_id),
        CONSTRAINT ck_payment_allocated_amount CHECK (allocated_amount > 0)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS sales (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        company_id UUID NOT NULL REFERENCES companies(id) ON DELETE RESTRICT,
        customer_id UUID NOT NULL
            REFERENCES business_partners(id) ON DELETE RESTRICT,
        invoice_number VARCHAR(100) NOT NULL,
        sales_date DATE NOT NULL,
        due_date DATE,
        payment_type VARCHAR(20) NOT NULL DEFAULT 'Credit',
        subtotal NUMERIC(18, 4) NOT NULL DEFAULT 0,
        discount NUMERIC(18, 4) NOT NULL DEFAULT 0,
        total_amount NUMERIC(18, 4) NOT NULL DEFAULT 0,
        status VARCHAR(20) NOT NULL DEFAULT 'Draft',
        CONSTRAINT uq_sales_invoice UNIQUE (company_id, invoice_number),
        CONSTRAINT ck_sales_dates CHECK (due_date IS NULL OR due_date >= sales_date),
        CONSTRAINT ck_sales_status CHECK (
            status IN ('Draft', 'Posted', 'PartiallyPaid', 'Paid', 'Cancelled')
        )
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS sales_items (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        sales_id UUID NOT NULL REFERENCES sales(id) ON DELETE CASCADE,
        item_id UUID NOT NULL REFERENCES items(id) ON DELETE RESTRICT,
        quantity NUMERIC(18, 4) NOT NULL,
        unit_price NUMERIC(18, 4) NOT NULL,
        total_price NUMERIC(18, 4) NOT NULL,
        CONSTRAINT ck_sales_quantity CHECK (quantity > 0),
        CONSTRAINT ck_sales_unit_price CHECK (unit_price >= 0),
        CONSTRAINT ck_sales_total_price CHECK (total_price >= 0)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS receipts (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        company_id UUID NOT NULL REFERENCES companies(id) ON DELETE RESTRICT,
        customer_id UUID NOT NULL
            REFERENCES business_partners(id) ON DELETE RESTRICT,
        ledger_id UUID NOT NULL REFERENCES ledgers(id) ON DELETE RESTRICT,
        receipt_number VARCHAR(100) NOT NULL,
        receipt_date DATE NOT NULL,
        payment_method VARCHAR(50) NOT NULL,
        reference_number VARCHAR(100),
        amount NUMERIC(18, 4) NOT NULL,
        status VARCHAR(20) NOT NULL DEFAULT 'Draft',
        CONSTRAINT uq_receipts_number UNIQUE (company_id, receipt_number),
        CONSTRAINT ck_receipt_amount CHECK (amount > 0),
        CONSTRAINT ck_receipt_status CHECK (status IN ('Draft', 'Posted', 'Cancelled'))
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS receipt_allocations (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        receipt_id UUID NOT NULL REFERENCES receipts(id) ON DELETE RESTRICT,
        sales_id UUID NOT NULL REFERENCES sales(id) ON DELETE RESTRICT,
        allocated_amount NUMERIC(18, 4) NOT NULL,
        CONSTRAINT uq_receipt_sales UNIQUE (receipt_id, sales_id),
        CONSTRAINT ck_receipt_allocated_amount CHECK (allocated_amount > 0)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS journal_entries (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        company_id UUID NOT NULL REFERENCES companies(id) ON DELETE RESTRICT,
        voucher_number VARCHAR(100) NOT NULL,
        voucher_type VARCHAR(50) NOT NULL,
        reference_id UUID,
        transaction_date DATE NOT NULL,
        status VARCHAR(20) NOT NULL DEFAULT 'Draft',
        CONSTRAINT uq_journal_entries_voucher UNIQUE (company_id, voucher_number),
        CONSTRAINT ck_journal_entries_status CHECK (
            status IN ('Draft', 'Posted', 'Reversed', 'Cancelled')
        )
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS journal_lines (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        journal_id UUID NOT NULL
            REFERENCES journal_entries(id) ON DELETE RESTRICT,
        ledger_id UUID NOT NULL REFERENCES ledgers(id) ON DELETE RESTRICT,
        partner_id UUID REFERENCES business_partners(id) ON DELETE RESTRICT,
        debit NUMERIC(18, 4) NOT NULL DEFAULT 0,
        credit NUMERIC(18, 4) NOT NULL DEFAULT 0,
        CONSTRAINT ck_journal_line_nonnegative
            CHECK (debit >= 0 AND credit >= 0),
        CONSTRAINT ck_journal_line_not_both
            CHECK (NOT (debit > 0 AND credit > 0))
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS activity_logs (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        company_id UUID NOT NULL REFERENCES companies(id) ON DELETE RESTRICT,
        user_id UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
        action VARCHAR(100) NOT NULL,
        module VARCHAR(100) NOT NULL,
        description TEXT,
        reference_id UUID,
        created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
)


DOWN_SQL: tuple[str, ...] = tuple(
    f"DROP TABLE IF EXISTS {table} CASCADE"
    for table in (
        "activity_logs",
        "journal_lines",
        "journal_entries",
        "receipt_allocations",
        "receipts",
        "sales_items",
        "sales",
        "payment_allocations",
        "payments",
        "purchase_items",
        "purchases",
        "ledgers",
        "account_groups",
        "items",
        "units",
        "business_partners",
        "company_users",
        "users",
        "companies",
    )
)


def database_connection_string() -> str:
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        return database_url

    name = os.getenv("POSTGRES_DB", "nexus_erp_dev")
    user = os.getenv("POSTGRES_USER", "nexus_erp")
    password = os.getenv("POSTGRES_PASSWORD", "")
    host = os.getenv("POSTGRES_HOST", "127.0.0.1")
    port = os.getenv("POSTGRES_PORT", "5432")
    return f"dbname={name} user={user} password={password} host={host} port={port}"


def checksum(statements: Iterable[str]) -> str:
    content = "\n".join(statement.strip() for statement in statements)
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def get_migration_status(cursor) -> tuple[bool, str | None]:
    cursor.execute(
        "SELECT checksum FROM migration_history WHERE name = %s",
        (MIGRATION_NAME,),
    )
    row = cursor.fetchone()
    return (row is not None, None if row is None else str(row[0]))


def migrate_up(connection) -> None:
    with connection.cursor() as cursor:
        migration_exists, old_checksum = get_migration_status(cursor)
        current_checksum = checksum(UP_SQL)

        if migration_exists:
            if old_checksum == current_checksum:
                print(f"{MIGRATION_NAME}: already applied")
                return
            raise RuntimeError(
                f"{MIGRATION_NAME}: migration changed after it was applied"
            )

    with connection:
        with connection.cursor() as cursor:
            for statement in UP_SQL:
                cursor.execute(statement)
            cursor.execute(
                """
                INSERT INTO migration_history (name, checksum)
                VALUES (%s, %s)
                """,
                (MIGRATION_NAME, current_checksum),
            )
    print(f"{MIGRATION_NAME}: applied")


def migrate_down(connection) -> None:
    with connection.cursor() as cursor:
        migration_exists, _ = get_migration_status(cursor)

    if not migration_exists:
        print(f"{MIGRATION_NAME}: not applied")
        return

    with connection:
        with connection.cursor() as cursor:
            for statement in DOWN_SQL:
                cursor.execute(statement)
            cursor.execute(
                "DELETE FROM migration_history WHERE name = %s",
                (MIGRATION_NAME,),
            )
    print(f"{MIGRATION_NAME}: reversed")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Apply or reverse the Nexus ERP initial database migration"
    )
    parser.add_argument(
        "action",
        choices=("up", "down"),
        nargs="?",
        default="up",
        help="Migration action (default: up)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    connection = psycopg.connect(database_connection_string())
    try:
        if args.action == "up":
            migrate_up(connection)
        else:
            migrate_down(connection)
    finally:
        connection.close()


if __name__ == "__main__":
    main()
