"""Shared image validation and Supabase Storage upload helpers."""

import logging
import os
from typing import Optional
from urllib.parse import quote

import requests
from django.conf import settings
from PIL import Image, UnidentifiedImageError
from rest_framework.exceptions import ValidationError

logger = logging.getLogger(__name__)

MAX_IMAGE_SIZE_BYTES = 2 * 1024 * 1024  # 2 MB
ALLOWED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
ALLOWED_CONTENT_TYPES = {
    "image/png",
    "image/jpeg",
    "image/webp",
}


def validate_image_file(file_obj, *, field_name: str = "image") -> str:
    """Validate uploaded image size, extension, content type, and image integrity."""
    if file_obj is None:
        raise ValidationError({field_name: ["No image file was provided."]})

    if file_obj.size > MAX_IMAGE_SIZE_BYTES:
        raise ValidationError({field_name: ["Image file size must not exceed 2 MB."]})

    _, ext = os.path.splitext(file_obj.name or "")
    ext = ext.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError(
            {field_name: ["Allowed image formats are PNG, JPG, JPEG, and WEBP."]}
        )

    content_type = getattr(file_obj, "content_type", "")
    if content_type and content_type.lower() not in ALLOWED_CONTENT_TYPES:
        raise ValidationError({field_name: ["Invalid image content type."]})

    try:
        file_obj.seek(0)
        with Image.open(file_obj) as img:
            img.verify()
        file_obj.seek(0)
    except (UnidentifiedImageError, OSError) as exc:
        raise ValidationError({field_name: ["Uploaded file is not a valid image."]}) from exc

    return ext


def extract_supabase_object_path(public_url: str, bucket: str) -> Optional[str]:
    marker = f"/storage/v1/object/public/{bucket}/"
    if public_url and marker in public_url:
        return public_url.split(marker, 1)[1]
    return None


def delete_supabase_object(object_path: str) -> None:
    supabase_url = getattr(settings, "SUPABASE_URL", "").rstrip("/")
    service_key = getattr(settings, "SUPABASE_SERVICE_ROLE_KEY", "")
    bucket = getattr(settings, "SUPABASE_STORAGE_BUCKET", "nexus-erp")
    if not supabase_url or not service_key or not object_path:
        return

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
        logger.warning("Failed to remove previous Supabase object: %s", object_path)


def upload_image_to_supabase(*, file_obj, object_path: str) -> str:
    """Upload validated image bytes to Supabase Storage and return its public URL."""
    supabase_url = getattr(settings, "SUPABASE_URL", "").rstrip("/")
    service_key = getattr(settings, "SUPABASE_SERVICE_ROLE_KEY", "")
    bucket = getattr(settings, "SUPABASE_STORAGE_BUCKET", "nexus-erp")

    if not supabase_url or not service_key:
        raise ValidationError(
            {"detail": ["Supabase Storage is not configured on the backend."]}
        )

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
        logger.error(
            "Supabase Storage upload failed (%s): %s", response.status_code, response.text
        )
        raise ValidationError({"detail": ["Supabase Storage rejected the image upload."]})

    return f"{supabase_url}/storage/v1/object/public/{bucket}/{object_path}"
