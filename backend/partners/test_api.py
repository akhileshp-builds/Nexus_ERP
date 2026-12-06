from decimal import Decimal
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from activity_logs.models import ActivityLog
from companies.models import Company, CompanyUser

from .models import BusinessPartner
from .selectors import (
    get_active_customers,
    get_active_suppliers,
    get_company_partner_by_id,
)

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

    def test_create_customer_supplier_and_both(self):
        self.client.force_authenticate(user=self.accountant)

        for code, ptype, btype in [
            ("C-01", "CUSTOMER", "DEBIT"),
            ("S-01", "SUPPLIER", "CREDIT"),
            ("B-01", "BOTH", "DEBIT"),
        ]:
            res = self.client.post(
                "/api/v1/partners/",
                {
                    "partner_code": code,
                    "name": f"Partner {code}",
                    "partner_type": ptype,
                    "email": f"{code.lower()}@example.com",
                    "phone": "9876543210",
                    "address": "100 Main St",
                    "city": "Pune",
                    "state": "MH",
                    "country": "India",
                    "pincode": "411001",
                    "opening_balance": "500.0000",
                    "balance_type": btype,
                },
                format="json",
            )
            self.assertEqual(res.status_code, status.HTTP_201_CREATED)
            self.assertTrue(res.data["success"])
            self.assertEqual(res.data["data"]["partner_type"], ptype)
            self.assertEqual(res.data["data"]["company_id"], str(self.company_a.id))

        self.assertEqual(ActivityLog.objects.filter(action="PARTNER_CREATED", company=self.company_a).count(), 3)
        self.assertEqual(get_active_customers(company=self.company_a).count(), 2)
        self.assertEqual(get_active_suppliers(company=self.company_a).count(), 2)

    def test_list_retrieve_put_patch_and_activate_deactivate(self):
        self.client.force_authenticate(user=self.accountant)
        partner = BusinessPartner.objects.create(
            company=self.company_a,
            partner_code="P-100",
            name="Initial Partner",
            partner_type=BusinessPartner.PartnerType.CUSTOMER,
        )

        # List
        list_res = self.client.get("/api/v1/partners/")
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(list_res.data["data"]["count"], 1)

        # Retrieve
        det_res = self.client.get(f"/api/v1/partners/{partner.id}/")
        self.assertEqual(det_res.status_code, status.HTTP_200_OK)
        self.assertEqual(det_res.data["data"]["partner_code"], "P-100")

        # PATCH partial update
        patch_res = self.client.patch(
            f"/api/v1/partners/{partner.id}/",
            {"city": "Mumbai"},
            format="json",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["data"]["city"], "Mumbai")

        # PUT full update
        put_res = self.client.put(
            f"/api/v1/partners/{partner.id}/",
            {
                "partner_code": "P-100",
                "name": "Updated Partner",
                "partner_type": "BOTH",
                "city": "Delhi",
                "opening_balance": "250.0000",
                "balance_type": "CREDIT",
                "is_active": True,
            },
            format="json",
        )
        self.assertEqual(put_res.status_code, status.HTTP_200_OK)
        self.assertEqual(put_res.data["data"]["name"], "Updated Partner")
        self.assertEqual(put_res.data["data"]["partner_type"], "BOTH")

        # Soft deactivate via DELETE
        del_res = self.client.delete(f"/api/v1/partners/{partner.id}/")
        self.assertEqual(del_res.status_code, status.HTTP_200_OK)
        self.assertFalse(del_res.data["data"]["is_active"])
        self.assertTrue(BusinessPartner.objects.filter(id=partner.id).exists())

        # Activate via POST /activate/
        act_res = self.client.post(f"/api/v1/partners/{partner.id}/activate/")
        self.assertEqual(act_res.status_code, status.HTTP_200_OK)
        self.assertTrue(act_res.data["data"]["is_active"])

        # Deactivate via POST /deactivate/
        deact_res = self.client.post(f"/api/v1/partners/{partner.id}/deactivate/")
        self.assertEqual(deact_res.status_code, status.HTTP_200_OK)
        self.assertFalse(deact_res.data["data"]["is_active"])

    def test_validation_duplicate_code_invalid_type_and_required_fields(self):
        self.client.force_authenticate(user=self.accountant)
        BusinessPartner.objects.create(
            company=self.company_a,
            partner_code="DUP-01",
            name="Existing",
            partner_type=BusinessPartner.PartnerType.CUSTOMER,
        )

        # Duplicate partner_code within same company
        dup = self.client.post(
            "/api/v1/partners/",
            {"partner_code": "DUP-01", "name": "Dup", "partner_type": "CUSTOMER"},
            format="json",
        )
        self.assertEqual(dup.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(dup.data["success"])

        # Invalid partner_type
        bad_type = self.client.post(
            "/api/v1/partners/",
            {"partner_code": "BAD-01", "name": "Bad Type", "partner_type": "EMPLOYEE"},
            format="json",
        )
        self.assertEqual(bad_type.status_code, status.HTTP_400_BAD_REQUEST)

        # Missing required fields
        missing = self.client.post("/api/v1/partners/", {}, format="json")
        self.assertEqual(missing.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("partner_code", missing.data["errors"])
        self.assertIn("name", missing.data["errors"])
        self.assertIn("partner_type", missing.data["errors"])

    def test_search_filter_and_pagination(self):
        self.client.force_authenticate(user=self.accountant)
        for i in range(1, 6):
            BusinessPartner.objects.create(
                company=self.company_a,
                partner_code=f"PG-{i:03d}",
                name=f"Alpha Partner {i}",
                partner_type=BusinessPartner.PartnerType.CUSTOMER if i <= 3 else BusinessPartner.PartnerType.SUPPLIER,
                is_active=(i != 5),
            )

        # Filter by partner_type
        cust_res = self.client.get("/api/v1/partners/?partner_type=CUSTOMER")
        self.assertEqual(cust_res.data["data"]["count"], 3)

        # Filter by is_active
        inactive_res = self.client.get("/api/v1/partners/?is_active=false")
        self.assertEqual(inactive_res.data["data"]["count"], 1)

        # Search by partner_code
        search_res = self.client.get("/api/v1/partners/?search=PG-004")
        self.assertEqual(search_res.data["data"]["count"], 1)

        # Pagination
        page1 = self.client.get("/api/v1/partners/?page=1&page_size=2")
        self.assertEqual(page1.status_code, status.HTTP_200_OK)
        self.assertEqual(page1.data["data"]["count"], 5)
        self.assertEqual(len(page1.data["data"]["results"]), 2)
        self.assertIsNotNone(page1.data["data"]["next"])

    def test_same_code_in_different_company_and_cross_company_isolation(self):
        partner_a = BusinessPartner.objects.create(
            company=self.company_a,
            partner_code="SHARED-01",
            name="Partner A",
            partner_type=BusinessPartner.PartnerType.CUSTOMER,
        )
        self.assertEqual(get_company_partner_by_id(company=self.company_a, partner_id=partner_a.id), partner_a)
        self.assertIsNone(get_company_partner_by_id(company=self.company_b, partner_id=partner_a.id))

        # Company B can use the same partner_code
        self.client.force_authenticate(user=self.user_b)
        create_b = self.client.post(
            "/api/v1/partners/",
            {"partner_code": "SHARED-01", "name": "Partner B", "partner_type": "CUSTOMER"},
            format="json",
        )
        self.assertEqual(create_b.status_code, status.HTTP_201_CREATED)

        # Company B user cannot retrieve, update, or deactivate Company A's partner by UUID
        self.assertEqual(
            self.client.get(f"/api/v1/partners/{partner_a.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.patch(f"/api/v1/partners/{partner_a.id}/", {"name": "Hacked"}, format="json").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.delete(f"/api/v1/partners/{partner_a.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # Spoofing X-Company-ID to Company A must fail with 403
        self.assertEqual(
            self.client.get("/api/v1/partners/", HTTP_X_COMPANY_ID=str(self.company_a.id)).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_unauthorized_and_viewer_permissions(self):
        # Unauthenticated
        self.assertEqual(self.client.get("/api/v1/partners/").status_code, status.HTTP_401_UNAUTHORIZED)

        # Viewer can read, cannot write
        partner = BusinessPartner.objects.create(
            company=self.company_a,
            partner_code="V-01",
            name="Visible Partner",
            partner_type=BusinessPartner.PartnerType.CUSTOMER,
        )
        self.client.force_authenticate(user=self.viewer)
        self.assertEqual(self.client.get("/api/v1/partners/").status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.client.post(
                "/api/v1/partners/",
                {"partner_code": "V-02", "name": "Blocked", "partner_type": "CUSTOMER"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post(f"/api/v1/partners/{partner.id}/deactivate/").status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_partner_type_enforces_balance_type(self):
        self.client.force_authenticate(user=self.accountant)
        bad_cust = self.client.post(
            "/api/v1/partners/",
            {
                "partner_code": "CUST-DR-1",
                "name": "Credit Customer",
                "partner_type": "CUSTOMER",
                "opening_balance": "100.00",
                "balance_type": "CREDIT",
            },
            format="json",
        )
        self.assertEqual(bad_cust.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("balance_type", bad_cust.data["errors"])

        ok_cust = self.client.post(
            "/api/v1/partners/",
            {
                "partner_code": "CUST-DR-2",
                "name": "Debit Customer",
                "partner_type": "CUSTOMER",
                "opening_balance": "100.00",
                "balance_type": "DEBIT",
            },
            format="json",
        )
        self.assertEqual(ok_cust.status_code, status.HTTP_201_CREATED)
        self.assertEqual(ok_cust.data["data"]["balance_type"], "DEBIT")

        bad_sup = self.client.post(
            "/api/v1/partners/",
            {
                "partner_code": "SUP-CR-1",
                "name": "Debit Supplier",
                "partner_type": "SUPPLIER",
                "opening_balance": "100.00",
                "balance_type": "DEBIT",
            },
            format="json",
        )
        self.assertEqual(bad_sup.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("balance_type", bad_sup.data["errors"])

        ok_sup = self.client.post(
            "/api/v1/partners/",
            {
                "partner_code": "SUP-CR-2",
                "name": "Credit Supplier",
                "partner_type": "SUPPLIER",
                "opening_balance": "100.00",
                "balance_type": "CREDIT",
            },
            format="json",
        )
        self.assertEqual(ok_sup.status_code, status.HTTP_201_CREATED)
        self.assertEqual(ok_sup.data["data"]["balance_type"], "CREDIT")

    def test_next_partner_code_endpoint(self):
        self.client.force_authenticate(user=self.accountant)

        res1 = self.client.get("/api/v1/partners/next-code/?partner_type=CUSTOMER")
        self.assertEqual(res1.status_code, status.HTTP_200_OK)
        self.assertEqual(res1.data["data"]["partner_code"], "CUST-001")

        BusinessPartner.objects.create(
            company=self.company_a,
            partner_code="CUST-001",
            name="Customer One",
            partner_type=BusinessPartner.PartnerType.CUSTOMER,
        )
        res2 = self.client.get("/api/v1/partners/next-code/?partner_type=CUSTOMER")
        self.assertEqual(res2.data["data"]["partner_code"], "CUST-002")

        sup1 = self.client.get("/api/v1/partners/next-code/?partner_type=SUPPLIER")
        self.assertEqual(sup1.data["data"]["partner_code"], "SPLR-001")

        BusinessPartner.objects.create(
            company=self.company_a,
            partner_code="SPLR-001",
            name="Supplier One",
            partner_type=BusinessPartner.PartnerType.SUPPLIER,
            balance_type=BusinessPartner.BalanceType.CREDIT,
        )
        sup2 = self.client.get("/api/v1/partners/next-code/?partner_type=SUPPLIER")
        self.assertEqual(sup2.data["data"]["partner_code"], "SPLR-002")
