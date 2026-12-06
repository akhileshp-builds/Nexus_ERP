"""Shared image validation and Supabase Storage upload helpers."""

import logging
import os
from functools import lru_cache
from typing import Optional

import httpx
from django.conf import settings
from PIL import Image, UnidentifiedImageError
from rest_framework.exceptions import ValidationError
from storage3.exceptions import StorageApiError
from supabase import Client, create_client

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


def _get_supabase_config() -> tuple[str, str, str]:
    supabase_url = getattr(settings, "SUPABASE_URL", "").rstrip("/")
    service_key = (
        getattr(settings, "SUPABASE_SERVICE_ROLE_KEY", "")
        or getattr(settings, "SUPABASE_SECRET_KEY", "")
    )
    bucket = getattr(settings, "SUPABASE_STORAGE_BUCKET", "") or "company-logos"
    if not supabase_url or not service_key:
        raise ValidationError(
            {"detail": ["Supabase Storage is not configured on the backend."]}
        )
    return supabase_url, service_key, bucket


@lru_cache(maxsize=4)
def _cached_supabase_client(supabase_url: str, service_key: str) -> Client:
    return create_client(supabase_url, service_key)


def get_supabase_client() -> tuple[Client, str, str]:
    """Return a cached Supabase client along with base URL and configured bucket name."""
    supabase_url, service_key, bucket = _get_supabase_config()
    try:
        client = _cached_supabase_client(supabase_url, service_key)
    except Exception as exc:
        logger.exception("Failed to initialize Supabase client")
        raise ValidationError(
            {"detail": ["Invalid Supabase Storage configuration or credentials."]}
        ) from exc
    return client, supabase_url, bucket


def _map_storage_api_error(exc: StorageApiError, bucket: str) -> ValidationError:
    status_code = getattr(exc, "status", None) or getattr(exc, "statusCode", None)
    message = str(exc).lower()
    if status_code in (401, 403) or "unauthorized" in message or "invalid jwt" in message:
        return ValidationError(
            {"detail": ["Supabase Storage authentication failed. Check backend credentials."]}
        )
    if status_code == 404 or "bucket" in message and "not found" in message:
        return ValidationError(
            {"detail": [f"Supabase Storage bucket '{bucket}' was not found."]}
        )
    return ValidationError({"detail": ["Supabase Storage rejected the image upload."]})


def extract_supabase_object_path(public_url: str, bucket: str) -> Optional[str]:
    marker = f"/storage/v1/object/public/{bucket}/"
    if public_url and marker in public_url:
        return public_url.split(marker, 1)[1]
    return None


@lru_cache(maxsize=8)
def _is_bucket_public(supabase_url: str, service_key: str, bucket: str) -> bool:
    try:
        client = _cached_supabase_client(supabase_url, service_key)
        bucket_info = client.storage.get_bucket(bucket)
        is_public = getattr(bucket_info, "public", None)
        if isinstance(is_public, bool):
            return is_public
    except Exception:
        logger.debug("Could not inspect public status for bucket %s", bucket)
    return True


def resolve_supabase_object_url(stored_url: str, *, expires_in: int = 3600) -> str:
    """Return a browser-loadable URL (signed URL for private buckets, public URL otherwise)."""
    if not stored_url:
        return ""
    try:
        supabase_url, service_key, bucket = _get_supabase_config()
    except ValidationError:
        return stored_url

    object_path = extract_supabase_object_path(stored_url, bucket)
    if not object_path:
        return stored_url

    if _is_bucket_public(supabase_url, service_key, bucket):
        return stored_url

    try:
        client = _cached_supabase_client(supabase_url, service_key)
        signed = client.storage.from_(bucket).create_signed_url(object_path, expires_in)
        if isinstance(signed, dict):
            return signed.get("signedURL") or signed.get("signedUrl") or stored_url
    except Exception:
        logger.warning("Failed to create signed URL for %s", object_path)
    return stored_url


def delete_supabase_object(object_path: str) -> None:
    if not object_path:
        return
    try:
        client, _, bucket = get_supabase_client()
        client.storage.from_(bucket).remove([object_path])
    except Exception:
        logger.warning("Failed to remove Supabase storage object: %s", object_path)


def upload_image_to_supabase(*, file_obj, object_path: str) -> str:
    """Upload validated image bytes to Supabase Storage and return its public URL."""
    client, supabase_url, bucket = get_supabase_client()
    content_type = getattr(file_obj, "content_type", None) or "application/octet-stream"

    try:
        file_obj.seek(0)
        file_bytes = file_obj.read()
        client.storage.from_(bucket).upload(
            path=object_path,
            file=file_bytes,
            file_options={
                "content-type": content_type,
                "upsert": "true",
            },
        )
    except StorageApiError as exc:
        logger.error("Supabase Storage API error (%s): %s", getattr(exc, "status", None), exc)
        raise _map_storage_api_error(exc, bucket) from exc
    except (httpx.RequestError, OSError) as exc:
        logger.exception("Supabase Storage network request failed")
        raise ValidationError({"detail": ["Failed to reach Supabase Storage."]}) from exc
    except ValidationError:
        raise
    except Exception as exc:
        logger.exception("Unexpected Supabase Storage upload failure")
        raise ValidationError({"detail": ["Supabase Storage rejected the image upload."]}) from exc

    return f"{supabase_url}/storage/v1/object/public/{bucket}/{object_path}"
