from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from companies.models import Company, CompanyUser

from .models import ActivityLog
from .services import log_activity

User = get_user_model()


class ActivityLogAPITests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@loga.test",
            username="admin_loga",
            password="StrongPassword123!",
        )
        self.viewer = User.objects.create_user(
            email="viewer@loga.test",
            username="viewer_loga",
            password="StrongPassword123!",
        )
        self.other_admin = User.objects.create_user(
            email="admin@logb.test",
            username="admin_logb",
            password="StrongPassword123!",
        )
        self.company_a = Company.objects.create(name="Log Co A")
        self.company_b = Company.objects.create(name="Log Co B")

        CompanyUser.objects.create(company=self.company_a, user=self.admin, role=CompanyUser.Role.ADMIN)
        CompanyUser.objects.create(company=self.company_a, user=self.viewer, role=CompanyUser.Role.VIEWER)
        CompanyUser.objects.create(company=self.company_b, user=self.other_admin, role=CompanyUser.Role.ADMIN)

        self.log_a = log_activity(
            user=self.admin,
            company=self.company_a,
            action="PARTNER_CREATED",
            module="partners",
            description="Created partner",
        )
        self.log_b = log_activity(
            user=self.other_admin,
            company=self.company_b,
            action="COMPANY_UPDATED",
            module="companies",
            description="Updated Company B",
        )

    def test_authorized_list_retrieve_filter_and_readonly(self):
        self.client.force_authenticate(user=self.admin)

        list_res = self.client.get("/api/v1/activity-logs/")
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(list_res.data["data"]["count"], 1)
        self.assertEqual(list_res.data["data"]["results"][0]["action"], "PARTNER_CREATED")

        # Filter by module
        mod_res = self.client.get("/api/v1/activity-logs/?module=partners")
        self.assertEqual(mod_res.data["data"]["count"], 1)

        # Retrieve own company log
        det_res = self.client.get(f"/api/v1/activity-logs/{self.log_a.id}/")
        self.assertEqual(det_res.status_code, status.HTTP_200_OK)

        # Cross-company log must not be accessible
        cross_res = self.client.get(f"/api/v1/activity-logs/{self.log_b.id}/")
        self.assertEqual(cross_res.status_code, status.HTTP_404_NOT_FOUND)

        # Read-only API: POST/PATCH/DELETE must fail with 405
        post_res = self.client.post("/api/v1/activity-logs/", {"action": "FAKE"}, format="json")
        self.assertEqual(post_res.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        del_res = self.client.delete(f"/api/v1/activity-logs/{self.log_a.id}/")
        self.assertEqual(del_res.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_viewer_cannot_access_activity_logs(self):
        self.client.force_authenticate(user=self.viewer)
        res = self.client.get("/api/v1/activity-logs/")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)
