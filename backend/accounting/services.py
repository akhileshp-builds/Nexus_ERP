"""Atomic posting, balancing, reversal, and supplier balance workflows."""

import uuid
from decimal import Decimal

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework.exceptions import APIException, ValidationError

from accounts.models import AccountGroup, Ledger
from partners.models import BusinessPartner

from .models import JournalEntry, JournalLine


class PostingConflict(APIException):
    status_code = 409
    default_code = "posting_conflict"
    default_detail = "This transaction is no longer in a state that can be posted."


def _validate_ledger(ledger, company, expected_group_type, field_name, *, require_active=True):
    if ledger is None:
        raise ValidationError({field_name: ["A ledger is required before this transaction can be posted."]})
    ledger_query = Ledger.objects.select_related("account_group").filter(
        pk=ledger.pk, company=company,
    )
    if require_active:
        ledger_query = ledger_query.filter(is_active=True, account_group__is_active=True)
    ledger = ledger_query.first()
    if ledger is None:
        raise ValidationError({field_name: ["Select an active ledger belonging to this company."]})
    if expected_group_type is not None and ledger.account_group.group_type != expected_group_type:
        raise ValidationError({field_name: [f"Ledger must belong to a {expected_group_type} account group."]})
    return ledger


def create_journal_entry(*, company, entry_date, description, lines, user,
                         source_purchase=None, source_payment=None, source_sale=None, source_receipt=None, reversal_of=None,
                         entry_type=JournalEntry.EntryType.POSTING):
    """Create an immutable entry after validating every line and the total balance."""
    if sum(map(bool, (source_purchase, source_payment, source_sale, source_receipt, reversal_of))) != 1:
        raise ValidationError("A journal entry must have exactly one source or reversal reference.")
    if len(lines) < 2:
        raise ValidationError("A journal entry must contain at least two lines.")

    debit_total = Decimal("0.0000")
    credit_total = Decimal("0.0000")
    normalized_lines = []
    for line in lines:
        debit = Decimal(line.get("debit", 0))
        credit = Decimal(line.get("credit", 0))
        if debit < 0 or credit < 0 or bool(debit) == bool(credit):
            raise ValidationError("Each journal line must have one positive debit or credit only.")
        ledger = _validate_ledger(
            line["ledger"], company, line.get("group_type"), "ledger",
            require_active=entry_type != JournalEntry.EntryType.REVERSAL,
        )
        partner = line.get("partner")
        if partner and partner.company_id != company.id:
            raise ValidationError({"partner": ["Partner and journal entry must belong to this company."]})
        debit_total += debit
        credit_total += credit
        normalized_lines.append({
            "ledger": ledger,
            "partner": partner,
            "debit": debit,
            "credit": credit,
            "description": line.get("description", ""),
        })

    if debit_total <= 0 or debit_total != credit_total:
        raise ValidationError({
            "lines": [f"Journal entry must balance; debits {debit_total} must equal credits {credit_total}."]
        })

    number = f"JE-{entry_date:%Y%m%d}-{uuid.uuid4().hex[:8].upper()}"
    entry = JournalEntry.objects.create(
        company=company,
        entry_number=number,
        entry_date=entry_date,
        description=description,
        entry_type=entry_type,
        source_purchase=source_purchase,
        source_payment=source_payment,
        source_sale=source_sale,
        source_receipt=source_receipt,
        reversal_of=reversal_of,
        created_by=user,
    )
    JournalLine.objects.bulk_create([
        JournalLine(entry=entry, **line) for line in normalized_lines
    ])
    return entry


