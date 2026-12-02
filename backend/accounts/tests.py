from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase

from companies.models import Company

from .models import AccountGroup, Ledger
from .serializers import AccountGroupSerializer, LedgerSerializer


class AccountGroupModelTests(TestCase):
    def setUp(self):
        self.company_a = Company.objects.create(name="Company A")
        self.company_b = Company.objects.create(name="Company B")

    def test_create_account_group_for_each_valid_type(self):
        for idx, gtype in enumerate(["Asset", "Liability", "Income", "Expense", "Equity"], start=1):
            group = AccountGroup.objects.create(
                company=self.company_a,
                group_code=f"GRP-00{idx}",
                group_name=f"{gtype} Group",
                group_type=gtype,
                description=f"Default {gtype} group",
            )
            self.assertEqual(group.group_type, gtype)
            self.assertTrue(group.is_active)
            self.assertIn(group.group_code, str(group))

    def test_invalid_group_type_fails_clean(self):
        group = AccountGroup(
            company=self.company_a,
            group_code="GRP-BAD",
            group_name="Invalid Type",
            group_type="Tax",
        )
        with self.assertRaises(ValidationError) as ctx:
            group.full_clean()
        self.assertIn("group_type", ctx.exception.message_dict)

    def test_missing_required_fields_fail_clean(self):
        group = AccountGroup(
            company=self.company_a,
            group_code="   ",
            group_name="",
            group_type="Asset",
        )
        with self.assertRaises(ValidationError) as ctx:
            group.full_clean()
        self.assertIn("group_code", ctx.exception.message_dict)
        self.assertIn("group_name", ctx.exception.message_dict)

    def test_duplicate_code_or_name_within_company_rejected(self):
        AccountGroup.objects.create(
            company=self.company_a,
            group_code="AST-01",
            group_name="Current Assets",
            group_type=AccountGroup.GroupType.ASSET,
        )
        with self.assertRaises(IntegrityError):
            AccountGroup.objects.create(
                company=self.company_a,
                group_code="AST-01",
                group_name="Other Assets",
                group_type=AccountGroup.GroupType.ASSET,
            )

    def test_same_code_and_name_allowed_across_different_companies(self):
        group_a = AccountGroup.objects.create(
            company=self.company_a,
            group_code="AST-01",
            group_name="Current Assets",
            group_type=AccountGroup.GroupType.ASSET,
        )
        group_b = AccountGroup.objects.create(
            company=self.company_b,
            group_code="AST-01",
            group_name="Current Assets",
            group_type=AccountGroup.GroupType.ASSET,
        )
        self.assertNotEqual(group_a.id, group_b.id)

    def test_serializer_rejects_case_insensitive_duplicate_code_and_name(self):
        AccountGroup.objects.create(
            company=self.company_a,
            group_code="AST-01",
            group_name="Current Assets",
            group_type=AccountGroup.GroupType.ASSET,
        )
        serializer = AccountGroupSerializer(
            data={
                "group_code": "ast-01",
                "group_name": "current assets",
                "group_type": "Asset",
            },
            context={"company": self.company_a},
        )
        self.assertFalse(serializer.is_valid())
        self.assertIn("group_code", serializer.errors)
        self.assertIn("group_name", serializer.errors)


