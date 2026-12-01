from django.contrib import admin

from .models import Company, CompanyUser


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "currency_code", "fiscal_year_start_month", "is_active", "created_at")
    search_fields = ("name", "legal_name", "tax_number", "email")
    list_filter = ("is_active", "currency_code")


@admin.register(CompanyUser)
class CompanyUserAdmin(admin.ModelAdmin):
    list_display = ("company", "user", "role", "is_active", "created_at")
    search_fields = ("company__name", "user__email", "user__username")
    list_filter = ("role", "is_active")