@transaction.atomic
def post_purchase(*, purchase_id, company, user):
    from purchases.models import Purchase

    purchase = (Purchase.objects.select_for_update().select_related(
        "supplier", "supplier__supplier_ledger", "purchase_ledger__account_group",
        "payment_ledger__account_group",
    ).get(pk=purchase_id, company=company))
    if purchase.status != Purchase.Status.DRAFT:
        raise PostingConflict("Only draft purchases can be posted.")
    if purchase.total <= 0:
        raise ValidationError({"total": ["A purchase must have a positive total before posting."]})
    if not purchase.supplier.is_active:
        raise ValidationError({"supplier": ["An inactive supplier cannot receive a new posted purchase."]})
    expense = _validate_ledger(
        purchase.purchase_ledger, company, AccountGroup.GroupType.EXPENSE, "purchase_ledger"
    )
    lines = [{"ledger": expense, "debit": purchase.total, "credit": 0,
              "description": f"Purchase {purchase.invoice_number}"}]
    if purchase.payment_method == Purchase.PaymentMethod.CREDIT:
        payable = _validate_ledger(
            purchase.supplier.supplier_ledger, company,
            AccountGroup.GroupType.LIABILITY, "supplier_ledger",
        )
        lines.append({"ledger": payable, "partner": purchase.supplier,
                      "debit": 0, "credit": purchase.total,
                      "description": f"Supplier payable for {purchase.invoice_number}"})
    else:
        cash_bank = _validate_ledger(
            purchase.payment_ledger, company, AccountGroup.GroupType.ASSET, "payment_ledger"
        )
        lines.append({"ledger": cash_bank, "debit": 0, "credit": purchase.total,
                      "description": f"Payment for {purchase.invoice_number}"})

    entry = create_journal_entry(
        company=company, entry_date=purchase.purchase_date,
        description=f"Purchase invoice {purchase.invoice_number}", lines=lines,
        user=user, source_purchase=purchase,
    )
    purchase.status = Purchase.Status.POSTED
    purchase.posted_at = timezone.now()
    purchase.save(update_fields=["status", "posted_at", "updated_at"])
    return purchase, entry


@transaction.atomic
def post_payment(*, payment_id, company, user):
    from payments.models import Payment, PaymentAllocation
    from purchases.models import Purchase

    payment = Payment.objects.select_for_update().select_related(
        "supplier", "supplier__supplier_ledger", "payment_ledger__account_group"
    ).get(pk=payment_id, company=company)
    if payment.status != Payment.Status.DRAFT:
        raise PostingConflict("Only draft supplier payments can be posted.")
    allocations = list(PaymentAllocation.objects.select_for_update().select_related(
        "purchase"
    ).filter(payment=payment).order_by("purchase_id"))
    allocated = sum((allocation.amount for allocation in allocations), Decimal("0.0000"))
    if allocated > payment.amount:
        raise ValidationError({"allocations": ["Allocated amount cannot exceed the payment amount."]})
    locked_purchases = {
        purchase.pk: purchase
        for purchase in Purchase.objects.select_for_update()
        .filter(company=company, pk__in=[allocation.purchase_id for allocation in allocations])
        .order_by("pk")
    }
    if len(locked_purchases) != len(allocations):
        raise ValidationError({"allocations": ["One or more allocated purchase invoices are unavailable."]})
    for allocation in allocations:
        purchase = locked_purchases[allocation.purchase_id]
        if purchase.status != Purchase.Status.POSTED:
            raise ValidationError({"allocations": [
                f"Purchase invoice {purchase.invoice_number} must be posted first."
            ]})
        if purchase.payment_method != Purchase.PaymentMethod.CREDIT:
            raise ValidationError({"allocations": ["Payments can only settle credit purchase invoices."]})
        if purchase.supplier_id != payment.supplier_id:
            raise ValidationError({"allocations": ["All allocated invoices must belong to this supplier."]})

    if not payment.supplier.is_active:
        raise ValidationError({"supplier": ["An inactive supplier cannot receive a new posted payment."]})

    payable = _validate_ledger(
        payment.supplier.supplier_ledger, company,
        AccountGroup.GroupType.LIABILITY, "supplier_ledger",
    )
    cash_bank = _validate_ledger(
        payment.payment_ledger, company, AccountGroup.GroupType.ASSET, "payment_ledger"
    )
    entry = create_journal_entry(
        company=company, entry_date=payment.payment_date,
        description=f"Supplier payment {payment.reference_number}",
        lines=[
            {"ledger": payable, "partner": payment.supplier, "debit": payment.amount,
             "credit": 0, "description": f"Settlement of {payment.supplier.name}"},
            {"ledger": cash_bank, "debit": 0, "credit": payment.amount,
             "description": f"Payment reference {payment.reference_number}"},
        ],
        user=user, source_payment=payment,
    )
    payment.status = Payment.Status.POSTED
    payment.posted_at = timezone.now()
    payment.save(update_fields=["status", "posted_at", "updated_at"])
    return payment, entry


