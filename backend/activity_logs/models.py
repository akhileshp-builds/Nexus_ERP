"""ActivityLog model for backend-generated audit trail."""

import uuid
from django.conf import settings
from django.db import models

from companies.models import Company


class ActivityLog(models.Model):
    """Read-only audit log of user and system actions within a company."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        Company,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="activity_logs",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="activity_logs",
    )
    action = models.CharField(max_length=100)
    module = models.CharField(max_length=100)
    description = models.TextField(blank=True, default="")
    entity_type = models.CharField(max_length=100, blank=True, default="")
    entity_id = models.UUIDField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "activity_logs"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["company", "created_at"], name="idx_actlog_comp_created"),
            models.Index(fields=["company", "module"], name="idx_actlog_comp_module"),
            models.Index(fields=["user", "created_at"], name="idx_actlog_user_created"),
        ]

    def __str__(self) -> str:
        return f"[{self.module}] {self.action} ({self.created_at})"
