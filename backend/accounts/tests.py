from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase

from companies.models import Company

from .models import AccountGroup
from .serializers import AccountGroupSerializer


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
