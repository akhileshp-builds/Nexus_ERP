# Nexus ERP Accounting Rules

## 1. Purpose

This document defines the accounting behavior required for Nexus ERP. The team must implement these rules consistently in Django models, APIs, and frontend forms.

The MVP uses a basic double-entry accounting model. A journal entry is valid only when total debits equal total credits.

## 2. Core Accounting Principles

- Every posted transaction must create exactly one balanced journal entry.
- Draft transactions must not affect ledgers or inventory.
- Posted transactions must not be edited directly.
- Cancelled or reversed transactions must create reverse journal entries.
- Sales decrease revenue only when invoiced and decrease inventory only for tracked goods.
- Purchases increase expenses or inventory and create supplier liabilities.
- Receipts reduce accounts receivable.
- Payments reduce accounts payable.
- Reports are calculated from journal entries and their posting date.

## 3. Document Statuses

### Invoice/Bill

```text
Draft -> Posted -> PartiallyPaid/Paid
Draft -> Cancelled
Posted -> Cancelled
```

Allowed transitions:

| From | To | Rule |
|---|---|---|
| Draft | Posted | Validated and balanced |
| Draft | Cancelled | Optional |
| Posted | Paid | Total allocated payments equal balance |
| Posted | PartiallyPaid | Some but not all balance is allocated |
| Posted/PartiallyPaid | Cancelled | Open allocations must be reversed |
| Paid | Cancelled | Paid allocations must be reversed |

## 4. Debit and Credit Rules

Debit means the account side increases for:

- Assets
- Expenses

Credit means the account side increases for:

- Liabilities
- Equity
- Income

For general double-entry accounting:

| Account Class | Debit | Credit |
|---|---|---|
| Asset | Increase | Decrease |
| Liability | Decrease | Increase |
| Equity | Decrease | Increase |
| Income | Decrease | Increase |
| Expense | Increase | Decrease |

## 5. Sales Invoice Posting

For a cash sale or credit sale:

```text
Debit: Accounts Receivable (credit sale) or Cash/Bank (cash sale)
Credit: Sales
Credit: Tax Payable, if applicable
```

Example for a credit sale of 118,000 including 18,000 tax:

```text
Debit  Accounts Receivable             118,000
Credit Sales                           100,000
Credit Tax Payable                      18,000
```

For tracked inventory goods, each sold item also posts:

```text
Debit: Cost of Goods Sold
Credit: Inventory
```

The cost of goods sold is based on the item's current or recorded cost. For the MVP, document the chosen method instead of mixing costing methods.

Recommended MVP costing method:

- Use weighted average cost
- Recalculate only on purchase posting
- Store or calculate the unit cost consistently for stock movements

## 6. Purchase Bill Posting

For a credit purchase:

```text
Debit: Purchase or Inventory
Debit: Recoverable Tax/Tax Asset, if applicable
Credit: Accounts Payable
```

Example for a credit purchase of 118,000 including 18,000 tax:

```text
Debit  Inventory/Purchase              100,000
Debit  Tax Asset                         18,000
Credit Accounts Payable                118,000
```

For cash purchase:

```text
Debit: Purchase or Inventory
Debit: Recoverable Tax/Tax Asset
Credit: Cash/Bank
```

If an item is a service and no stock is tracked, post to its purchase or expense account instead of inventory.

## 7. Receipt Posting

A customer receipt should post:

```text
Debit: Cash/Bank
Credit: Accounts Receivable
```

The receipt may be allocated to one or more customer invoices:

- Allocation does not create another journal entry
- It reduces the invoice open balance
- It must not allocate more than the receipt amount
- It must not allocate more than the invoice balance
- Cancelling a receipt reverses the journal entry and allocations

If no allocation is supplied, the MVP can reject posting. If overpayment support is added later, it must use a separate customer advance account.

## 8. Payment Posting

A supplier payment should post:

```text
Debit: Accounts Payable
Credit: Cash/Bank
```

Payment allocations follow the same rules as receipt allocations:

- No over-allocation
- Invoice/bill balance must be reduced
- Cancellation reverses payment and allocations
- No direct editing of a posted payment

## 9. Journal Entries

Journal entries must contain:

- Entry number
- Entry date
- Posting date
- Source document type
- Source document ID
- Description
- At least two balanced journal lines

For any posted entry:

```text
Total Debits = Total Credits
```

Do not allow:

- Posting to a non-posting parent account
- Posting to inactive accounts
- Journal lines with both debit and credit values
- A zero net journal entry
- Editing the original journal entry

## 10. Cancellation and Reversal

Cancellation must not delete the original posted document or journal entry.

The cancellation process must:

1. Verify the document is in a cancellable state
2. Reverse open allocations
3. Create a new journal entry with all debit and credit sides reversed
4. Reverse inventory movements
5. Mark the original document as cancelled
6. Mark the reversal reference clearly

Example original sale:

```text
Debit  Accounts Receivable  118,000
Credit Sales                100,000
Credit Tax Payable          18,000
```

Cancellation reversal:

```text
Debit  Sales                100,000
Debit  Tax Payable          18,000
Credit Accounts Receivable  118,000
```

## 11. Discounts and Taxes

For MVP totals:

```text
Line net = quantity × unit price - line discount
Grand total = subtotal - document discount + tax
```

The exact tax posting account must be configured by the company. Do not hardcode tax percentages in frontend code.

The backend must calculate or recalculate totals. The frontend should display totals but must not trust frontend-calculated totals as authoritative.

## 12. Ledger and Reporting

Ledger entries are generated from posted journal lines.

The general ledger query should filter by:

- Company
- Account
- Start date
- End date
- Posting status

The Trial Balance reports opening and period movements by account.

Profit and Loss includes:

- Income accounts
- Expense accounts
- Net profit/loss

Balance Sheet includes:

- Asset accounts
- Liability accounts
- Equity accounts

The Balance Sheet must reconcile opening balance plus net result with report totals.

## 13. Invoice Balance Rules

For an invoice or bill:

```text
Outstanding = grand_total - allocated_amount
```

Allowed statuses:

| Outstanding | Status |
|---|---|
| Equal to grand total | Posted |
| Greater than zero but less than grand total | PartiallyPaid |
| Zero | Paid |

No invoice should have an outstanding balance below zero.

## 14. Opening Balances

The MVP may include opening balances for partners and items.

Opening balances must create or be represented by dated opening journal entries. Do not insert arbitrary balances directly into a partner record without an accounting entry.

For the first release, disable direct opening balances until opening-balance handling is tested.

## 15. Multi-Company Rules

Every journal entry and accounting transaction must belong to exactly one company.

Database and API queries must:

- Filter by the authenticated user's company
- Prevent cross-company account selection
- Prevent cross-company partner/item selection
- Prevent cross-company transaction cancellation

## 16. Required Automated Tests

- Debit/credit totals balance after posting
- Sales invoice creates accounts receivable, sales, and tax entries
- Sales invoice for tracked goods creates cost of goods sold and inventory entries
- Purchase bill creates accounts payable and purchase/inventory entries
- Receipt decreases accounts receivable
- Payment decreases accounts payable
- Cancellation reverses the original journal entry
- Allocations cannot exceed invoice balance
- Allocations cannot exceed receipt/payment amount
- Paid status changes correctly
- Cannot edit or delete a posted journal entry
- Trial balance debits equal credits
- Profit/Loss totals reconcile
- Balance Sheet totals reconcile
