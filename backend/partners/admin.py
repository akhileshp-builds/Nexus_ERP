from django.contrib import admin

from .models import BusinessPartner


@admin.register(BusinessPartner)
class BusinessPartnerAdmin(admin.ModelAdmin):
    list_display = ("partner_code", "name", "partner_type", "company", "is_active", "created_at")
    search_fields = ("partner_code", "name", "email", "phone", "city")
    list_filter = ("partner_type", "is_active", "company")
