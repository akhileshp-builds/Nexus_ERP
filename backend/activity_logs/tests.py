import uuid
from django.contrib.auth import get_user_model
from django.test import TestCase

from companies.models import Company
from .models import ActivityLog

User = get_user_model()


class ActivityLogModelTests(TestCase):
    def setUp(self):
        self.company = Company.objects.create(name="Audit Corp")
        self.user = User.objects.create_user(
            username="auditor",
            email="auditor@example.com",
            password="StrongPassword123!",
        )

    def test_create_company_activity_log(self):
        entity_id = uuid.uuid4()
        log = ActivityLog.objects.create(
            company=self.company,
            user=self.user,
            action="PARTNER_CREATED",
            module="partners",
            description="Created partner CUST-001",
            entity_type="BusinessPartner",
            entity_id=entity_id,
            ip_address="127.0.0.1",
        )
        self.assertIsInstance(log.id, uuid.UUID)
        self.assertEqual(log.company, self.company)
        self.assertEqual(log.user, self.user)
        self.assertEqual(log.entity_id, entity_id)

    def test_create_global_auth_activity_log_without_company(self):
        log = ActivityLog.objects.create(
            company=None,
            user=self.user,
            action="LOGIN_SUCCESS",
            module="auth",
            description="User logged in",
            ip_address="127.0.0.1",
        )
        self.assertIsNone(log.company)
        self.assertEqual(log.action, "LOGIN_SUCCESS")
