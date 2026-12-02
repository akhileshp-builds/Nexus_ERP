from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db.models import ProtectedError
from rest_framework import status
from rest_framework.test import APITestCase

from activity_logs.models import ActivityLog
from companies.models import Company, CompanyUser

from .models import AccountGroup, Ledger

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


class LedgerAPITests(APITestCase):
    def setUp(self):
        self.accountant = User.objects.create_user(
            email="acct_ldg@compa.test",
            username="acct_ldg_a",
            password="StrongPassword123!",
        )
        self.viewer = User.objects.create_user(
            email="viewer_ldg@compa.test",
            username="viewer_ldg_a",
            password="StrongPassword123!",
        )
        self.admin_b = User.objects.create_user(
            email="admin_ldg@compb.test",
            username="admin_ldg_b",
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

        self.asset_group_a = AccountGroup.objects.create(
            company=self.company_a,
            group_code="AST-01",
            group_name="Current Assets",
            group_type=AccountGroup.GroupType.ASSET,
        )
        self.liability_group_a = AccountGroup.objects.create(
            company=self.company_a,
            group_code="LIA-01",
            group_name="Current Liabilities",
            group_type=AccountGroup.GroupType.LIABILITY,
        )
        self.asset_group_b = AccountGroup.objects.create(
            company=self.company_b,
            group_code="AST-01",
            group_name="Current Assets",
            group_type=AccountGroup.GroupType.ASSET,
        )

    def test_unauthenticated_ledger_request_rejected(self):
        res = self.client.get("/api/v1/ledgers/")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_ledger_crud_filter_search_soft_delete_and_activity_logs(self):
        self.client.force_authenticate(user=self.accountant)

        # Create Debit and Credit ledgers
        res_cash = self.client.post(
            "/api/v1/ledgers/",
            {
                "ledger_code": "LDG-001",
                "ledger_name": "Cash in Hand",
                "account_group": str(self.asset_group_a.id),
                "opening_balance": "10000.0000",
                "balance_type": "Debit",
                "notes": "Main office cash",
            },
            format="json",
        )
        self.assertEqual(res_cash.status_code, status.HTTP_201_CREATED)
        self.assertTrue(res_cash.data["success"])
        self.assertEqual(res_cash.data["data"]["account_group_detail"]["group_name"], "Current Assets")
        cash_id = res_cash.data["data"]["id"]

        res_pay = self.client.post(
            "/api/v1/ledgers/",
            {
                "ledger_code": "LDG-002",
                "ledger_name": "Accounts Payable",
                "account_group": str(self.liability_group_a.id),
                "opening_balance": "5000.5000",
                "balance_type": "Credit",
                "notes": "Trade payables",
            },
            format="json",
        )
        self.assertEqual(res_pay.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res_pay.data["data"]["balance_type"], "Credit")

        self.assertEqual(
            ActivityLog.objects.filter(action="LEDGER_CREATED", company=self.company_a).count(),
            2,
        )

        # Reject duplicate ledger code (case-insensitive)
        dup_res = self.client.post(
            "/api/v1/ledgers/",
            {
                "ledger_code": "ldg-001",
                "ledger_name": "Duplicate Cash",
                "account_group": str(self.asset_group_a.id),
            },
            format="json",
        )
        self.assertEqual(dup_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("ledger_code", dup_res.data["errors"])

        # Reject negative opening balance
        neg_res = self.client.post(
            "/api/v1/ledgers/",
            {
                "ledger_code": "LDG-NEG",
                "ledger_name": "Negative Ledger",
                "account_group": str(self.asset_group_a.id),
                "opening_balance": "-1.0000",
            },
            format="json",
        )
        self.assertEqual(neg_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("opening_balance", neg_res.data["errors"])

        # Reject invalid balance_type
        bad_bal = self.client.post(
            "/api/v1/ledgers/",
            {
                "ledger_code": "LDG-BAD",
                "ledger_name": "Bad Balance Type",
                "account_group": str(self.asset_group_a.id),
                "balance_type": "Both",
            },
            format="json",
        )
        self.assertEqual(bad_bal.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("balance_type", bad_bal.data["errors"])

        # Filter by account_group
        grp_list = self.client.get(f"/api/v1/ledgers/?account_group={self.liability_group_a.id}")
        self.assertEqual(grp_list.status_code, status.HTTP_200_OK)
        self.assertEqual(grp_list.data["data"]["count"], 1)
        self.assertEqual(grp_list.data["data"]["results"][0]["ledger_code"], "LDG-002")

        # Filter by balance_type
        cr_list = self.client.get("/api/v1/ledgers/?balance_type=Credit")
        self.assertEqual(cr_list.data["data"]["count"], 1)

        # Search by code and name
        search_res = self.client.get("/api/v1/ledgers/?search=LDG-001")
        self.assertEqual(search_res.data["data"]["count"], 1)
        self.assertEqual(search_res.data["data"]["results"][0]["ledger_name"], "Cash in Hand")

        # Retrieve
        ret_res = self.client.get(f"/api/v1/ledgers/{cash_id}/")
        self.assertEqual(ret_res.status_code, status.HTTP_200_OK)
        self.assertEqual(ret_res.data["data"]["ledger_name"], "Cash in Hand")

        # Update
        upd_res = self.client.patch(
            f"/api/v1/ledgers/{cash_id}/",
            {"ledger_name": "Petty Cash", "opening_balance": "12000.0000"},
            format="json",
        )
        self.assertEqual(upd_res.status_code, status.HTTP_200_OK)
        self.assertEqual(upd_res.data["data"]["ledger_name"], "Petty Cash")
        self.assertEqual(upd_res.data["data"]["opening_balance"], "12000.0000")

        # Soft delete (deactivates without physical row removal)
        del_res = self.client.delete(f"/api/v1/ledgers/{cash_id}/")
        self.assertEqual(del_res.status_code, status.HTTP_200_OK)
        self.assertFalse(del_res.data["data"]["is_active"])
        self.assertTrue(Ledger.objects.filter(id=cash_id).exists())

        # Filter by is_active
        inactive_list = self.client.get("/api/v1/ledgers/?is_active=false")
        self.assertEqual(inactive_list.data["data"]["count"], 1)
        self.assertEqual(
            ActivityLog.objects.filter(
                action="LEDGER_DEACTIVATED", company=self.company_a
            ).count(),
            1,
        )

    def test_cannot_delete_account_group_referenced_by_ledger(self):
        Ledger.objects.create(
            company=self.company_a,
            account_group=self.asset_group_a,
            ledger_code="LDG-PROT",
            ledger_name="HDFC Bank",
        )
        self.client.force_authenticate(user=self.accountant)
        res = self.client.delete(f"/api/v1/account-groups/{self.asset_group_a.id}/")
        self.assertEqual(res.status_code, status.HTTP_409_CONFLICT)
        self.assertFalse(res.data["success"])
        self.assertTrue(AccountGroup.objects.filter(id=self.asset_group_a.id).exists())

    def test_company_isolation_and_cross_company_account_group_rejection(self):
        ledger_a = Ledger.objects.create(
            company=self.company_a,
            account_group=self.asset_group_a,
            ledger_code="LDG-001",
            ledger_name="Cash A",
        )

        self.client.force_authenticate(user=self.admin_b)

        # Company B cannot link its ledger to Company A's AccountGroup
        cross_group = self.client.post(
            "/api/v1/ledgers/",
            {
                "ledger_code": "LDG-CROSS",
                "ledger_name": "Invalid Link",
                "account_group": str(self.asset_group_a.id),
            },
            format="json",
        )
        self.assertEqual(cross_group.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("account_group", cross_group.data["errors"])

        # Company B can use the same ledger code with its own AccountGroup
        create_b = self.client.post(
            "/api/v1/ledgers/",
            {
                "ledger_code": "LDG-001",
                "ledger_name": "Cash B",
                "account_group": str(self.asset_group_b.id),
            },
            format="json",
        )
        self.assertEqual(create_b.status_code, status.HTTP_201_CREATED)

        # Company B cannot retrieve, update, or deactivate Company A's ledger
        self.assertEqual(
            self.client.get(f"/api/v1/ledgers/{ledger_a.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.patch(
                f"/api/v1/ledgers/{ledger_a.id}/",
                {"ledger_name": "Hijacked"},
                format="json",
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.delete(f"/api/v1/ledgers/{ledger_a.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_viewer_can_read_but_cannot_mutate_ledgers(self):
        ledger = Ledger.objects.create(
            company=self.company_a,
            account_group=self.asset_group_a,
            ledger_code="LDG-V01",
            ledger_name="Viewer Ledger",
        )
        self.client.force_authenticate(user=self.viewer)

        list_res = self.client.get("/api/v1/ledgers/")
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(list_res.data["data"]["count"], 1)

        create_res = self.client.post(
            "/api/v1/ledgers/",
            {
                "ledger_code": "LDG-V02",
                "ledger_name": "Blocked",
                "account_group": str(self.asset_group_a.id),
            },
            format="json",
        )
        self.assertEqual(create_res.status_code, status.HTTP_403_FORBIDDEN)

        patch_res = self.client.patch(
            f"/api/v1/ledgers/{ledger.id}/",
            {"ledger_name": "Blocked"},
            format="json",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_403_FORBIDDEN)

        del_res = self.client.delete(f"/api/v1/ledgers/{ledger.id}/")
        self.assertEqual(del_res.status_code, status.HTTP_403_FORBIDDEN)
