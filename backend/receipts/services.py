from decimal import Decimal

from django.db import transaction
from django.db.models import Sum
from rest_framework.exceptions import ValidationError

from sales.models import Sale
from .models import Receipt, ReceiptAllocation


@transaction.atomic
def save_receipt(*, company, data, instance=None):
    data = dict(data)
    allocations = data.pop("allocations", None)
    if instance:
        instance = Receipt.objects.select_for_update().get(pk=instance.pk, company=company)
        if instance.status != Receipt.Status.DRAFT:
            raise ValidationError("Only draft receipts can be edited.")
        for key, value in data.items():
            setattr(instance, key, value)
        instance.save()
    else:
        instance = Receipt.objects.create(company=company, **data)
    if allocations is None:
        allocations = [{"sale": a.sale, "amount": a.amount} for a in instance.allocations.all()]
    ids = [a["sale"].pk for a in allocations]
    if len(ids) != len(set(ids)):
        raise ValidationError({"allocations": "An invoice can only be allocated once."})
    if sum((a["amount"] for a in allocations), Decimal("0")) > instance.amount:
        raise ValidationError({"allocations": "Allocations exceed the receipt amount."})
    sales = {s.pk: s for s in Sale.objects.select_for_update().filter(company=company, pk__in=ids).order_by("pk")}
    for allocation in allocations:
        sale = sales.get(allocation["sale"].pk)
        if not sale or sale.customer_id != instance.customer_id or sale.payment_method != Sale.PaymentMethod.CREDIT:
            raise ValidationError({"allocations": "Select credit invoices for this customer and company."})
        used = ReceiptAllocation.objects.filter(sale=sale, receipt__status__in=[Receipt.Status.DRAFT, Receipt.Status.POSTED]).exclude(receipt=instance).aggregate(total=Sum("amount"))["total"] or Decimal("0")
        if allocation["amount"] > sale.total - used:
            raise ValidationError({"allocations": f"Allocation exceeds balance for {sale.invoice_number}."})
    instance.allocations.all().delete()
    ReceiptAllocation.objects.bulk_create([ReceiptAllocation(receipt=instance, **a) for a in allocations])
    return instance
