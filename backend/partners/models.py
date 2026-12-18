"""BusinessPartner model (customers, suppliers, or both)."""

import uuid
from decimal import Decimal
from django.core.validators import MinValueValidator
from django.db import models

from companies.models import Company


class BusinessPartner(models.Model):
    """Company-owned customer, supplier, or combined business partner."""

    class PartnerType(models.TextChoices):
        CUSTOMER = "CUSTOMER", "Customer"
        SUPPLIER = "SUPPLIER", "Supplier"
        BOTH = "BOTH", "Both"

    class BalanceType(models.TextChoices):
        DEBIT = "DEBIT", "Debit"
        CREDIT = "CREDIT", "Credit"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        Company,
        on_delete=models.PROTECT,
        related_name="partners",
    )
    supplier_ledger = models.ForeignKey(
        "accounts.Ledger",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="supplier_partners",
    )
    customer_ledger = models.ForeignKey(
        "accounts.Ledger", null=True, blank=True, on_delete=models.PROTECT,
        related_name="customer_partners",
    )
    partner_code = models.CharField(max_length=50)
    name = models.CharField(max_length=200)
    partner_type = models.CharField(
        max_length=20,
        choices=PartnerType.choices,
    )
    email = models.EmailField(blank=True, default="")
    phone = models.CharField(max_length=30, blank=True, default="")
    address = models.TextField(blank=True, default="")
    city = models.CharField(max_length=100, blank=True, default="")
    state = models.CharField(max_length=100, blank=True, default="")
    country = models.CharField(max_length=100, blank=True, default="")
    pincode = models.CharField(max_length=20, blank=True, default="")
    opening_balance = models.DecimalField(
        max_digits=18,
        decimal_places=4,
        default=Decimal("0.0000"),
        validators=[MinValueValidator(Decimal("0.0000"))],
    )
    balance_type = models.CharField(
        max_length=10,
        choices=BalanceType.choices,
        default=BalanceType.DEBIT,
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "business_partners"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "partner_code"],
                name="uq_business_partners_company_code",
            ),
        ]
        indexes = [
            models.Index(fields=["company", "partner_code"], name="idx_bp_company_code"),
            models.Index(fields=["company", "partner_type"], name="idx_bp_company_type"),
            models.Index(fields=["company", "is_active"], name="idx_bp_company_active"),
        ]

    def __str__(self) -> str:
        return f"{self.partner_code} - {self.name}"
