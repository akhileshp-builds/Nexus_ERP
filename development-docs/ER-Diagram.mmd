
erDiagram
    COMPANIES {
        uuid id PK
        varchar name
        varchar legal_name
        varchar tax_number
        varchar email
        varchar phone
        text address
        varchar city
        varchar state
        varchar country
        varchar pincode
        varchar currency_code
        smallint fiscal_year_start_month
        text logo_url
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }

    USERS {
        uuid id PK
        varchar username
        varchar email
        varchar full_name
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }

    COMPANY_USERS {
        uuid id PK
        uuid company_id FK
        uuid user_id FK
        varchar role
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }

    BUSINESS_PARTNERS {
        uuid id PK
        uuid company_id FK
        varchar partner_code
        varchar name
        varchar partner_type
        varchar phone
        varchar email
        text address
        varchar city
        varchar state
        varchar country
        varchar pincode
        decimal opening_balance
        varchar balance_type
        boolean is_active
        timestamp created_at
    }

    UNITS {
        uuid id PK
        uuid company_id FK
        varchar unit_name
        varchar symbol
        timestamp created_at
        timestamp updated_at
    }

    ITEMS {
        uuid id PK
        uuid company_id FK
        uuid unit_id FK
        varchar item_code
        varchar item_name
        decimal base_price
        text image_url
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }

    ACCOUNT_GROUPS {
        uuid id PK
        uuid company_id FK
        varchar group_code
        varchar group_name
        varchar group_type
        text description
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }

    LEDGERS {
        uuid id PK
        uuid company_id FK
        uuid account_group_id FK
        varchar ledger_code
        varchar ledger_name
        decimal opening_balance
        varchar balance_type
        text notes
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }

    PURCHASES {
        uuid id PK
        uuid company_id FK
        uuid supplier_id FK
        varchar invoice_number
        date purchase_date
        date due_date
        varchar payment_type
        decimal subtotal
        decimal discount
        decimal total_amount
        varchar status
    }

    PURCHASE_ITEMS {
        uuid id PK
        uuid purchase_id FK
        uuid item_id FK
        decimal quantity
        decimal unit_price
        decimal total_price
    }

    PAYMENTS {
        uuid id PK
        uuid company_id FK
        uuid supplier_id FK
        uuid ledger_id FK
        varchar payment_number
        date payment_date
        varchar payment_method
        varchar reference_number
        decimal amount
        varchar status
    }

    PAYMENT_ALLOCATIONS {
        uuid id PK
        uuid payment_id FK
        uuid purchase_id FK
        decimal allocated_amount
    }

    SALES {
        uuid id PK
        uuid company_id FK
        uuid customer_id FK
        varchar invoice_number
        date sales_date
        date due_date
        varchar payment_type
        decimal subtotal
        decimal discount
        decimal total_amount
        varchar status
    }

    SALES_ITEMS {
        uuid id PK
        uuid sales_id FK
        uuid item_id FK
        decimal quantity
        decimal unit_price
        decimal total_price
    }

    RECEIPTS {
        uuid id PK
        uuid company_id FK
        uuid customer_id FK
        uuid ledger_id FK
        varchar receipt_number
        date receipt_date
        varchar payment_method
        varchar reference_number
        decimal amount
        varchar status
    }

    RECEIPT_ALLOCATIONS {
        uuid id PK
        uuid receipt_id FK
        uuid sales_id FK
        decimal allocated_amount
    }

    JOURNAL_ENTRIES {
        uuid id PK
        uuid company_id FK
        varchar voucher_number
        varchar voucher_type
        uuid reference_id
        date transaction_date
        varchar status
    }

    JOURNAL_LINES {
        uuid id PK
        uuid journal_id FK
        uuid ledger_id FK
        uuid partner_id FK
        decimal debit
        decimal credit
    }

    ACTIVITY_LOGS {
        uuid id PK
        uuid company_id FK
        uuid user_id FK
        varchar action
        varchar module
        text description
        varchar entity_type
        uuid entity_id
        inet ip_address
        timestamp created_at
    }

    COMPANIES ||--o{ COMPANY_USERS : has
    USERS ||--o{ COMPANY_USERS : belongs
    COMPANIES ||--o{ BUSINESS_PARTNERS : owns
    COMPANIES ||--o{ ITEMS : owns
    COMPANIES ||--o{ UNITS : owns
    COMPANIES ||--o{ ACCOUNT_GROUPS : owns
    COMPANIES ||--o{ LEDGERS : owns
    COMPANIES ||--o{ PURCHASES : owns
    COMPANIES ||--o{ SALES : owns
    COMPANIES ||--o{ PAYMENTS : owns
    COMPANIES ||--o{ RECEIPTS : owns
    COMPANIES ||--o{ JOURNAL_ENTRIES : owns
    COMPANIES ||--o{ ACTIVITY_LOGS : tracks

    UNITS ||--o{ ITEMS : measures
    ACCOUNT_GROUPS ||--o{ LEDGERS : categorizes

    BUSINESS_PARTNERS ||--o{ PURCHASES : supplies
    BUSINESS_PARTNERS ||--o{ SALES : buys
    BUSINESS_PARTNERS ||--o{ PAYMENTS : receives
    BUSINESS_PARTNERS ||--o{ RECEIPTS : pays

    PURCHASES ||--|{ PURCHASE_ITEMS : contains
    ITEMS ||--o{ PURCHASE_ITEMS : selected_in
    SALES ||--|{ SALES_ITEMS : contains
    ITEMS ||--o{ SALES_ITEMS : selected_in

    PAYMENTS ||--o{ PAYMENT_ALLOCATIONS : allocates
    PURCHASES ||--o{ PAYMENT_ALLOCATIONS : settled_by
    RECEIPTS ||--o{ RECEIPT_ALLOCATIONS : allocates
    SALES ||--o{ RECEIPT_ALLOCATIONS : settled_by

    LEDGERS ||--o{ PAYMENTS : payment_account
    LEDGERS ||--o{ RECEIPTS : receipt_account

    JOURNAL_ENTRIES ||--|{ JOURNAL_LINES : contains
    LEDGERS ||--o{ JOURNAL_LINES : records
    BUSINESS_PARTNERS ||--o{ JOURNAL_LINES : identifies
    USERS ||--o{ ACTIVITY_LOGS : performs