def _reverse_entry(*, original, company, user, reversal_date):
    original = JournalEntry.objects.select_for_update().prefetch_related("lines__ledger").get(
        pk=original.pk, company=company
    )
    if original.entry_type == JournalEntry.EntryType.REVERSAL:
        raise PostingConflict("A reversal entry cannot itself be reversed.")
    if JournalEntry.objects.filter(reversal_of=original).exists():
        raise PostingConflict("This journal entry has already been reversed.")
    reversal_lines = [{
        "ledger": line.ledger,
        "partner": line.partner,
        "debit": line.credit,
        "credit": line.debit,
        "description": f"Reversal: {line.description}" if line.description else "Reversal",
    } for line in original.lines.all()]
    return create_journal_entry(
        company=company,
        entry_date=reversal_date,
        description=f"Reversal of {original.entry_number}",
        lines=reversal_lines,
        user=user,
        reversal_of=original,
        entry_type=JournalEntry.EntryType.REVERSAL,
    )


@transaction.atomic
def reverse_purchase(*, purchase_id, company, user):
    from payments.models import PaymentAllocation, Payment
    from purchases.models import Purchase

    purchase = Purchase.objects.select_for_update().get(pk=purchase_id, company=company)
    if purchase.status != Purchase.Status.POSTED:
        raise PostingConflict("Only posted purchases can be reversed.")
    if PaymentAllocation.objects.filter(
        purchase=purchase, payment__status=Payment.Status.POSTED
    ).exists():
        raise ValidationError({"detail": ["Reverse posted supplier payments allocated to this invoice first."]})
    original = JournalEntry.objects.get(source_purchase=purchase, company=company)
    reversal = _reverse_entry(
        original=original, company=company, user=user, reversal_date=timezone.localdate()
    )
    purchase.status = Purchase.Status.REVERSED
    purchase.reversed_at = timezone.now()
    purchase.save(update_fields=["status", "reversed_at", "updated_at"])
    return purchase, reversal


@transaction.atomic
def reverse_payment(*, payment_id, company, user):
    from payments.models import Payment

    payment = Payment.objects.select_for_update().get(pk=payment_id, company=company)
    if payment.status != Payment.Status.POSTED:
        raise PostingConflict("Only posted supplier payments can be reversed.")
    original = JournalEntry.objects.get(source_payment=payment, company=company)
    reversal = _reverse_entry(
        original=original, company=company, user=user, reversal_date=timezone.localdate()
    )
    payment.status = Payment.Status.REVERSED
    payment.reversed_at = timezone.now()
    payment.save(update_fields=["status", "reversed_at", "updated_at"])
    return payment, reversal


def get_supplier_outstanding(*, company, supplier_id=None):
    from payments.models import Payment, PaymentAllocation
    from purchases.models import Purchase

    suppliers = BusinessPartner.objects.filter(
        company=company,
        partner_type__in=(BusinessPartner.PartnerType.SUPPLIER, BusinessPartner.PartnerType.BOTH),
    ).select_related("supplier_ledger")
    if supplier_id:
        suppliers = suppliers.filter(pk=supplier_id)
    purchase_totals = dict(
        Purchase.objects.filter(
            company=company,
            supplier__in=suppliers,
            status=Purchase.Status.POSTED,
            payment_method=Purchase.PaymentMethod.CREDIT,
        ).values("supplier_id").annotate(total=Sum("total")).values_list("supplier_id", "total")
    )
    payment_totals = dict(
        Payment.objects.filter(
            company=company,
            status=Payment.Status.POSTED,
            supplier__in=suppliers,
        ).values("supplier_id").annotate(total=Sum("amount"))
        .values_list("supplier_id", "total")
    )
    results = []
    for supplier in suppliers:
        opening = supplier.opening_balance
        if supplier.balance_type != BusinessPartner.BalanceType.CREDIT:
            opening = -opening
        purchases_total = purchase_totals.get(supplier.id) or Decimal("0.0000")
        payments_total = payment_totals.get(supplier.id) or Decimal("0.0000")
        results.append({
            "supplier_id": str(supplier.id),
            "supplier_code": supplier.partner_code,
            "supplier_name": supplier.name,
            "supplier_ledger_id": str(supplier.supplier_ledger_id) if supplier.supplier_ledger_id else None,
            "opening_balance": opening,
            "posted_purchases": purchases_total,
            "posted_payments": payments_total,
            "outstanding": opening + purchases_total - payments_total,
        })
    return results
