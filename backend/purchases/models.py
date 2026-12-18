"""Purchase invoices and their company-owned invoice lines."""

import uuid
from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models

from companies.models import Company


class Purchase(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        POSTED = "POSTED", "Posted"
        REVERSED = "REVERSED", "Reversed"

    class PaymentMethod(models.TextChoices):
        CASH = "CASH", "Cash"
        BANK = "BANK", "Bank"
        CREDIT = "CREDIT", "Credit"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="purchases")
    supplier = models.ForeignKey(
        "partners.BusinessPartner", on_delete=models.PROTECT, related_name="purchases"
    )
    invoice_number = models.CharField(max_length=100)
    purchase_date = models.DateField()
    payment_method = models.CharField(max_length=10, choices=PaymentMethod.choices)
    payment_ledger = models.ForeignKey(
        "accounts.Ledger", null=True, blank=True, on_delete=models.PROTECT,
        related_name="purchases",
    )
    purchase_ledger = models.ForeignKey(
        "accounts.Ledger", null=True, blank=True, on_delete=models.PROTECT,
        related_name="purchase_expenses",
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    posted_at = models.DateTimeField(null=True, blank=True)
    reversed_at = models.DateTimeField(null=True, blank=True)
    subtotal = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("0.0000"))
    total = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("0.0000"))
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "purchases"
        ordering = ["-purchase_date", "-created_at"]
        constraints = [models.UniqueConstraint(
            fields=["company", "invoice_number"], name="uq_purchases_company_invoice"
        )]
        indexes = [models.Index(fields=["company", "purchase_date"], name="idx_purchases_company_date")]

    def recalculate_totals(self, *, save=False):
        value = sum((line.line_total for line in self.lines.all()), Decimal("0.0000"))
        self.subtotal = value
        self.total = value
        if save:
            self.save(update_fields=["subtotal", "total", "updated_at"])
        return value

    def __str__(self):
        return f"{self.invoice_number} - {self.supplier}"


class PurchaseItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    purchase = models.ForeignKey(Purchase, on_delete=models.CASCADE, related_name="lines")
    item = models.ForeignKey("items.Item", on_delete=models.PROTECT, related_name="purchase_lines")
    quantity = models.DecimalField(
        max_digits=18, decimal_places=4, validators=[MinValueValidator(Decimal("0.0001"))]
    )
    unit_price = models.DecimalField(
        max_digits=18, decimal_places=4, validators=[MinValueValidator(Decimal("0.0000"))]
    )
    line_total = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("0.0000"))

    class Meta:
        db_table = "purchase_items"
        ordering = ["id"]

    def calculate_total(self):
        self.line_total = (self.quantity * self.unit_price).quantize(Decimal("0.0001"))
        return self.line_total

    def save(self, *args, **kwargs):
        self.calculate_total()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.item} x {self.quantity}"
