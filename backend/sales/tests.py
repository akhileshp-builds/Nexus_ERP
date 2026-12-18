from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import AccountGroup, Ledger
from companies.models import Company, CompanyUser
from items.models import Item, Unit
from partners.models import BusinessPartner

User = get_user_model()


class SalesApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="sales@example.test", username="sales-test", password="StrongPassword123!")
        self.company = Company.objects.create(name="Sales Co")
        CompanyUser.objects.create(company=self.company, user=self.user, role=CompanyUser.Role.SALES)
        self.customer = BusinessPartner.objects.create(
            company=self.company, partner_code="C-1", name="Customer One",
            partner_type=BusinessPartner.PartnerType.CUSTOMER,
        )
        self.unit = Unit.objects.create(company=self.company, unit_name="Each", symbol="ea")
        self.item = Item.objects.create(company=self.company, unit=self.unit, item_code="I-1", item_name="Item One", base_price="12.5000")
        group = AccountGroup.objects.create(company=self.company, group_code="ASSET", group_name="Assets", group_type=AccountGroup.GroupType.ASSET)
        self.ledger = Ledger.objects.create(company=self.company, account_group=group, ledger_code="CASH", ledger_name="Cash")
        self.client.force_authenticate(user=self.user)

    def payload(self, **overrides):
        data = {
            "invoice_number": "INV-001", "customer": str(self.customer.id), "sale_date": "2026-12-01",
            "payment_method": "CASH", "payment_ledger": str(self.ledger.id),
            "items": [{"item": str(self.item.id), "quantity": "2.0000", "unit_price": "12.5000"}],
        }
        data.update(overrides)
        return data

    def test_create_calculates_totals_and_retrieve_update_delete(self):
        created = self.client.post("/api/v1/sales/", self.payload(), format="json")
        self.assertEqual(created.status_code, status.HTTP_201_CREATED, created.data)
        sale_id = created.data["data"]["id"]
        self.assertEqual(created.data["data"]["total"], "25.0000")
        self.assertEqual(created.data["data"]["items"][0]["line_total"], "25.0000")

        fetched = self.client.get(f"/api/v1/sales/{sale_id}/")
        self.assertEqual(fetched.status_code, status.HTTP_200_OK)
        updated = self.client.patch(f"/api/v1/sales/{sale_id}/", {"notes": "Paid at counter"}, format="json")
        self.assertEqual(updated.status_code, status.HTTP_200_OK)
        self.assertEqual(updated.data["data"]["notes"], "Paid at counter")
        deleted = self.client.delete(f"/api/v1/sales/{sale_id}/")
        self.assertEqual(deleted.status_code, status.HTTP_200_OK)

    def test_payment_ledger_and_company_scope_validation(self):
        no_ledger = self.client.post("/api/v1/sales/", self.payload(payment_ledger=None), format="json")
        self.assertEqual(no_ledger.status_code, status.HTTP_400_BAD_REQUEST)
        credit_with_ledger = self.client.post("/api/v1/sales/", self.payload(payment_method="CREDIT"), format="json")
        self.assertEqual(credit_with_ledger.status_code, status.HTTP_400_BAD_REQUEST)
        foreign_company = Company.objects.create(name="Other Co")
        foreign_unit = Unit.objects.create(company=foreign_company, unit_name="Other", symbol="ot")
        foreign_item = Item.objects.create(company=foreign_company, unit=foreign_unit, item_code="I-X", item_name="Foreign")
        invalid_line = self.client.post("/api/v1/sales/", self.payload(items=[{"item": str(foreign_item.id), "quantity": "1", "unit_price": "1"}]), format="json")
        self.assertEqual(invalid_line.status_code, status.HTTP_400_BAD_REQUEST)
