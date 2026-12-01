from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APITestCase

from activity_logs.models import ActivityLog
from companies.models import Company, CompanyUser

User = get_user_model()


class AuthAPITests(APITestCase):
    def setUp(self):
        cache.clear()
        self.register_payload = {
            "company_name": "Nexus Trading Co",
            "legal_name": "Nexus Trading Private Limited",
            "company_email": "info@nexustrading.test",
            "phone": "9999999999",
            "address": "123 ERP Street",
            "currency_code": "INR",
            "fiscal_year_start_month": 4,
            "full_name": "Admin Owner",
            "username": "adminowner",
            "email": "owner@nexustrading.test",
            "password": "StrongPassword123!",
            "password_confirm": "StrongPassword123!",
        }

    def test_company_registration_creates_company_user_and_admin_membership(self):
        res = self.client.post("/api/v1/auth/register/", self.register_payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertTrue(res.data["success"])
        data = res.data["data"]
        self.assertIn("access", data)
        self.assertIn("refresh", data)
        self.assertEqual(data["current_role"], "Admin")
        self.assertEqual(data["active_company"]["name"], "Nexus Trading Co")

        user = User.objects.get(email="owner@nexustrading.test")
        self.assertNotEqual(user.password, "StrongPassword123!")
        self.assertTrue(user.check_password("StrongPassword123!"))
        self.assertEqual(Company.objects.count(), 1)
        self.assertEqual(CompanyUser.objects.filter(user=user, role="Admin").count(), 1)
        self.assertTrue(ActivityLog.objects.filter(action="COMPANY_REGISTERED", user=user).exists())

    def test_duplicate_email_or_username_rejected_atomically(self):
        self.client.post("/api/v1/auth/register/", self.register_payload, format="json")
        dup_payload = {**self.register_payload, "company_name": "Another Co", "username": "otheruser"}
        res = self.client.post("/api/v1/auth/register/", dup_payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(res.data["success"])
        self.assertEqual(Company.objects.count(), 1)

    def test_login_refresh_me_change_password_and_logout(self):
        self.client.post("/api/v1/auth/register/", self.register_payload, format="json")

        # Invalid login
        bad = self.client.post(
            "/api/v1/auth/login/",
            {"email": "owner@nexustrading.test", "password": "WrongPassword!"},
            format="json",
        )
        self.assertEqual(bad.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(ActivityLog.objects.filter(action="LOGIN_FAILED").exists())

        # Valid login
        login_res = self.client.post(
            "/api/v1/auth/login/",
            {"email": "owner@nexustrading.test", "password": "StrongPassword123!"},
            format="json",
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)
        access = login_res.data["data"]["access"]
        refresh = login_res.data["data"]["refresh"]

        # /me/
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        me_res = self.client.get("/api/v1/auth/me/")
        self.assertEqual(me_res.status_code, status.HTTP_200_OK)
        self.assertEqual(me_res.data["data"]["user"]["email"], "owner@nexustrading.test")
        self.assertNotIn("password", me_res.data["data"]["user"])
        self.assertIn("company:update", me_res.data["data"]["permissions"])

        # Refresh token
        refresh_res = self.client.post("/api/v1/auth/refresh/", {"refresh": refresh}, format="json")
        self.assertEqual(refresh_res.status_code, status.HTTP_200_OK)
        new_refresh = refresh_res.data["data"]["refresh"]

        # Change password
        cp_res = self.client.post(
            "/api/v1/auth/change-password/",
            {
                "old_password": "StrongPassword123!",
                "new_password": "NewStrongPassword456!",
                "new_password_confirm": "NewStrongPassword456!",
            },
            format="json",
        )
        self.assertEqual(cp_res.status_code, status.HTTP_200_OK)

        # Logout (blacklist refresh token)
        logout_res = self.client.post("/api/v1/auth/logout/", {"refresh": new_refresh}, format="json")
        self.assertEqual(logout_res.status_code, status.HTTP_200_OK)
        self.assertTrue(ActivityLog.objects.filter(action="LOGOUT").exists())

        # Using blacklisted refresh token must fail
        reuse_res = self.client.post("/api/v1/auth/refresh/", {"refresh": new_refresh}, format="json")
        self.assertEqual(reuse_res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_company_switching_validates_membership(self):
        reg = self.client.post("/api/v1/auth/register/", self.register_payload, format="json")
        access = reg.data["data"]["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

        user = User.objects.get(email="owner@nexustrading.test")
        company_b = Company.objects.create(name="Authorized Co B")
        CompanyUser.objects.create(company=company_b, user=user, role=CompanyUser.Role.ACCOUNTANT)
        unauthorized_company = Company.objects.create(name="Unauthorized Co C")

        # Valid switch
        sw_ok = self.client.post(
            "/api/v1/auth/switch-company/",
            {"company_id": str(company_b.id)},
            format="json",
        )
        self.assertEqual(sw_ok.status_code, status.HTTP_200_OK)
        self.assertEqual(sw_ok.data["data"]["active_company"]["id"], str(company_b.id))
        self.assertEqual(sw_ok.data["data"]["current_role"], "Accountant")

        # Unauthorized switch must be rejected
        sw_bad = self.client.post(
            "/api/v1/auth/switch-company/",
            {"company_id": str(unauthorized_company.id)},
            format="json",
        )
        self.assertEqual(sw_bad.status_code, status.HTTP_403_FORBIDDEN)
