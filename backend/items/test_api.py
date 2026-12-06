import io
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image as PILImage
from rest_framework import status
from rest_framework.test import APITestCase

from activity_logs.models import ActivityLog
from common.storage import _cached_supabase_client
from companies.models import Company, CompanyUser

from .models import Item, Unit

User = get_user_model()


def _make_png_bytes() -> bytes:
    buf = io.BytesIO()
    PILImage.new("RGB", (16, 16), color=(50, 120, 200)).save(buf, format="PNG")
    return buf.getvalue()


class ItemMasterAPITests(APITestCase):
    def setUp(self):
        self.accountant = User.objects.create_user(
            email="acct_item@compa.test",
            username="acct_item_a",
            password="StrongPassword123!",
        )
        self.viewer = User.objects.create_user(
            email="viewer_item@compa.test",
            username="viewer_item_a",
            password="StrongPassword123!",
        )
        self.admin_b = User.objects.create_user(
            email="admin_item@compb.test",
            username="admin_item_b",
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

        self.unit_pcs = Unit.objects.create(
            company=self.company_a,
            unit_name="Pieces",
            symbol="pcs",
        )
        self.unit_b = Unit.objects.create(
            company=self.company_b,
            unit_name="Box",
            symbol="box",
        )

    def test_unauthenticated_requests_rejected(self):
        self.assertEqual(
            self.client.get("/api/v1/items/").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.get("/api/v1/units/").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_unit_crud_and_protected_delete_when_used_by_item(self):
        self.client.force_authenticate(user=self.accountant)

        # Create unit
        create_res = self.client.post(
            "/api/v1/units/",
            {"unit_name": "Kilogram", "symbol": "kg"},
            format="json",
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        unit_id = create_res.data["data"]["id"]

        # Update unit
        upd_res = self.client.patch(
            f"/api/v1/units/{unit_id}/",
            {"unit_name": "Kilograms"},
            format="json",
        )
        self.assertEqual(upd_res.status_code, status.HTTP_200_OK)
        self.assertEqual(upd_res.data["data"]["unit_name"], "Kilograms")

        # Link an item to unit_pcs -> deleting unit_pcs must return 409 Conflict
        Item.objects.create(
            company=self.company_a,
            unit=self.unit_pcs,
            item_code="ITM-LINK",
            item_name="Linked Item",
        )
        prot_res = self.client.delete(f"/api/v1/units/{self.unit_pcs.id}/")
        self.assertEqual(prot_res.status_code, status.HTTP_409_CONFLICT)

        # Unreferenced unit deletes cleanly
        del_res = self.client.delete(f"/api/v1/units/{unit_id}/")
        self.assertEqual(del_res.status_code, status.HTTP_200_OK)
        self.assertFalse(Unit.objects.filter(id=unit_id).exists())

    def test_item_crud_filter_search_soft_deactivate_and_activity_logs(self):
        self.client.force_authenticate(user=self.accountant)

        # Create item
        res = self.client.post(
            "/api/v1/items/",
            {
                "item_code": "ITM-001",
                "item_name": "Wireless Mouse",
                "unit": str(self.unit_pcs.id),
                "base_price": "450.0000",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertTrue(res.data["success"])
        self.assertEqual(res.data["data"]["unit_detail"]["symbol"], "pcs")
        item_id = res.data["data"]["id"]

        # Duplicate item_code rejected
        dup = self.client.post(
            "/api/v1/items/",
            {
                "item_code": "itm-001",
                "item_name": "Dup Mouse",
                "unit": str(self.unit_pcs.id),
                "base_price": "10.0000",
            },
            format="json",
        )
        self.assertEqual(dup.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("item_code", dup.data["errors"])

        # Negative base_price rejected
        neg = self.client.post(
            "/api/v1/items/",
            {
                "item_code": "ITM-NEG",
                "item_name": "Negative",
                "unit": str(self.unit_pcs.id),
                "base_price": "-5.0000",
            },
            format="json",
        )
        self.assertEqual(neg.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("base_price", neg.data["errors"])

        # Search
        search_res = self.client.get("/api/v1/items/?search=Wireless")
        self.assertEqual(search_res.data["data"]["count"], 1)

        # Update
        upd_res = self.client.patch(
            f"/api/v1/items/{item_id}/",
            {"item_name": "Ergonomic Mouse", "base_price": "599.5000"},
            format="json",
        )
        self.assertEqual(upd_res.status_code, status.HTTP_200_OK)
        self.assertEqual(upd_res.data["data"]["item_name"], "Ergonomic Mouse")

        # Soft deactivate
        deact_res = self.client.delete(f"/api/v1/items/{item_id}/")
        self.assertEqual(deact_res.status_code, status.HTTP_200_OK)
        self.assertFalse(deact_res.data["data"]["is_active"])
        self.assertTrue(Item.objects.filter(id=item_id).exists())

        # Filter by is_active
        inactive_res = self.client.get("/api/v1/items/?is_active=false")
        self.assertEqual(inactive_res.data["data"]["count"], 1)
        self.assertTrue(
            ActivityLog.objects.filter(action="ITEM_CREATED", company=self.company_a).exists()
        )
        self.assertTrue(
            ActivityLog.objects.filter(action="ITEM_DEACTIVATED", company=self.company_a).exists()
        )

    @override_settings(
        SUPABASE_URL="https://example.supabase.co",
        SUPABASE_SERVICE_ROLE_KEY="test-service-key",
        SUPABASE_STORAGE_BUCKET="nexus-erp",
    )
    @patch("common.storage.create_client")
    def test_item_image_upload_to_supabase_and_validation(self, mock_create_client):
        _cached_supabase_client.cache_clear()
        mock_bucket = MagicMock()
        mock_client = MagicMock()
        mock_client.storage.from_.return_value = mock_bucket
        mock_create_client.return_value = mock_client

        item = Item.objects.create(
            company=self.company_a,
            unit=self.unit_pcs,
            item_code="ITM-IMG",
            item_name="Laptop",
        )
        self.client.force_authenticate(user=self.accountant)

        png_file = SimpleUploadedFile("laptop.png", _make_png_bytes(), content_type="image/png")
        res = self.client.post(
            f"/api/v1/items/{item.id}/image/",
            {"image": png_file},
            format="multipart",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn(
            f"https://example.supabase.co/storage/v1/object/public/nexus-erp/items/{self.company_a.id}/",
            res.data["data"]["image_url"],
        )
        self.assertTrue(
            ActivityLog.objects.filter(
                action="ITEM_IMAGE_UPDATED",
                company=self.company_a,
                entity_id=item.id,
            ).exists()
        )

        # Invalid file type rejected
        bad_file = SimpleUploadedFile("notes.txt", b"not an image", content_type="text/plain")
        bad_res = self.client.post(
            f"/api/v1/items/{item.id}/image/",
            {"image": bad_file},
            format="multipart",
        )
        self.assertEqual(bad_res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_company_isolation_and_cross_company_unit_rejection(self):
        item_a = Item.objects.create(
            company=self.company_a,
            unit=self.unit_pcs,
            item_code="ITM-SHARED",
            item_name="Item A",
        )

        self.client.force_authenticate(user=self.admin_b)

        # Company B cannot link to Company A's unit
        cross_unit = self.client.post(
            "/api/v1/items/",
            {
                "item_code": "ITM-CROSS",
                "item_name": "Invalid Unit Link",
                "unit": str(self.unit_pcs.id),
                "base_price": "10.0000",
            },
            format="json",
        )
        self.assertEqual(cross_unit.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("unit", cross_unit.data["errors"])

        # Company B can use the same item_code with its own unit
        create_b = self.client.post(
            "/api/v1/items/",
            {
                "item_code": "ITM-SHARED",
                "item_name": "Item B",
                "unit": str(self.unit_b.id),
                "base_price": "20.0000",
            },
            format="json",
        )
        self.assertEqual(create_b.status_code, status.HTTP_201_CREATED)

        # Company B cannot access or mutate Company A's item or unit
        self.assertEqual(
            self.client.get(f"/api/v1/items/{item_a.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.patch(
                f"/api/v1/items/{item_a.id}/",
                {"item_name": "Hijacked"},
                format="json",
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.delete(f"/api/v1/units/{self.unit_pcs.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_viewer_can_read_but_cannot_mutate_items_or_units(self):
        item = Item.objects.create(
            company=self.company_a,
            unit=self.unit_pcs,
            item_code="ITM-V01",
            item_name="Viewer Item",
        )
        self.client.force_authenticate(user=self.viewer)

        self.assertEqual(self.client.get("/api/v1/items/").status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get("/api/v1/units/").status_code, status.HTTP_200_OK)

        self.assertEqual(
            self.client.post(
                "/api/v1/items/",
                {
                    "item_code": "ITM-V02",
                    "item_name": "Blocked",
                    "unit": str(self.unit_pcs.id),
                },
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.patch(
                f"/api/v1/items/{item.id}/",
                {"item_name": "Blocked"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.delete(f"/api/v1/items/{item.id}/").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post(
                "/api/v1/units/",
                {"unit_name": "Blocked", "symbol": "blk"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
