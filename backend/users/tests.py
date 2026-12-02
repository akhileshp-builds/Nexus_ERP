import uuid
from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase

User = get_user_model()


class UserModelTests(TestCase):
    def test_create_user_with_uuid_pk(self):
        user = User.objects.create_user(
            username="alice",
            email="Alice@Example.com",
            password="StrongPassword123!",
            full_name="Alice Example",
        )
        self.assertIsInstance(user.id, uuid.UUID)
        self.assertEqual(user.email, "Alice@example.com")
        self.assertTrue(user.check_password("StrongPassword123!"))
        self.assertNotEqual(user.password, "StrongPassword123!")
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertEqual(User.USERNAME_FIELD, "email")
        self.assertEqual(User.REQUIRED_FIELDS, ["username"])

    def test_create_superuser(self):
        admin = User.objects.create_superuser(
            email="admin@example.com",
            username="admin",
            password="AdminPassword123!",
        )
        self.assertIsInstance(admin.id, uuid.UUID)
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
        self.assertTrue(admin.is_active)
        self.assertTrue(admin.check_password("AdminPassword123!"))

    def test_unique_email_constraint(self):
        User.objects.create_user(
            username="alice1",
            email="dup@example.com",
            password="StrongPassword123!",
        )
        with self.assertRaises(IntegrityError):
            User.objects.create_user(
                username="alice2",
                email="dup@example.com",
                password="StrongPassword123!",
            )
