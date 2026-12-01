import uuid
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from companies.models import Company
from .models import BusinessPartner


class BusinessPartnerModelTests(TestCase):
    def setUp(self):
        self.company_a = Company.objects.create(name="Company A")
        self.company_b = Company.objects.create(name="Company B")

    def test_create_valid_partner_types_and_decimal_balance(self):
        for idx, ptype in enumerate(
            [
                BusinessPartner.PartnerType.CUSTOMER,
                BusinessPartner.PartnerType.SUPPLIER,
                BusinessPartner.PartnerType.BOTH,
            ],
            start=1,
        ):
            partner = BusinessPartner.objects.create(
                company=self.company_a,
                partner_code=f"BP-00{idx}",
                name=f"Partner {idx}",
                partner_type=ptype,
                city="Bengaluru",
                state="Karnataka",
                country="India",
                pincode="560001",
                opening_balance=Decimal("1234.5678"),
                balance_type=BusinessPartner.BalanceType.DEBIT,
            )
            self.assertIsInstance(partner.id, uuid.UUID)
            self.assertIsInstance(partner.opening_balance, Decimal)
            self.assertEqual(partner.opening_balance, Decimal("1234.5678"))
            self.assertEqual(partner.partner_type, ptype)

    def test_invalid_partner_type_fails_validation(self):
        partner = BusinessPartner(
            company=self.company_a,
            partner_code="BP-BAD",
            name="Invalid Type",
            partner_type="INVALID",
        )
        with self.assertRaises(ValidationError):
            partner.full_clean()

    def test_unique_partner_code_within_company_and_allowed_across_companies(self):
        BusinessPartner.objects.create(
            company=self.company_a,
            partner_code="CUST-001",
            name="Customer A",
            partner_type=BusinessPartner.PartnerType.CUSTOMER,
        )

        # Duplicate within same company must fail
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                BusinessPartner.objects.create(
                    company=self.company_a,
                    partner_code="CUST-001",
                    name="Duplicate Customer A",
                    partner_type=BusinessPartner.PartnerType.CUSTOMER,
                )

        # Same code in a different company must succeed
        partner_b = BusinessPartner.objects.create(
            company=self.company_b,
            partner_code="CUST-001",
            name="Customer B",
            partner_type=BusinessPartner.PartnerType.CUSTOMER,
        )
        self.assertEqual(partner_b.partner_code, "CUST-001")

    def test_zero_opening_balance_negative_rejection_and_soft_deactivation(self):
        partner = BusinessPartner.objects.create(
            company=self.company_a,
            partner_code="SUP-001",
            name="Zero Balance Supplier",
            partner_type=BusinessPartner.PartnerType.SUPPLIER,
        )
        self.assertEqual(partner.opening_balance, Decimal("0.0000"))
        self.assertEqual(partner.balance_type, BusinessPartner.BalanceType.DEBIT)
        self.assertTrue(partner.is_active)

        # Soft deactivation preserves historical record
        partner.is_active = False
        partner.save(update_fields=["is_active"])
        partner.refresh_from_db()
        self.assertFalse(partner.is_active)

        # Negative opening balance must fail validation
        bad_partner = BusinessPartner(
            company=self.company_a,
            partner_code="SUP-NEG",
            name="Negative Balance",
            partner_type=BusinessPartner.PartnerType.SUPPLIER,
            opening_balance=Decimal("-10.0000"),
        )
        with self.assertRaises(ValidationError):
            bad_partner.full_clean()
