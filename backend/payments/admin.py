from django.contrib import admin

from .models import Payment, PaymentAllocation


class PaymentAllocationInline(admin.TabularInline):
    model = PaymentAllocation
    extra = 0


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("reference_number", "supplier", "payment_date", "payment_method", "amount")
    list_filter = ("payment_method", "payment_date")
    search_fields = ("reference_number", "supplier__name")
    inlines = (PaymentAllocationInline,)


@admin.register(PaymentAllocation)
class PaymentAllocationAdmin(admin.ModelAdmin):
    list_display = ("payment", "purchase", "amount")
    search_fields = ("payment__reference_number", "purchase__invoice_number")
