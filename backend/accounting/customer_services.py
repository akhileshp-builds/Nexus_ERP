"""Posting contract for customer transactions. Supplier flows remain in services.py."""
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from accounts.models import AccountGroup
from sales.models import Sale
from receipts.models import Receipt, ReceiptAllocation
from .models import JournalEntry
from .services import PostingConflict, _reverse_entry, _validate_ledger, create_journal_entry


@transaction.atomic
def post_sale(*, sale_id, company, user):
    sale = Sale.objects.select_for_update().select_related("customer__customer_ledger", "sales_ledger", "payment_ledger").get(pk=sale_id, company=company)
    if sale.status != Sale.Status.DRAFT:
        raise PostingConflict()
    if sale.total <= 0 or not sale.customer.is_active:
        raise ValidationError("A positive sale and active customer are required.")
    revenue = _validate_ledger(sale.sales_ledger, company, AccountGroup.GroupType.INCOME, "sales_ledger")
    if sale.payment_method == Sale.PaymentMethod.CREDIT:
        debit = _validate_ledger(sale.customer.customer_ledger, company, AccountGroup.GroupType.ASSET, "customer_ledger")
        partner = sale.customer
    else:
        debit = _validate_ledger(sale.payment_ledger, company, AccountGroup.GroupType.ASSET, "payment_ledger")
        partner = None
    entry = create_journal_entry(company=company, entry_date=sale.sale_date, description=f"Sale {sale.invoice_number}", user=user, source_sale=sale,
        lines=[{"ledger": debit, "partner": partner, "debit": sale.total}, {"ledger": revenue, "credit": sale.total}])
    sale.status, sale.posted_at = Sale.Status.POSTED, timezone.now()
    sale.save(update_fields=["status", "posted_at", "updated_at"])
    return sale, entry


@transaction.atomic
def post_receipt(*, receipt_id, company, user):
    receipt = Receipt.objects.select_for_update().select_related("customer__customer_ledger", "ledger").get(pk=receipt_id, company=company)
    if receipt.status != Receipt.Status.DRAFT:
        raise PostingConflict()
    if not receipt.customer.is_active:
        raise ValidationError("Customer must be active.")
    allocations = list(receipt.allocations.all())
    sales = {s.pk: s for s in Sale.objects.select_for_update().filter(company=company, pk__in=[a.sale_id for a in allocations]).order_by("pk")}
    if sum((a.amount for a in allocations), Decimal("0")) > receipt.amount:
        raise ValidationError("Allocations exceed the receipt amount.")
    for a in allocations:
        sale = sales.get(a.sale_id)
        if not sale or sale.customer_id != receipt.customer_id or sale.status != Sale.Status.POSTED or sale.payment_method != Sale.PaymentMethod.CREDIT:
            raise ValidationError("Allocate only posted credit sales for this customer.")
        from django.db.models import Sum
        used = ReceiptAllocation.objects.filter(sale=sale, receipt__status=Receipt.Status.POSTED).exclude(receipt=receipt).aggregate(n=Sum("amount"))["n"] or Decimal("0")
        if a.amount + used > sale.total:
            raise ValidationError("Allocation exceeds the outstanding invoice balance.")
    cash = _validate_ledger(receipt.ledger, company, AccountGroup.GroupType.ASSET, "ledger")
    receivable = _validate_ledger(receipt.customer.customer_ledger, company, AccountGroup.GroupType.ASSET, "customer_ledger")
    entry = create_journal_entry(company=company, entry_date=receipt.receipt_date, description=f"Receipt {receipt.reference_number}", user=user, source_receipt=receipt,
        lines=[{"ledger": cash, "debit": receipt.amount}, {"ledger": receivable, "partner": receipt.customer, "credit": receipt.amount}])
    receipt.status, receipt.posted_at = Receipt.Status.POSTED, timezone.now()
    receipt.save(update_fields=["status", "posted_at", "updated_at"])
    return receipt, entry


@transaction.atomic
def reverse_customer_transaction(*, company, user, sale_id=None, receipt_id=None):
    if sale_id:
        obj = Sale.objects.select_for_update().get(pk=sale_id, company=company)
        if ReceiptAllocation.objects.filter(sale=obj, receipt__status=Receipt.Status.POSTED).exists():
            raise ValidationError("Reverse allocated receipts first.")
        source = {"source_sale": obj}
    else:
        obj = Receipt.objects.select_for_update().get(pk=receipt_id, company=company)
        source = {"source_receipt": obj}
    if obj.status != "POSTED":
        raise PostingConflict()
    original = JournalEntry.objects.get(company=company, **source)
    entry = _reverse_entry(original=original, company=company, user=user, reversal_date=timezone.localdate())
    obj.status, obj.reversed_at = "REVERSED", timezone.now()
    obj.save(update_fields=["status", "reversed_at", "updated_at"])
    return obj, entry
