import uuid
from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase

from .models import Company, CompanyUser

User = get_user_model()


class CompanyAndMembershipModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="owner",
            email="owner@example.com",
            password="StrongPassword123!",
        )

    def test_company_creation_with_uuid_pk(self):
        company = Company.objects.create(
            name="Acme Corp",
            legal_name="Acme Corporation Pvt Ltd",
            currency_code="INR",
            fiscal_year_start_month=4,
        )
        self.assertIsInstance(company.id, uuid.UUID)
        self.assertTrue(company.is_active)
        self.assertEqual(company.currency_code, "INR")

    def test_company_user_membership_and_unique_constraint(self):
        company = Company.objects.create(name="Beta LLC")
        membership = CompanyUser.objects.create(
            company=company,
            user=self.user,
            role=CompanyUser.Role.ADMIN,
        )
        self.assertIsInstance(membership.id, uuid.UUID)
        self.assertEqual(membership.role, CompanyUser.Role.ADMIN)

        with self.assertRaises(IntegrityError):
            CompanyUser.objects.create(
                company=company,
                user=self.user,
                role=CompanyUser.Role.VIEWER,
            )

    def test_user_can_have_different_roles_across_companies(self):
        company_a = Company.objects.create(name="Company A")
        company_b = Company.objects.create(name="Company B")

        m1 = CompanyUser.objects.create(
            company=company_a,
            user=self.user,
            role=CompanyUser.Role.ADMIN,
        )
        m2 = CompanyUser.objects.create(
            company=company_b,
            user=self.user,
            role=CompanyUser.Role.ACCOUNTANT,
        )

        self.assertEqual(m1.role, "Admin")
        self.assertEqual(m2.role, "Accountant")
        self.assertEqual(self.user.company_memberships.count(), 2)
