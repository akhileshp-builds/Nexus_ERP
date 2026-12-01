import io
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from activity_logs.models import ActivityLog

from .models import Company, CompanyUser

User = get_user_model()


def _make_png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (10, 10), color="blue").save(buf, format="PNG")
    return buf.getvalue()


class CompanyAndMembershipAPITests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@compa.test",
            username="admin_a",
            password="StrongPassword123!",
        )
        self.viewer = User.objects.create_user(
            email="viewer@compa.test",
            username="viewer_a",
            password="StrongPassword123!",
        )
        self.other_user = User.objects.create_user(
            email="other@compb.test",
            username="admin_b",
            password="StrongPassword123!",
        )
        self.company_a = Company.objects.create(name="Company A", currency_code="USD")
        self.company_b = Company.objects.create(name="Company B", currency_code="INR")

        CompanyUser.objects.create(company=self.company_a, user=self.admin, role=CompanyUser.Role.ADMIN)
        CompanyUser.objects.create(company=self.company_a, user=self.viewer, role=CompanyUser.Role.VIEWER)
        CompanyUser.objects.create(company=self.company_b, user=self.other_user, role=CompanyUser.Role.ADMIN)

    def test_company_crud_and_cross_company_isolation(self):
        self.client.force_authenticate(user=self.admin)

        # GET /companies/me/
        me_res = self.client.get("/api/v1/companies/me/")
        self.assertEqual(me_res.status_code, status.HTTP_200_OK)
        self.assertEqual(me_res.data["data"]["id"], str(self.company_a.id))

        # PATCH /companies/{id}/ as Admin
        upd_res = self.client.patch(
            f"/api/v1/companies/{self.company_a.id}/",
            {"legal_name": "Company A Legal LLC"},
            format="json",
        )
        self.assertEqual(upd_res.status_code, status.HTTP_200_OK)
        self.assertEqual(upd_res.data["data"]["legal_name"], "Company A Legal LLC")
        self.assertTrue(ActivityLog.objects.filter(action="COMPANY_UPDATED", company=self.company_a).exists())

        # Cross-company GET must be rejected (404 from queryset isolation)
        cross_get = self.client.get(f"/api/v1/companies/{self.company_b.id}/")
        self.assertEqual(cross_get.status_code, status.HTTP_404_NOT_FOUND)

        # Cross-company X-Company-ID header must be rejected (403)
        cross_hdr = self.client.get(
            "/api/v1/companies/me/",
            HTTP_X_COMPANY_ID=str(self.company_b.id),
        )
        self.assertEqual(cross_hdr.status_code, status.HTTP_403_FORBIDDEN)

        # Non-admin update must be rejected (403)
        self.client.force_authenticate(user=self.viewer)
        viewer_upd = self.client.patch(
            f"/api/v1/companies/{self.company_a.id}/",
            {"name": "Hacked"},
            format="json",
        )
        self.assertEqual(viewer_upd.status_code, status.HTTP_403_FORBIDDEN)

    @override_settings(
        SUPABASE_URL="https://example.supabase.co",
        SUPABASE_SERVICE_ROLE_KEY="test-service-key",
        SUPABASE_STORAGE_BUCKET="nexus-erp",
    )
    @patch("companies.services.requests.post")
    def test_logo_upload_success_and_validation(self, mock_post):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_post.return_value = mock_resp

        self.client.force_authenticate(user=self.admin)

        # Valid PNG upload
        png_file = SimpleUploadedFile("logo.png", _make_png_bytes(), content_type="image/png")
        res = self.client.post("/api/v1/companies/logo/", {"logo": png_file}, format="multipart")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("https://example.supabase.co/storage/v1/object/public/nexus-erp/companies/", res.data["data"]["logo_url"])
        self.assertTrue(ActivityLog.objects.filter(action="COMPANY_LOGO_UPDATED", company=self.company_a).exists())

        # Invalid file type
        bad_file = SimpleUploadedFile("notes.txt", b"not an image", content_type="text/plain")
        bad_res = self.client.post("/api/v1/companies/logo/", {"logo": bad_file}, format="multipart")
        self.assertEqual(bad_res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_company_user_membership_lifecycle(self):
        self.client.force_authenticate(user=self.admin)

        # Add existing user (other_user) to Company A
        add_res = self.client.post(
            "/api/v1/company-users/",
            {"email": "other@compb.test", "role": "Accountant"},
            format="json",
        )
        self.assertEqual(add_res.status_code, status.HTTP_201_CREATED)
        membership_id = add_res.data["data"]["id"]

        # Duplicate membership must fail
        dup_res = self.client.post(
            "/api/v1/company-users/",
            {"email": "other@compb.test", "role": "Sales"},
            format="json",
        )
        self.assertEqual(dup_res.status_code, status.HTTP_400_BAD_REQUEST)

        # Update role
        patch_res = self.client.patch(
            f"/api/v1/company-users/{membership_id}/",
            {"role": "Purchase"},
            format="json",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["data"]["role"], "Purchase")

        # Deactivate membership
        del_res = self.client.delete(f"/api/v1/company-users/{membership_id}/")
        self.assertEqual(del_res.status_code, status.HTTP_200_OK)
        self.assertFalse(del_res.data["data"]["is_active"])

        # Non-admin cannot manage memberships
        self.client.force_authenticate(user=self.viewer)
        list_res = self.client.get("/api/v1/company-users/")
        self.assertEqual(list_res.status_code, status.HTTP_403_FORBIDDEN)
