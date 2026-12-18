from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from accounts.models import AccountGroup, Ledger
from companies.models import Company, CompanyUser
from partners.models import BusinessPartner
from sales.models import Sale


class ReceiptTests(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(name="Receipts Co")
        user = get_user_model().objects.create_user(email="receipt@example.test", username="receipt")
        CompanyUser.objects.create(company=self.company, user=user, role=CompanyUser.Role.SALES)
        self.client.force_authenticate(user)
        self.customer = BusinessPartner.objects.create(company=self.company, partner_code="C1", name="Customer", partner_type="CUSTOMER")
        group = AccountGroup.objects.create(company=self.company, group_code="A", group_name="Assets", group_type="Asset")
        self.ledger = Ledger.objects.create(company=self.company, account_group=group, ledger_code="BANK", ledger_name="Bank")
        self.sale = Sale.objects.create(company=self.company, customer=self.customer, invoice_number="S1", sale_date="2026-12-01", payment_method="CREDIT", total="100")

    def test_allocation_and_overpayment(self):
        data = {"reference_number": "R1", "receipt_date": "2026-12-02", "customer": str(self.customer.pk),
                "ledger": str(self.ledger.pk), "method": "BANK", "amount": "60",
                "allocations": [{"sale": str(self.sale.pk), "amount": "60"}]}
        response = self.client.post("/api/v1/receipts/", data, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        data.update(reference_number="R2", amount="50", allocations=[{"sale": str(self.sale.pk), "amount": "50"}])
        self.assertEqual(self.client.post("/api/v1/receipts/", data, format="json").status_code, 400)
