"""Company and CompanyUser membership models."""

import uuid
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Company(models.Model):
    """Tenant company profile."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    legal_name = models.CharField(max_length=200, blank=True, default="")
    tax_number = models.CharField(max_length=100, blank=True, default="")
    email = models.EmailField(blank=True, default="")
    phone = models.CharField(max_length=30, blank=True, default="")
    address = models.TextField(blank=True, default="")
    city = models.CharField(max_length=100, blank=True, default="")
    state = models.CharField(max_length=100, blank=True, default="")
    country = models.CharField(max_length=100, blank=True, default="")
    pincode = models.CharField(max_length=20, blank=True, default="")
    currency_code = models.CharField(max_length=3, default="USD")
    fiscal_year_start_month = models.PositiveSmallIntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(12)],
    )
    logo_url = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "companies"
        verbose_name_plural = "companies"
        ordering = ["name"]
        indexes = [
            models.Index(fields=["is_active"], name="idx_companies_active"),
        ]

    def __str__(self) -> str:
        return self.name


class CompanyUser(models.Model):
    """Associates a User with a Company and assigns a company-scoped role."""

    class Role(models.TextChoices):
        ADMIN = "Admin", "Admin"
        ACCOUNTANT = "Accountant", "Accountant"
        SALES = "Sales", "Sales"
        PURCHASE = "Purchase", "Purchase"
        VIEWER = "Viewer", "Viewer"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="memberships",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="company_memberships",
    )
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.VIEWER,
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "company_users"
        ordering = ["company__name", "user__email"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "user"],
                name="uq_company_users_company_user",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "is_active"], name="idx_company_users_user_act"),
            models.Index(fields=["company", "role"], name="idx_company_users_comp_role"),
        ]

    def __str__(self) -> str:
        return f"{self.user} @ {self.company} ({self.role})"
