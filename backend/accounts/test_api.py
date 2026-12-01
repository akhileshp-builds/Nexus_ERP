from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db.models import ProtectedError
from rest_framework import status
from rest_framework.test import APITestCase

from activity_logs.models import ActivityLog
from companies.models import Company, CompanyUser

from .models import AccountGroup

User = get_user_model()


class AccountGroupAPITests(APITestCase):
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
        self.admin_b = User.objects.create_user(
            email="admin@compb.test",
            username="admin_b",
            password="StrongPassword123!",
        )

        self.company_a = Company.objects.create(name="Company A")
        self.company_b = Company.objects.create(name="Company B")

        CompanyUser.objects.create(
            company=self.company_a,
            user=self.accountant,
            role=CompanyUser.Role.ACCOUNTANT,
        )
        CompanyUser.objects.create(
            company=self.company_a,
            user=self.viewer,
            role=CompanyUser.Role.VIEWER,
        )
        CompanyUser.objects.create(
            company=self.company_b,
            user=self.admin_b,
            role=CompanyUser.Role.ADMIN,
        )

    def test_unauthenticated_request_rejected(self):
        res = self.client.get("/api/v1/account-groups/")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_crud_filter_search_and_activity_logs(self):
        self.client.force_authenticate(user=self.accountant)

        # Create groups across all 5 types
        payloads = [
            ("AG-01", "Current Assets", "Asset", "Cash, bank, and receivables"),
            ("AG-02", "Current Liabilities", "Liability", "Payables"),
            ("AG-03", "Operating Income", "Income", "Sales revenue"),
            ("AG-04", "Operating Expenses", "Expense", "Rent and utilities"),
            ("AG-05", "Owner Equity", "Equity", "Shareholder capital"),
        ]
        for code, name, gtype, desc in payloads:
            res = self.client.post(
                "/api/v1/account-groups/",
                {
                    "group_code": code,
                    "group_name": name,
                    "group_type": gtype,
                    "description": desc,
                    "is_active": True,
                },
                format="json",
            )
            self.assertEqual(res.status_code, status.HTTP_201_CREATED)
            self.assertTrue(res.data["success"])
            self.assertEqual(res.data["data"]["group_type"], gtype)

        self.assertEqual(
            ActivityLog.objects.filter(
                action="ACCOUNT_GROUP_CREATED",
                company=self.company_a,
            ).count(),
            5,
        )

        # Duplicate group_code rejected
        dup_code = self.client.post(
            "/api/v1/account-groups/",
            {"group_code": "ag-01", "group_name": "Unique Name", "group_type": "Asset"},
            format="json",
        )
        self.assertEqual(dup_code.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(dup_code.data["success"])
        self.assertIn("group_code", dup_code.data["errors"])

        # Duplicate group_name rejected
        dup_name = self.client.post(
            "/api/v1/account-groups/",
            {"group_code": "AG-99", "group_name": "Current Assets", "group_type": "Asset"},
            format="json",
        )
        self.assertEqual(dup_name.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("group_name", dup_name.data["errors"])

        # Invalid group_type rejected
        bad_type = self.client.post(
            "/api/v1/account-groups/",
            {"group_code": "AG-BAD", "group_name": "Bad Group", "group_type": "Unknown"},
            format="json",
        )
        self.assertEqual(bad_type.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("group_type", bad_type.data["errors"])

        # Filter by group_type
        asset_list = self.client.get("/api/v1/account-groups/?group_type=Asset")
        self.assertEqual(asset_list.status_code, status.HTTP_200_OK)
        self.assertEqual(asset_list.data["data"]["count"], 1)
        group_id = asset_list.data["data"]["results"][0]["id"]

        # Search by code and name
        search_res = self.client.get("/api/v1/account-groups/?search=AG-03")
        self.assertEqual(search_res.data["data"]["count"], 1)
        self.assertEqual(search_res.data["data"]["results"][0]["group_name"], "Operating Income")

        # Retrieve individual group
        ret = self.client.get(f"/api/v1/account-groups/{group_id}/")
        self.assertEqual(ret.status_code, status.HTTP_200_OK)
        self.assertEqual(ret.data["data"]["group_code"], "AG-01")

        # Update group (name + deactivate)
        upd = self.client.patch(
            f"/api/v1/account-groups/{group_id}/",
            {"description": "Updated description", "is_active": False},
            format="json",
        )
        self.assertEqual(upd.status_code, status.HTTP_200_OK)
        self.assertEqual(upd.data["data"]["description"], "Updated description")
        self.assertFalse(upd.data["data"]["is_active"])

        # Filter by is_active
        inactive_list = self.client.get("/api/v1/account-groups/?is_active=false")
        self.assertEqual(inactive_list.data["data"]["count"], 1)

        # Delete unreferenced group
        del_res = self.client.delete(f"/api/v1/account-groups/{group_id}/")
        self.assertEqual(del_res.status_code, status.HTTP_200_OK)
        self.assertFalse(AccountGroup.objects.filter(id=group_id).exists())
        self.assertEqual(
            ActivityLog.objects.filter(
                action="ACCOUNT_GROUP_DELETED",
                company=self.company_a,
            ).count(),
            1,
        )

    def test_protected_delete_returns_conflict_when_referenced(self):
        group = AccountGroup.objects.create(
            company=self.company_a,
            group_code="AG-PROT",
            group_name="Protected Group",
            group_type=AccountGroup.GroupType.ASSET,
        )
        self.client.force_authenticate(user=self.accountant)

        with patch.object(
            AccountGroup,
            "delete",
            side_effect=ProtectedError("Referenced by ledger", set()),
        ):
            res = self.client.delete(f"/api/v1/account-groups/{group.id}/")

        self.assertEqual(res.status_code, status.HTTP_409_CONFLICT)
        self.assertFalse(res.data["success"])
        self.assertIn("detail", res.data["errors"])
        self.assertTrue(AccountGroup.objects.filter(id=group.id).exists())

    def test_company_data_isolation(self):
        group_a = AccountGroup.objects.create(
            company=self.company_a,
            group_code="AG-SHARED",
            group_name="Cash and Bank",
            group_type=AccountGroup.GroupType.ASSET,
        )

        # Company B can create with the same code and name
        self.client.force_authenticate(user=self.admin_b)
        create_b = self.client.post(
            "/api/v1/account-groups/",
            {
                "group_code": "AG-SHARED",
                "group_name": "Cash and Bank",
                "group_type": "Asset",
            },
            format="json",
        )
        self.assertEqual(create_b.status_code, status.HTTP_201_CREATED)

        # Company B cannot retrieve, update, or delete Company A's account group
        self.assertEqual(
            self.client.get(f"/api/v1/account-groups/{group_a.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.patch(
                f"/api/v1/account-groups/{group_a.id}/",
                {"group_name": "Hijacked"},
                format="json",
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.delete(f"/api/v1/account-groups/{group_a.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_viewer_can_read_but_cannot_mutate(self):
        group = AccountGroup.objects.create(
            company=self.company_a,
            group_code="AG-V01",
            group_name="Viewer Visible",
            group_type=AccountGroup.GroupType.EXPENSE,
        )
        self.client.force_authenticate(user=self.viewer)

        list_res = self.client.get("/api/v1/account-groups/")
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(list_res.data["data"]["count"], 1)

        create_res = self.client.post(
            "/api/v1/account-groups/",
            {"group_code": "AG-V02", "group_name": "Blocked", "group_type": "Expense"},
            format="json",
        )
        self.assertEqual(create_res.status_code, status.HTTP_403_FORBIDDEN)

        patch_res = self.client.patch(
            f"/api/v1/account-groups/{group.id}/",
            {"group_name": "Blocked"},
            format="json",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_403_FORBIDDEN)

        del_res = self.client.delete(f"/api/v1/account-groups/{group.id}/")
        self.assertEqual(del_res.status_code, status.HTTP_403_FORBIDDEN)
