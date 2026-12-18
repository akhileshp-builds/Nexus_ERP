"""Company-scoped sales invoices and their item lines."""

import uuid
from decimal import Decimal, ROUND_HALF_UP

from django.core.validators import MinValueValidator
from django.db import models


MONEY_QUANTUM = Decimal("0.0001")


def money(value):
    return Decimal(value).quantize(MONEY_QUANTUM, rounding=ROUND_HALF_UP)


class Sale(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        POSTED = "POSTED", "Posted"
        REVERSED = "REVERSED", "Reversed"

    class PaymentMethod(models.TextChoices):
        CASH = "CASH", "Cash"
        BANK = "BANK", "Bank"
        CREDIT = "CREDIT", "Credit"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey("companies.Company", on_delete=models.PROTECT, related_name="sales")
    customer = models.ForeignKey("partners.BusinessPartner", on_delete=models.PROTECT, related_name="sales")
    invoice_number = models.CharField(max_length=80)
    sale_date = models.DateField()
    payment_method = models.CharField(max_length=10, choices=PaymentMethod.choices)
    payment_ledger = models.ForeignKey(
        "accounts.Ledger", null=True, blank=True, on_delete=models.PROTECT, related_name="sales"
    )
    sales_ledger = models.ForeignKey("accounts.Ledger", null=True, blank=True, on_delete=models.PROTECT, related_name="sales_revenue")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    posted_at = models.DateTimeField(null=True, blank=True)
    reversed_at = models.DateTimeField(null=True, blank=True)
    subtotal = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("0.0000"))
    total = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("0.0000"))
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "sales"
        ordering = ["-sale_date", "-created_at"]
        constraints = [models.UniqueConstraint(fields=["company", "invoice_number"], name="uq_sales_company_invoice")]
        indexes = [models.Index(fields=["company", "sale_date"], name="idx_sales_company_date")]

    def recalculate_totals(self, save=False):
        self.subtotal = money(sum((line.line_total for line in self.lines.all()), Decimal("0")))
        self.total = self.subtotal
        if save:
            self.save(update_fields=["subtotal", "total", "updated_at"])

    def __str__(self):
        return f"{self.invoice_number} - {self.customer.name}"


class SaleItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name="lines")
    item = models.ForeignKey("items.Item", on_delete=models.PROTECT, related_name="sale_lines")
    quantity = models.DecimalField(max_digits=18, decimal_places=4, validators=[MinValueValidator(Decimal("0.0001"))])
    unit_price = models.DecimalField(max_digits=18, decimal_places=4, validators=[MinValueValidator(Decimal("0.0000"))])
    line_total = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("0.0000"))

    class Meta:
        db_table = "sale_items"
        ordering = ["id"]

    def save(self, *args, **kwargs):
        self.line_total = money(self.quantity * self.unit_price)
        super().save(*args, **kwargs)
        self.sale.recalculate_totals(save=True)

    def delete(self, *args, **kwargs):
        sale = self.sale
        result = super().delete(*args, **kwargs)
        sale.recalculate_totals(save=True)
        return result

    def __str__(self):
        return f"{self.item.item_name} × {self.quantity}"
