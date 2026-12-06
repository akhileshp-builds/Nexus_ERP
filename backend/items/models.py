"""Unit and Item master models scoped by company."""

import uuid
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models

from companies.models import Company


class Unit(models.Model):
    """Company-owned measurement unit (e.g., Piece/pcs, Kilogram/kg)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        Company,
        on_delete=models.PROTECT,
        related_name="units",
    )
    unit_name = models.CharField(max_length=100)
    symbol = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "units"
        ordering = ["unit_name"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "symbol"],
                name="uq_units_company_symbol",
            ),
        ]
        indexes = [
            models.Index(fields=["company", "symbol"], name="idx_units_company_symbol"),
        ]

    def clean(self) -> None:
        super().clean()
        if not self.unit_name or not self.unit_name.strip():
            raise ValidationError({"unit_name": "Unit name is required."})
        if not self.symbol or not self.symbol.strip():
            raise ValidationError({"symbol": "Unit symbol is required."})

    def __str__(self) -> str:
        return f"{self.unit_name} ({self.symbol})"


class Item(models.Model):
    """Company-owned item master record linked to a Unit."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        Company,
        on_delete=models.PROTECT,
        related_name="items",
    )
    unit = models.ForeignKey(
        Unit,
        on_delete=models.PROTECT,
        related_name="items",
    )
    item_code = models.CharField(max_length=50)
    item_name = models.CharField(max_length=200)
    base_price = models.DecimalField(
        max_digits=18,
        decimal_places=4,
        default=Decimal("0.0000"),
        validators=[MinValueValidator(Decimal("0.0000"))],
    )
    image_url = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "items"
        ordering = ["item_name"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "item_code"],
                name="uq_items_company_code",
            ),
        ]
        indexes = [
            models.Index(fields=["company", "item_code"], name="idx_items_company_code"),
            models.Index(fields=["company", "is_active"], name="idx_items_company_active"),
        ]

    def clean(self) -> None:
        super().clean()
        if not self.item_code or not self.item_code.strip():
            raise ValidationError({"item_code": "Item code is required."})
        if not self.item_name or not self.item_name.strip():
            raise ValidationError({"item_name": "Item name is required."})
        if self.base_price is not None and self.base_price < Decimal("0.0000"):
            raise ValidationError({"base_price": "Base price cannot be negative."})
        if (
            self.unit_id
            and self.company_id
            and self.unit.company_id != self.company_id
        ):
            raise ValidationError({"unit": "Selected unit does not belong to this company."})

    def __str__(self) -> str:
        return f"{self.item_code} - {self.item_name}"
