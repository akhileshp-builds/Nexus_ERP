"""Immutable, balanced general-ledger journal entries."""

import uuid
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from companies.models import Company


class JournalEntry(models.Model):
    class EntryType(models.TextChoices):
        POSTING = "POSTING", "Posting"
        REVERSAL = "REVERSAL", "Reversal"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="journal_entries")
    entry_number = models.CharField(max_length=40)
    entry_date = models.DateField()
    description = models.CharField(max_length=300)
    entry_type = models.CharField(max_length=10, choices=EntryType.choices, default=EntryType.POSTING)
    source_purchase = models.OneToOneField(
        "purchases.Purchase", null=True, blank=True, on_delete=models.PROTECT,
        related_name="journal_entry",
    )
    source_payment = models.OneToOneField(
        "payments.Payment", null=True, blank=True, on_delete=models.PROTECT,
        related_name="journal_entry",
    )
    source_sale = models.OneToOneField("sales.Sale", null=True, blank=True, on_delete=models.PROTECT, related_name="journal_entry")
    source_receipt = models.OneToOneField("receipts.Receipt", null=True, blank=True, on_delete=models.PROTECT, related_name="journal_entry")
    reversal_of = models.OneToOneField(
        "self", null=True, blank=True, on_delete=models.PROTECT,
        related_name="reversal_entry",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="journal_entries",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "journal_entries"
        ordering = ["-entry_date", "-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["company", "entry_number"], name="uq_je_company_number"),
            models.CheckConstraint(
                condition=(
                    Q(source_purchase__isnull=False, source_payment__isnull=True, source_sale__isnull=True, source_receipt__isnull=True, reversal_of__isnull=True)
                    | Q(source_purchase__isnull=True, source_payment__isnull=False, source_sale__isnull=True, source_receipt__isnull=True, reversal_of__isnull=True)
                    | Q(source_purchase__isnull=True, source_payment__isnull=True, source_sale__isnull=False, source_receipt__isnull=True, reversal_of__isnull=True)
                    | Q(source_purchase__isnull=True, source_payment__isnull=True, source_sale__isnull=True, source_receipt__isnull=False, reversal_of__isnull=True)
                    | Q(source_purchase__isnull=True, source_payment__isnull=True, source_sale__isnull=True, source_receipt__isnull=True, reversal_of__isnull=False)
                ),
                name="ck_je_single_source",
            ),
        ]

    @property
    def debit_total(self):
        return sum((line.debit for line in self.lines.all()), Decimal("0.0000"))

    @property
    def credit_total(self):
        return sum((line.credit for line in self.lines.all()), Decimal("0.0000"))

    def __str__(self):
        return f"{self.entry_number} - {self.entry_date}"


class JournalLine(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    entry = models.ForeignKey(JournalEntry, on_delete=models.CASCADE, related_name="lines")
    ledger = models.ForeignKey("accounts.Ledger", on_delete=models.PROTECT, related_name="journal_lines")
    partner = models.ForeignKey(
        "partners.BusinessPartner", null=True, blank=True, on_delete=models.PROTECT,
        related_name="journal_lines",
    )
    description = models.CharField(max_length=300, blank=True, default="")
    debit = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("0.0000"))
    credit = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("0.0000"))

    class Meta:
        db_table = "journal_lines"
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(condition=Q(debit__gte=0, credit__gte=0), name="ck_jl_nonnegative"),
            models.CheckConstraint(
                condition=(Q(debit__gt=0, credit=0) | Q(credit__gt=0, debit=0)),
                name="ck_jl_one_side_only",
            ),
        ]
        indexes = [models.Index(fields=["ledger", "entry"], name="idx_jl_ledger_entry")]

    def clean(self):
        super().clean()
        if (self.debit or Decimal("0.0000")) <= 0 and (self.credit or Decimal("0.0000")) <= 0:
            raise ValidationError("A journal line must have a positive debit or credit.")
        if self.debit and self.credit:
            raise ValidationError("A journal line cannot contain both a debit and credit.")
        if self.entry_id and self.ledger_id and self.entry.company_id != self.ledger.company_id:
            raise ValidationError({"ledger": "Ledger and journal entry must belong to the same company."})
        if self.partner_id and self.partner.company_id != self.entry.company_id:
            raise ValidationError({"partner": "Partner and journal entry must belong to the same company."})

    def __str__(self):
        return f"{self.ledger.ledger_name}: Dr {self.debit} / Cr {self.credit}"
