"""AccountGroup model for categorizing ledgers within a company."""

import uuid
from django.core.exceptions import ValidationError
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
