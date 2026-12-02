from django.contrib import admin

from .models import Item, Unit


@admin.register(Unit)
class UnitAdmin(admin.ModelAdmin):
    list_display = ("unit_name", "symbol", "company", "created_at")
    search_fields = ("unit_name", "symbol")
    list_filter = ("company",)


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = (
        "item_code",
        "item_name",
        "unit",
        "base_price",
        "company",
        "is_active",
        "created_at",
    )
    search_fields = ("item_code", "item_name")
    list_filter = ("company", "unit", "is_active")
