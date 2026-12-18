from django.contrib import admin

from .models import Sale, SaleItem


class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 0


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ("invoice_number", "customer", "sale_date", "payment_method", "total")
    list_filter = ("payment_method", "sale_date")
    search_fields = ("invoice_number", "customer__name")
    inlines = (SaleItemInline,)
