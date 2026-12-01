"""Business services for Company, CompanyUser memberships, and Supabase Storage."""

import logging
import os
import uuid
from typing import Optional
from urllib.parse import quote

import requests
from django.conf import settings
from django.db import transaction
from PIL import Image, UnidentifiedImageError
from rest_framework.exceptions import PermissionDenied, ValidationError

from activity_logs.services import log_activity

from .models import Company, CompanyUser

logger = logging.getLogger(__name__)

MAX_LOGO_SIZE_BYTES = 2 * 1024 * 1024  # 2 MB
ALLOWED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
ALLOWED_CONTENT_TYPES = {
    "image/png",
    "image/jpeg",
    "image/webp",
}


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


def _extract_supabase_object_path(logo_url: str, bucket: str) -> Optional[str]:
    marker = f"/storage/v1/object/public/{bucket}/"
    if marker in logo_url:
        return logo_url.split(marker, 1)[1]
    return None


def _delete_supabase_object(supabase_url: str, service_key: str, bucket: str, object_path: str) -> None:
    delete_url = f"{supabase_url}/storage/v1/object/{bucket}/{quote(object_path, safe='/')}"
    try:
        requests.delete(
            delete_url,
            headers={
                "Authorization": f"Bearer {service_key}",
                "apikey": service_key,
            },
            timeout=10,
        )
    except requests.RequestException:
        logger.warning("Failed to remove previous Supabase logo object: %s", object_path)


def validate_logo_file(file_obj) -> str:
    """Validate uploaded image type, size, and integrity; return lowercase extension."""
    if file_obj is None:
        raise ValidationError({"logo": ["No logo file was provided."]})

    if file_obj.size > MAX_LOGO_SIZE_BYTES:
        raise ValidationError({"logo": ["Logo file size must not exceed 2 MB."]})

    _, ext = os.path.splitext(file_obj.name or "")
    ext = ext.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError({"logo": ["Allowed image formats are PNG, JPG, JPEG, and WEBP."]})

    content_type = getattr(file_obj, "content_type", "")
    if content_type and content_type.lower() not in ALLOWED_CONTENT_TYPES:
        raise ValidationError({"logo": ["Invalid image content type."]})

    try:
        file_obj.seek(0)
        with Image.open(file_obj) as img:
            img.verify()
        file_obj.seek(0)
    except (UnidentifiedImageError, OSError) as exc:
        raise ValidationError({"logo": ["Uploaded file is not a valid image."]}) from exc

    return ext


def upload_company_logo(*, company: Company, user, file_obj, ip_address: Optional[str] = None) -> Company:
    """Validate and upload a company logo to Supabase Storage, removing any prior logo."""
    ext = validate_logo_file(file_obj)

    supabase_url = getattr(settings, "SUPABASE_URL", "").rstrip("/")
    service_key = getattr(settings, "SUPABASE_SERVICE_ROLE_KEY", "")
    bucket = getattr(settings, "SUPABASE_STORAGE_BUCKET", "nexus-erp")

    if not supabase_url or not service_key:
        raise ValidationError(
            {"detail": ["Supabase Storage is not configured on the backend."]}
        )

    object_path = f"companies/{company.id}/logo-{uuid.uuid4().hex}{ext}"
    upload_url = f"{supabase_url}/storage/v1/object/{bucket}/{quote(object_path, safe='/')}"
    content_type = getattr(file_obj, "content_type", None) or "application/octet-stream"

    try:
        response = requests.post(
            upload_url,
            headers={
                "Authorization": f"Bearer {service_key}",
                "apikey": service_key,
                "Content-Type": content_type,
                "x-upsert": "true",
            },
            data=file_obj.read(),
            timeout=15,
        )
    except requests.RequestException as exc:
        logger.exception("Supabase Storage upload request failed")
        raise ValidationError({"detail": ["Failed to reach Supabase Storage."]}) from exc

    if response.status_code not in (200, 201):
        logger.error("Supabase Storage upload failed (%s): %s", response.status_code, response.text)
        raise ValidationError({"detail": ["Supabase Storage rejected the logo upload."]})

    old_logo_url = company.logo_url
    new_logo_url = f"{supabase_url}/storage/v1/object/public/{bucket}/{object_path}"

    company.logo_url = new_logo_url
    company.save(update_fields=["logo_url", "updated_at"])

    if old_logo_url:
        old_path = _extract_supabase_object_path(old_logo_url, bucket)
        if old_path and old_path != object_path:
            _delete_supabase_object(supabase_url, service_key, bucket, old_path)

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
    return company
