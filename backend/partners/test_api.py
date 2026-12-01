from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from activity_logs.models import ActivityLog
from companies.models import Company, CompanyUser

from .models import BusinessPartner

User = get_user_model()


class BusinessPartnerAPITests(APITestCase):
    def setUp(self):
        self.accountant = User.objects.create_user(
            email="acct@compa.test",
            username="acct_a",
            password="StrongPassword123!",
        )
        self.viewer = User.objects.create_user(
            email="viewer@compa.test",
            username="viewer_a",
            password="StrongPassword123!",
        )
        self.user_b = User.objects.create_user(
            email="admin@compb.test",
            username="admin_b",
            password="StrongPassword123!",
        )

        self.company_a = Company.objects.create(name="Company A")
        self.company_b = Company.objects.create(name="Company B")

        CompanyUser.objects.create(company=self.company_a, user=self.accountant, role=CompanyUser.Role.ACCOUNTANT)
        CompanyUser.objects.create(company=self.company_a, user=self.viewer, role=CompanyUser.Role.VIEWER)
        CompanyUser.objects.create(company=self.company_b, user=self.user_b, role=CompanyUser.Role.ADMIN)

    def test_partner_crud_search_filter_and_soft_deactivate(self):
        self.client.force_authenticate(user=self.accountant)

        # Create CUSTOMER, SUPPLIER, BOTH
        for code, ptype in [("C-01", "CUSTOMER"), ("S-01", "SUPPLIER"), ("B-01", "BOTH")]:
            res = self.client.post(
                "/api/v1/partners/",
                {
                    "partner_code": code,
                    "name": f"Partner {code}",
                    "partner_type": ptype,
                    "email": f"{code.lower()}@example.com",
                    "city": "Pune",
                    "state": "MH",
                    "country": "India",
                    "pincode": "411001",
                    "opening_balance": "500.0000",
                    "balance_type": "DEBIT",
                },
                format="json",
            )
            self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        self.assertEqual(ActivityLog.objects.filter(action="PARTNER_CREATED", company=self.company_a).count(), 3)

        # Duplicate partner code in same company rejected
        dup = self.client.post(
            "/api/v1/partners/",
            {"partner_code": "C-01", "name": "Dup", "partner_type": "CUSTOMER"},
            format="json",
        )
        self.assertEqual(dup.status_code, status.HTTP_400_BAD_REQUEST)

        # Filter by partner_type
        cust_list = self.client.get("/api/v1/partners/?partner_type=CUSTOMER")
        self.assertEqual(cust_list.status_code, status.HTTP_200_OK)
        self.assertEqual(cust_list.data["data"]["count"], 1)

        # Search by code
        search_res = self.client.get("/api/v1/partners/?search=S-01")
        self.assertEqual(search_res.data["data"]["count"], 1)
        partner_id = search_res.data["data"]["results"][0]["id"]

        # Update partner
        upd = self.client.patch(f"/api/v1/partners/{partner_id}/", {"city": "Mumbai"}, format="json")
        self.assertEqual(upd.status_code, status.HTTP_200_OK)
        self.assertEqual(upd.data["data"]["city"], "Mumbai")

        # Soft deactivate
        deact = self.client.delete(f"/api/v1/partners/{partner_id}/")
        self.assertEqual(deact.status_code, status.HTTP_200_OK)
        self.assertFalse(deact.data["data"]["is_active"])
        self.assertTrue(BusinessPartner.objects.filter(id=partner_id).exists())

    def test_same_code_in_different_company_and_cross_company_isolation(self):
        partner_a = BusinessPartner.objects.create(
            company=self.company_a,
            partner_code="SHARED-01",
            name="Partner A",
            partner_type=BusinessPartner.PartnerType.CUSTOMER,
        )

        # Company B can use the same partner_code
        self.client.force_authenticate(user=self.user_b)
        create_b = self.client.post(
            "/api/v1/partners/",
            {"partner_code": "SHARED-01", "name": "Partner B", "partner_type": "CUSTOMER"},
            format="json",
        )
        self.assertEqual(create_b.status_code, status.HTTP_201_CREATED)

        # Company B user cannot retrieve Company A's partner by UUID
        cross = self.client.get(f"/api/v1/partners/{partner_a.id}/")
        self.assertEqual(cross.status_code, status.HTTP_404_NOT_FOUND)

    def test_viewer_can_read_but_cannot_create_partner(self):
        BusinessPartner.objects.create(
            company=self.company_a,
            partner_code="V-01",
            name="Visible Partner",
            partner_type=BusinessPartner.PartnerType.CUSTOMER,
        )
        self.client.force_authenticate(user=self.viewer)

        list_res = self.client.get("/api/v1/partners/")
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)

        create_res = self.client.post(
            "/api/v1/partners/",
            {"partner_code": "V-02", "name": "Blocked", "partner_type": "CUSTOMER"},
            format="json",
        )
        self.assertEqual(create_res.status_code, status.HTTP_403_FORBIDDEN)
