"""AccountGroup and Ledger models for chart-of-accounts categorization."""

import uuid
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models

from companies.models import Company


class AccountGroup(models.Model):
    """Company-owned accounting group (Asset, Liability, Income, Expense, Equity)."""

    class GroupType(models.TextChoices):
        ASSET = "Asset", "Asset"
        LIABILITY = "Liability", "Liability"
        INCOME = "Income", "Income"
        EXPENSE = "Expense", "Expense"
        EQUITY = "Equity", "Equity"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        Company,
        on_delete=models.PROTECT,
        related_name="account_groups",
    )
    group_code = models.CharField(max_length=50)
    group_name = models.CharField(max_length=200)
    group_type = models.CharField(
        max_length=20,
        choices=GroupType.choices,
    )
    description = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "account_groups"
        ordering = ["group_name"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "group_code"],
                name="uq_account_groups_company_code",
            ),
            models.UniqueConstraint(
                fields=["company", "group_name"],
                name="uq_account_groups_company_name",
            ),
        ]
        indexes = [
            models.Index(fields=["company", "group_code"], name="idx_ag_company_code"),
            models.Index(fields=["company", "group_type"], name="idx_ag_company_type"),
            models.Index(fields=["company", "is_active"], name="idx_ag_company_active"),
        ]

    def clean(self) -> None:
        super().clean()
        if not self.group_code or not self.group_code.strip():
            raise ValidationError({"group_code": "Account group code is required."})
        if not self.group_name or not self.group_name.strip():
            raise ValidationError({"group_name": "Account group name is required."})
        if self.group_type not in self.GroupType.values:
            raise ValidationError(
                {
                    "group_type": (
                        "Group type must be one of: Asset, Liability, Income, Expense, Equity."
                    )
                }
            )

    def __str__(self) -> str:
        return f"{self.group_code} - {self.group_name} ({self.group_type})"


class Ledger(models.Model):
    """Company-owned accounting ledger linked to an AccountGroup."""

    class BalanceType(models.TextChoices):
        DEBIT = "Debit", "Debit"
        CREDIT = "Credit", "Credit"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        Company,
        on_delete=models.PROTECT,
        related_name="ledgers",
    )
    account_group = models.ForeignKey(
        AccountGroup,
        on_delete=models.PROTECT,
        related_name="ledgers",
    )
    ledger_code = models.CharField(max_length=50)
    ledger_name = models.CharField(max_length=200)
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
    notes = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "ledgers"
        ordering = ["ledger_name"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "ledger_code"],
                name="uq_ledgers_company_code",
            ),
        ]
        indexes = [
            models.Index(fields=["company", "ledger_code"], name="idx_ldg_company_code"),
            models.Index(fields=["company", "account_group"], name="idx_ldg_company_group"),
            models.Index(fields=["company", "is_active"], name="idx_ldg_company_active"),
        ]

    def clean(self) -> None:
        super().clean()
        if not self.ledger_code or not self.ledger_code.strip():
            raise ValidationError({"ledger_code": "Ledger code is required."})
        if not self.ledger_name or not self.ledger_name.strip():
            raise ValidationError({"ledger_name": "Ledger name is required."})
        if self.opening_balance is not None and self.opening_balance < Decimal("0.0000"):
            raise ValidationError({"opening_balance": "Opening balance cannot be negative."})
        if self.balance_type not in self.BalanceType.values:
            raise ValidationError(
                {"balance_type": "Balance type must be either Debit or Credit."}
            )
        if (
            self.account_group_id
            and self.company_id
            and self.account_group.company_id != self.company_id
        ):
            raise ValidationError(
                {"account_group": "Selected account group does not belong to this company."}
            )

    def __str__(self) -> str:
        return f"{self.ledger_code} - {self.ledger_name}"
