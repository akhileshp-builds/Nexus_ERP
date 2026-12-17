from django.contrib import admin

from .models import Purchase, PurchaseItem


class PurchaseItemInline(admin.TabularInline):
    model = PurchaseItem
    extra = 0
    readonly_fields = ("line_total",)


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = ("invoice_number", "supplier", "purchase_date", "payment_method", "total")
    list_filter = ("payment_method", "purchase_date")
    search_fields = ("invoice_number", "supplier__name")
    readonly_fields = ("subtotal", "total", "created_at", "updated_at")
    inlines = (PurchaseItemInline,)


@admin.register(PurchaseItem)
class PurchaseItemAdmin(admin.ModelAdmin):
    list_display = ("purchase", "item", "quantity", "unit_price", "line_total")
    search_fields = ("purchase__invoice_number", "item__item_name")
