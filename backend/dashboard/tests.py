from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from companies.models import Company, CompanyUser
from partners.models import BusinessPartner
from sales.models import Sale


class DashboardTests(APITestCase):
    def test_summary_is_scoped_to_active_company(self):
        company = Company.objects.create(name="Dashboard Co")
        other = Company.objects.create(name="Other Co")
        user = get_user_model().objects.create_user(email="dashboard@example.test", username="dashboard")
        CompanyUser.objects.create(company=company, user=user, role=CompanyUser.Role.ADMIN)
        for co, total in [(company, "100"), (other, "900")]:
            customer = BusinessPartner.objects.create(company=co, partner_code="C", name="Customer", partner_type="CUSTOMER")
            Sale.objects.create(company=co, customer=customer, invoice_number="S", sale_date="2026-01-01", payment_method="CREDIT", status="POSTED", total=total)
        self.client.force_authenticate(user)
        response = self.client.get("/api/v1/dashboard/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(float(response.data["data"]["receivables"]), 100)
        self.assertEqual(len(response.data["data"]["sales_comparison"]), 12)
