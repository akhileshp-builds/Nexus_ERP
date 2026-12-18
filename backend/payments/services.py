"""Atomic payment persistence and invoice balance validation."""

from decimal import Decimal

from django.db import transaction
from django.db.models import Sum
from rest_framework.exceptions import ValidationError

from purchases.models import Purchase

from .models import Payment, PaymentAllocation


@transaction.atomic
def create_payment(*, company, validated_data: dict) -> Payment:
    allocations = validated_data.pop("allocations", [])
    payment = Payment.objects.create(company=company, **validated_data)
    _replace_allocations(payment=payment, company=company, allocations=allocations)
    return payment


@transaction.atomic
def update_payment(*, payment: Payment, company, validated_data: dict) -> Payment:
    payment = Payment.objects.select_for_update().get(pk=payment.pk, company=company)
    if payment.status != Payment.Status.DRAFT:
        raise ValidationError({"detail": ["Only draft supplier payments can be edited."]})
    allocations = validated_data.pop("allocations", None)
    for field, value in validated_data.items():
        setattr(payment, field, value)
    payment.save()
    if allocations is not None:
        _replace_allocations(payment=payment, company=company, allocations=allocations)
    else:
        _validate_allocations(payment=payment, company=company,
                              allocations=list(payment.allocations.all()))
    return payment


def _replace_allocations(*, payment: Payment, company, allocations: list[dict]) -> None:
    _validate_allocations(payment=payment, company=company, allocations=allocations)
    payment.allocations.all().delete()
    PaymentAllocation.objects.bulk_create([
        PaymentAllocation(payment=payment, **allocation) for allocation in allocations
    ])


def _validate_allocations(*, payment: Payment, company, allocations: list) -> None:
    allocation_total = sum((row["amount"] for row in allocations), Decimal("0.0000"))
    if allocation_total > payment.amount:
        raise ValidationError({"allocations": ["Allocated amount cannot exceed the payment amount."]})

    purchase_ids = [row["purchase"].pk if isinstance(row, dict) else row.purchase_id
                    for row in allocations]
    purchases = {
        purchase.pk: purchase
        for purchase in Purchase.objects.select_for_update()
        .filter(company=company, pk__in=purchase_ids)
        .order_by("pk")
    }
    if len(purchases) != len(set(purchase_ids)):
        raise ValidationError({"allocations": ["One or more purchase invoices are not available in this company."]})

    errors = []
    for row in allocations:
        purchase_id = row["purchase"].pk if isinstance(row, dict) else row.purchase_id
        amount = row["amount"] if isinstance(row, dict) else row.amount
        purchase = purchases[purchase_id]
        if purchase.supplier_id != payment.supplier_id:
            errors.append(f"Invoice {purchase.invoice_number} belongs to a different supplier.")
            continue
        if purchase.payment_method != Purchase.PaymentMethod.CREDIT:
            errors.append(f"Invoice {purchase.invoice_number} is not a credit purchase.")
            continue
        if purchase.status != Purchase.Status.POSTED:
            errors.append(f"Invoice {purchase.invoice_number} must be posted before allocating a payment.")
            continue
        already_allocated = PaymentAllocation.objects.filter(
            purchase=purchase,
            payment__status__in=(Payment.Status.DRAFT, Payment.Status.POSTED),
        ).exclude(payment=payment).aggregate(total=Sum("amount"))["total"] or Decimal("0.0000")
        remaining = purchase.total - already_allocated
        if amount > remaining:
            errors.append(
                f"Allocation for {purchase.invoice_number} exceeds its remaining balance ({remaining})."
            )
    if errors:
        raise ValidationError({"allocations": errors})
