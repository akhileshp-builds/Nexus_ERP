from django.contrib import admin

from .models import AccountGroup


@admin.register(AccountGroup)
class AccountGroupAdmin(admin.ModelAdmin):
    list_display = ("group_code", "group_name", "group_type", "company", "is_active", "created_at")
    search_fields = ("group_code", "group_name")
    list_filter = ("company", "group_type", "is_active")
