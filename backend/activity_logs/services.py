"""Reusable backend activity logging service."""

import logging
import uuid
from typing import Optional

from .models import ActivityLog

logger = logging.getLogger(__name__)


def get_client_ip(request) -> Optional[str]:
    """Extract client IP address from request headers safely."""
    if request is None:
        return None
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_activity(
    *,
    user=None,
    company=None,
    action: str,
    module: str,
    description: str = "",
    entity_type: str = "",
    entity_id: Optional[uuid.UUID] = None,
    ip_address: Optional[str] = None,
) -> Optional[ActivityLog]:
    """Record an audit log entry without letting logging failures break business flows."""
    try:
        resolved_user = user if (user is not None and getattr(user, "is_authenticated", True)) else None
        return ActivityLog.objects.create(
            user=resolved_user,
            company=company,
            action=action,
            module=module,
            description=description,
            entity_type=entity_type,
            entity_id=entity_id,
            ip_address=ip_address,
        )
    except Exception:
        logger.exception("Failed to write ActivityLog for action=%s module=%s", action, module)
        return None
