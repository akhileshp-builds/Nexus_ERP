"""Business services for Item Master, including Supabase Storage image upload."""

import uuid
from typing import Optional

from django.conf import settings

from activity_logs.services import log_activity
from common.storage import (
    delete_supabase_object,
    extract_supabase_object_path,
    upload_image_to_supabase,
    validate_image_file,
)

from .models import Item


def upload_item_image(
    *,
    item: Item,
    user,
    file_obj,
    ip_address: Optional[str] = None,
) -> Item:
    """Validate and upload an item image to Supabase Storage, removing any prior image."""
    ext = validate_image_file(file_obj, field_name="image")
    bucket = getattr(settings, "SUPABASE_STORAGE_BUCKET", "nexus-erp")

    object_path = f"items/{item.company_id}/{item.id}-{uuid.uuid4().hex}{ext}"
    new_image_url = upload_image_to_supabase(file_obj=file_obj, object_path=object_path)

    old_image_url = item.image_url
    item.image_url = new_image_url
    item.save(update_fields=["image_url", "updated_at"])

    if old_image_url:
        old_path = extract_supabase_object_path(old_image_url, bucket)
        if old_path and old_path != object_path:
            delete_supabase_object(old_path)

    log_activity(
        user=user,
        company=item.company,
        action="ITEM_IMAGE_UPDATED",
        module="items",
        description=f"Updated image for item '{item.item_name}' ({item.item_code})",
        entity_type="Item",
        entity_id=item.id,
        ip_address=ip_address,
    )
    return item