class LedgerModelTests(TestCase):
    def setUp(self):
        self.company_a = Company.objects.create(name="Company A")
        self.company_b = Company.objects.create(name="Company B")
        self.group_a = AccountGroup.objects.create(
            company=self.company_a,
            group_code="AST-01",
            group_name="Current Assets",
            group_type=AccountGroup.GroupType.ASSET,
        )
        self.group_b = AccountGroup.objects.create(
            company=self.company_b,
            group_code="AST-01",
            group_name="Current Assets",
            group_type=AccountGroup.GroupType.ASSET,
        )

    def test_create_ledger_success_with_decimal_opening_balance(self):
        ledger = Ledger.objects.create(
            company=self.company_a,
            account_group=self.group_a,
            ledger_code="LDG-001",
            ledger_name="Cash in Hand",
            opening_balance=Decimal("1500.2500"),
            balance_type=Ledger.BalanceType.DEBIT,
            notes="Petty cash account",
        )
        self.assertEqual(ledger.opening_balance, Decimal("1500.2500"))
        self.assertEqual(ledger.balance_type, "Debit")
        self.assertTrue(ledger.is_active)
        self.assertEqual(str(ledger), "LDG-001 - Cash in Hand")

    def test_required_fields_and_negative_opening_balance_fail_clean(self):
        ledger = Ledger(
            company=self.company_a,
            account_group=self.group_a,
            ledger_code="  ",
            ledger_name="",
            opening_balance=Decimal("-10.0000"),
            balance_type="Invalid",
        )
        with self.assertRaises(ValidationError) as ctx:
            ledger.full_clean()
        self.assertIn("ledger_code", ctx.exception.message_dict)
        self.assertIn("ledger_name", ctx.exception.message_dict)
        self.assertIn("opening_balance", ctx.exception.message_dict)
        self.assertIn("balance_type", ctx.exception.message_dict)

    def test_cross_company_account_group_rejected_on_clean(self):
        ledger = Ledger(
            company=self.company_a,
            account_group=self.group_b,
            ledger_code="LDG-X",
            ledger_name="Cross Company Ledger",
        )
        with self.assertRaises(ValidationError) as ctx:
            ledger.full_clean()
        self.assertIn("account_group", ctx.exception.message_dict)

    def test_duplicate_ledger_code_within_company_rejected(self):
        Ledger.objects.create(
            company=self.company_a,
            account_group=self.group_a,
            ledger_code="LDG-001",
            ledger_name="Cash in Hand",
        )
        with self.assertRaises(IntegrityError):
            Ledger.objects.create(
                company=self.company_a,
                account_group=self.group_a,
                ledger_code="LDG-001",
                ledger_name="Another Cash",
            )

    def test_same_ledger_code_allowed_across_companies(self):
        ledger_a = Ledger.objects.create(
            company=self.company_a,
            account_group=self.group_a,
            ledger_code="LDG-001",
            ledger_name="Cash A",
        )
        ledger_b = Ledger.objects.create(
            company=self.company_b,
            account_group=self.group_b,
            ledger_code="LDG-001",
            ledger_name="Cash B",
        )
        self.assertNotEqual(ledger_a.id, ledger_b.id)

    def test_serializer_validates_case_insensitive_code_and_inactive_group(self):
        Ledger.objects.create(
            company=self.company_a,
            account_group=self.group_a,
            ledger_code="LDG-001",
            ledger_name="Cash in Hand",
        )
        inactive_group = AccountGroup.objects.create(
            company=self.company_a,
            group_code="AST-02",
            group_name="Inactive Assets",
            group_type=AccountGroup.GroupType.ASSET,
            is_active=False,
        )
        serializer = LedgerSerializer(
            data={
                "ledger_code": "ldg-001",
                "ledger_name": "Duplicate Code",
                "account_group": str(inactive_group.id),
                "opening_balance": "10.0000",
                "balance_type": "Credit",
            },
            context={"company": self.company_a},
        )
        self.assertFalse(serializer.is_valid())
        self.assertIn("ledger_code", serializer.errors)
        self.assertIn("account_group", serializer.errors)

        neg_serializer = LedgerSerializer(
            data={
                "ledger_code": "LDG-NEG",
                "ledger_name": "Negative Opening",
                "account_group": str(self.group_a.id),
                "opening_balance": "-5.0000",
                "balance_type": "Debit",
            },
            context={"company": self.company_a},
        )
        self.assertFalse(neg_serializer.is_valid())
        self.assertIn("opening_balance", neg_serializer.errors)
