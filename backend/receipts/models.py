import uuid
from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


class Receipt(models.Model):
    class Method(models.TextChoices):
        CASH = "CASH", "Cash"
        BANK = "BANK", "Bank"

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        POSTED = "POSTED", "Posted"
        REVERSED = "REVERSED", "Reversed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey("companies.Company", on_delete=models.PROTECT, related_name="receipts")
    customer = models.ForeignKey("partners.BusinessPartner", on_delete=models.PROTECT, related_name="receipts")
    ledger = models.ForeignKey("accounts.Ledger", on_delete=models.PROTECT, related_name="receipts")
    reference_number = models.CharField(max_length=80)
    receipt_date = models.DateField()
    method = models.CharField(max_length=10, choices=Method.choices)
    amount = models.DecimalField(max_digits=18, decimal_places=4, validators=[MinValueValidator(Decimal("0.0001"))])
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    posted_at = models.DateTimeField(null=True, blank=True)
    reversed_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-receipt_date", "-created_at"]
        constraints = [models.UniqueConstraint(fields=["company", "reference_number"], name="uq_receipt_company_ref")]


class ReceiptAllocation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    receipt = models.ForeignKey(Receipt, on_delete=models.CASCADE, related_name="allocations")
    sale = models.ForeignKey("sales.Sale", on_delete=models.PROTECT, related_name="receipt_allocations")
    amount = models.DecimalField(max_digits=18, decimal_places=4, validators=[MinValueValidator(Decimal("0.0001"))])

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["receipt", "sale"], name="uq_receipt_sale"),
            models.CheckConstraint(condition=Q(amount__gt=0), name="ck_receipt_alloc_positive"),
        ]
