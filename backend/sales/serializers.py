from decimal import Decimal

from django.db import transaction
from rest_framework import serializers

from accounts.models import Ledger
from items.models import Item
from partners.models import BusinessPartner

from .models import Sale, SaleItem


class SaleItemSerializer(serializers.ModelSerializer):
    item_detail = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = SaleItem
        fields = ["id", "item", "item_detail", "quantity", "unit_price", "line_total"]
        read_only_fields = ["id", "item_detail", "line_total"]

    def get_item_detail(self, obj):
        return {"id": str(obj.item_id), "item_code": obj.item.item_code, "item_name": obj.item.item_name, "unit": obj.item.unit.symbol}


class SaleSerializer(serializers.ModelSerializer):
    items = SaleItemSerializer(source="lines", many=True)
    customer_detail = serializers.SerializerMethodField(read_only=True)
    payment_ledger_detail = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Sale
        fields = ["id", "invoice_number", "customer", "customer_detail", "sale_date", "payment_method", "sales_ledger", "status", "posted_at", "reversed_at",
                  "payment_ledger", "payment_ledger_detail", "items", "subtotal", "total", "notes", "created_at", "updated_at"]
        read_only_fields = ["id", "subtotal", "total", "status", "posted_at", "reversed_at", "created_at", "updated_at"]

    def get_customer_detail(self, obj):
        return {"id": str(obj.customer_id), "partner_code": obj.customer.partner_code, "name": obj.customer.name}

    def get_payment_ledger_detail(self, obj):
        if not obj.payment_ledger_id:
            return None
        return {"id": str(obj.payment_ledger_id), "ledger_code": obj.payment_ledger.ledger_code,
                "ledger_name": obj.payment_ledger.ledger_name}

    def validate_invoice_number(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Invoice number is required.")
        company = self.context["company"]
        qs = Sale.objects.filter(company=company, invoice_number__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("This invoice number is already in use.")
        return value

    def validate(self, attrs):
        company = self.context["company"]
        customer = attrs.get("customer", self.instance.customer if self.instance else None)
        method = attrs.get("payment_method", self.instance.payment_method if self.instance else None)
        ledger = attrs.get("payment_ledger", self.instance.payment_ledger if self.instance else None)
        items_data = attrs.get("lines", None)
        errors = {}
        revenue = attrs.get("sales_ledger", getattr(self.instance, "sales_ledger", None))
        if revenue and (revenue.company_id != company.id or not revenue.is_active or not revenue.account_group.is_active or revenue.account_group.group_type != "Income"):
            errors["sales_ledger"] = ["Select an active income ledger in this company."]
        if customer and (customer.company_id != company.id or not customer.is_active or customer.partner_type not in (BusinessPartner.PartnerType.CUSTOMER, BusinessPartner.PartnerType.BOTH)):
            errors["customer"] = ["Select an active customer from this company."]
        if method in (Sale.PaymentMethod.CASH, Sale.PaymentMethod.BANK):
            if not ledger:
                errors["payment_ledger"] = ["Select a cash or bank ledger for this payment method."]
            elif ledger.company_id != company.id or not ledger.is_active or ledger.account_group.group_type != "Asset":
                errors["payment_ledger"] = ["Select an active Asset ledger from this company."]
        elif method == Sale.PaymentMethod.CREDIT and ledger:
            errors["payment_ledger"] = ["Credit sales must not select a payment ledger."]
        if items_data is not None:
            if not items_data:
                errors["items"] = ["Add at least one item to the sale."]
            for index, line in enumerate(items_data):
                item = line["item"]
                if item.company_id != company.id or not item.is_active:
                    errors.setdefault("items", []).append(f"Line {index + 1}: select an active item from this company.")
        elif not self.instance:
            errors["items"] = ["Add at least one item to the sale."]
        if errors:
            raise serializers.ValidationError(errors)
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        lines = validated_data.pop("lines")
        sale = Sale.objects.create(company=self.context["company"], **validated_data)
        self._replace_lines(sale, lines)
        return sale

    @transaction.atomic
    def update(self, instance, validated_data):
        lines = validated_data.pop("lines", None)
        for key, value in validated_data.items():
            setattr(instance, key, value)
        instance.save()
        if lines is not None:
            instance.lines.all().delete()
            for line in lines:
                SaleItem.objects.create(sale=instance, **line)
        instance.recalculate_totals(save=True)
        return instance

    @staticmethod
    def _replace_lines(sale, lines):
        for line in lines:
            SaleItem.objects.create(sale=sale, **line)
        sale.recalculate_totals(save=True)
