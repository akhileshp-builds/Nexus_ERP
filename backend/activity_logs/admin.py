from django.contrib import admin

from .models import ActivityLog


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "company", "user", "module", "action", "entity_type", "entity_id")
    search_fields = ("action", "module", "description", "entity_type", "user__email")
    list_filter = ("module", "action", "company")
    readonly_fields = (
        "id",
        "company",
        "user",
        "action",
        "module",
        "description",
        "entity_type",
        "entity_id",
        "ip_address",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
