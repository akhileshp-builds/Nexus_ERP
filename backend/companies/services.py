"""Business services for Company, CompanyUser memberships, and Supabase Storage."""

import logging
import uuid
from typing import Optional

from django.conf import settings
from django.db import transaction
from rest_framework.exceptions import PermissionDenied, ValidationError

from activity_logs.services import log_activity
from common.storage import (
    delete_supabase_object,
    extract_supabase_object_path,
    upload_image_to_supabase,
    validate_image_file,
)

from .models import Company, CompanyUser

logger = logging.getLogger(__name__)


def resolve_active_company_and_membership(
    user,
    requested_company_id: Optional[str] = None,
) -> tuple[Company, CompanyUser]:
    """Resolve and validate the user's active CompanyUser membership."""
    if not user or not user.is_authenticated or not user.is_active:
        raise PermissionDenied("Inactive or unauthenticated user.")

    memberships = (
        CompanyUser.objects.select_related("company")
        .filter(user=user, is_active=True, company__is_active=True)
        .order_by("created_at")
    )

    if requested_company_id:
        try:
            company_uuid = uuid.UUID(str(requested_company_id))
        except ValueError as exc:
            raise PermissionDenied("Invalid X-Company-ID header.") from exc

        membership = memberships.filter(company_id=company_uuid).first()
        if membership is None:
            raise PermissionDenied("You do not have active membership in the requested company.")
        return membership.company, membership

    membership = memberships.first()
    if membership is None:
        raise PermissionDenied("User does not belong to any active company.")
    return membership.company, membership


@transaction.atomic
def create_company_with_admin(*, user, validated_data: dict, ip_address: Optional[str] = None) -> Company:
    """Create a new company and assign the creating user as Admin."""
    company = Company.objects.create(**validated_data)
    CompanyUser.objects.create(
        company=company,
        user=user,
        role=CompanyUser.Role.ADMIN,
        is_active=True,
    )
    log_activity(
        user=user,
        company=company,
        action="COMPANY_CREATED",
        module="companies",
        description=f"Created company '{company.name}'",
        entity_type="Company",
        entity_id=company.id,
        ip_address=ip_address,
    )
    return company


def validate_logo_file(file_obj) -> str:
    """Validate uploaded logo image type, size, and integrity; return lowercase extension."""
    return validate_image_file(file_obj, field_name="logo")


def upload_company_logo(*, company: Company, user, file_obj, ip_address: Optional[str] = None) -> Company:
    """Validate and upload a company logo to Supabase Storage, removing any prior logo."""
    ext = validate_logo_file(file_obj)
    bucket = getattr(settings, "SUPABASE_STORAGE_BUCKET", "") or "company-logos"
    object_path = f"companies/{company.id}/logo/{uuid.uuid4().hex}{ext}"

    new_logo_url = upload_image_to_supabase(file_obj=file_obj, object_path=object_path)
    old_logo_url = company.logo_url

    try:
        with transaction.atomic():
            company.logo_url = new_logo_url
            company.save(update_fields=["logo_url", "updated_at"])
            log_activity(
                user=user,
                company=company,
                action="COMPANY_LOGO_UPDATED",
                module="companies",
                description=f"Updated logo for company '{company.name}'",
                entity_type="Company",
                entity_id=company.id,
                ip_address=ip_address,
            )
    except Exception:
        # Compensate for the already-completed external storage upload if DB save fails
        delete_supabase_object(object_path)
        raise

    if old_logo_url:
        old_path = extract_supabase_object_path(old_logo_url, bucket)
        if old_path and old_path != object_path:
            delete_supabase_object(old_path)

    return company
