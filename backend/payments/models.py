"""Supplier payments and their allocations to credit purchase invoices."""

import uuid
from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models

from companies.models import Company


class Payment(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        POSTED = "POSTED", "Posted"
        REVERSED = "REVERSED", "Reversed"

    class PaymentMethod(models.TextChoices):
        CASH = "CASH", "Cash"
        BANK = "BANK", "Bank"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="payments")
    supplier = models.ForeignKey(
        "partners.BusinessPartner", on_delete=models.PROTECT, related_name="supplier_payments"
    )
    payment_date = models.DateField()
    payment_method = models.CharField(max_length=10, choices=PaymentMethod.choices)
    payment_ledger = models.ForeignKey(
        "accounts.Ledger", on_delete=models.PROTECT, related_name="supplier_payments"
    )
    reference_number = models.CharField(max_length=100)
    amount = models.DecimalField(
        max_digits=18, decimal_places=4,
        validators=[MinValueValidator(Decimal("0.0001"))],
    )
    notes = models.TextField(blank=True, default="")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    posted_at = models.DateTimeField(null=True, blank=True)
    reversed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "payments"
        ordering = ["-payment_date", "-created_at"]
        constraints = [models.UniqueConstraint(
            fields=["company", "reference_number"], name="uq_payments_company_reference"
        )]
        indexes = [models.Index(fields=["company", "payment_date"], name="idx_payments_company_date")]

    @property
    def allocated_amount(self):
        return sum((row.amount for row in self.allocations.all()), Decimal("0.0000"))

    @property
    def unallocated_amount(self):
        return self.amount - self.allocated_amount

    def __str__(self):
        return f"{self.reference_number} - {self.supplier}"


class PaymentAllocation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name="allocations")
    purchase = models.ForeignKey(
        "purchases.Purchase", on_delete=models.PROTECT, related_name="payment_allocations"
    )
    amount = models.DecimalField(
        max_digits=18, decimal_places=4,
        validators=[MinValueValidator(Decimal("0.0001"))],
    )

    class Meta:
        db_table = "payment_allocations"
        constraints = [models.UniqueConstraint(
            fields=["payment", "purchase"], name="uq_payment_allocations_payment_purchase"
        )]
        indexes = [models.Index(fields=["purchase"], name="idx_pay_alloc_purchase")]

    def __str__(self):
        return f"{self.payment.reference_number} → {self.purchase.invoice_number}: {self.amount}"
