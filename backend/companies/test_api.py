import io
from unittest.mock import MagicMock, patch

import httpx
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase
from storage3.exceptions import StorageApiError

from activity_logs.models import ActivityLog
from common.storage import _cached_supabase_client, _is_bucket_public, get_supabase_client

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
        SUPABASE_URL="https://zmykuurcydsunciiugbw.supabase.co",
        SUPABASE_SERVICE_ROLE_KEY="test-service-key",
        SUPABASE_STORAGE_BUCKET="company-logos",
    )
    @patch("common.storage.create_client")
    def test_logo_upload_success_and_validation(self, mock_create_client):
        _cached_supabase_client.cache_clear()
        mock_bucket = MagicMock()
        mock_client = MagicMock()
        mock_client.storage.from_.return_value = mock_bucket
        mock_create_client.return_value = mock_client

        self.client.force_authenticate(user=self.admin)

        # Valid PNG upload
        png_file = SimpleUploadedFile("logo.png", _make_png_bytes(), content_type="image/png")
        res = self.client.post("/api/v1/companies/logo/", {"logo": png_file}, format="multipart")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        expected_prefix = (
            f"https://zmykuurcydsunciiugbw.supabase.co/storage/v1/object/public/"
            f"company-logos/companies/{self.company_a.id}/logo/"
        )
        self.assertTrue(res.data["data"]["logo_url"].startswith(expected_prefix))
        self.company_a.refresh_from_db()
        self.assertEqual(self.company_a.logo_url, res.data["data"]["logo_url"])
        self.assertTrue(ActivityLog.objects.filter(action="COMPANY_LOGO_UPDATED", company=self.company_a).exists())

        # Invalid file type
        bad_file = SimpleUploadedFile("notes.txt", b"not an image", content_type="text/plain")
        bad_res = self.client.post("/api/v1/companies/logo/", {"logo": bad_file}, format="multipart")
        self.assertEqual(bad_res.status_code, status.HTTP_400_BAD_REQUEST)

        # Oversized image (> 2 MB)
        oversized_file = SimpleUploadedFile("big.png", b"0" * (2 * 1024 * 1024 + 1), content_type="image/png")
        big_res = self.client.post("/api/v1/companies/logo/", {"logo": oversized_file}, format="multipart")
        self.assertEqual(big_res.status_code, status.HTTP_400_BAD_REQUEST)

    @override_settings(
        SUPABASE_URL="",
        SUPABASE_SERVICE_ROLE_KEY="",
        SUPABASE_SECRET_KEY="",
        SUPABASE_STORAGE_BUCKET="company-logos",
    )
    def test_logo_upload_missing_supabase_config(self):
        _cached_supabase_client.cache_clear()
        self.client.force_authenticate(user=self.admin)
        png_file = SimpleUploadedFile("logo.png", _make_png_bytes(), content_type="image/png")
        res = self.client.post("/api/v1/companies/logo/", {"logo": png_file}, format="multipart")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Supabase Storage is not configured on the backend.", res.data["errors"]["detail"][0])

    @override_settings(
        SUPABASE_URL="https://zmykuurcydsunciiugbw.supabase.co",
        SUPABASE_SERVICE_ROLE_KEY="test-service-key",
        SUPABASE_STORAGE_BUCKET="company-logos",
    )
    @patch("common.storage.create_client")
    def test_supabase_client_caching_and_error_handling_and_replacement(self, mock_create_client):
        _cached_supabase_client.cache_clear()
        mock_bucket = MagicMock()
        mock_client = MagicMock()
        mock_client.storage.from_.return_value = mock_bucket
        mock_create_client.return_value = mock_client

        # Client is initialized once and cached
        c1, _, bucket1 = get_supabase_client()
        c2, _, bucket2 = get_supabase_client()
        self.assertIs(c1, c2)
        self.assertEqual(bucket1, "company-logos")
        self.assertEqual(bucket2, "company-logos")
        mock_create_client.assert_called_once_with(
            "https://zmykuurcydsunciiugbw.supabase.co",
            "test-service-key",
        )

        self.client.force_authenticate(user=self.admin)

        # Invalid credentials (401)
        mock_bucket.upload.side_effect = StorageApiError("Invalid JWT", "Unauthorized", 401)
        res_401 = self.client.post(
            "/api/v1/companies/logo/",
            {"logo": SimpleUploadedFile("logo.png", _make_png_bytes(), content_type="image/png")},
            format="multipart",
        )
        self.assertEqual(res_401.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("authentication failed", res_401.data["errors"]["detail"][0].lower())

        # Missing bucket (404)
        mock_bucket.upload.side_effect = StorageApiError("Bucket not found", "Not Found", 404)
        res_404 = self.client.post(
            "/api/v1/companies/logo/",
            {"logo": SimpleUploadedFile("logo.png", _make_png_bytes(), content_type="image/png")},
            format="multipart",
        )
        self.assertEqual(res_404.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("company-logos", res_404.data["errors"]["detail"][0])

        # Network failure
        mock_bucket.upload.side_effect = httpx.ConnectError("Network unreachable")
        res_net = self.client.post(
            "/api/v1/companies/logo/",
            {"logo": SimpleUploadedFile("logo.png", _make_png_bytes(), content_type="image/png")},
            format="multipart",
        )
        self.assertEqual(res_net.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Failed to reach Supabase Storage.", res_net.data["errors"]["detail"][0])

        # Replace existing logo and verify old logo is removed only after success
        mock_bucket.upload.side_effect = None
        old_path = f"companies/{self.company_a.id}/logo/oldlogo.png"
        self.company_a.logo_url = (
            f"https://zmykuurcydsunciiugbw.supabase.co/storage/v1/object/public/"
            f"company-logos/{old_path}"
        )
        self.company_a.save(update_fields=["logo_url"])

        res_ok = self.client.post(
            "/api/v1/companies/logo/",
            {"logo": SimpleUploadedFile("new.png", _make_png_bytes(), content_type="image/png")},
            format="multipart",
        )
        self.assertEqual(res_ok.status_code, status.HTTP_200_OK)
        mock_bucket.remove.assert_called_once_with([old_path])

    @override_settings(
        SUPABASE_URL="https://zmykuurcydsunciiugbw.supabase.co",
        SUPABASE_SERVICE_ROLE_KEY="test-service-key",
        SUPABASE_STORAGE_BUCKET="company-logos",
    )
    @patch("common.storage.create_client")
    def test_private_bucket_returns_signed_logo_url(self, mock_create_client):
        _cached_supabase_client.cache_clear()
        _is_bucket_public.cache_clear()

        mock_bucket_info = MagicMock()
        mock_bucket_info.public = False
        mock_bucket = MagicMock()
        mock_bucket.create_signed_url.return_value = {
            "signedURL": "https://zmykuurcydsunciiugbw.supabase.co/storage/v1/object/sign/company-logos/companies/abc/logo/test.png?token=signed123"
        }
        mock_client = MagicMock()
        mock_client.storage.get_bucket.return_value = mock_bucket_info
        mock_client.storage.from_.return_value = mock_bucket
        mock_create_client.return_value = mock_client

        self.company_a.logo_url = (
            f"https://zmykuurcydsunciiugbw.supabase.co/storage/v1/object/public/"
            f"company-logos/companies/{self.company_a.id}/logo/test.png"
        )
        self.company_a.save(update_fields=["logo_url"])

        self.client.force_authenticate(user=self.admin)
        me_res = self.client.get("/api/v1/companies/me/")
        self.assertEqual(me_res.status_code, status.HTTP_200_OK)
        self.assertIn("/storage/v1/object/sign/company-logos/", me_res.data["data"]["logo_url"])

    def test_company_creation_without_logo(self):
        self.client.force_authenticate(user=self.admin)
        res = self.client.post(
            "/api/v1/companies/",
            {"name": "No Logo Corp", "currency_code": "USD"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["data"]["logo_url"], "")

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
