from django.contrib import admin

from .models import AccountGroup, Ledger


@admin.register(AccountGroup)
class AccountGroupAdmin(admin.ModelAdmin):
    list_display = ("group_code", "group_name", "group_type", "company", "is_active", "created_at")
    search_fields = ("group_code", "group_name")
    list_filter = ("company", "group_type", "is_active")


@admin.register(Ledger)
class LedgerAdmin(admin.ModelAdmin):
    list_display = (
        "ledger_code",
        "ledger_name",
        "account_group",
        "opening_balance",
        "balance_type",
        "company",
        "is_active",
        "created_at",
    )
    search_fields = ("ledger_code", "ledger_name")
    list_filter = ("company", "account_group", "balance_type", "is_active")
