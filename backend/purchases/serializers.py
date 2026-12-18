from decimal import Decimal

from django.db import transaction
from django.db.models import Sum
from rest_framework import serializers

from accounts.models import Ledger
from items.models import Item
from partners.models import BusinessPartner

from .models import Purchase, PurchaseItem
from accounting.models import JournalEntry


class PurchaseItemSerializer(serializers.ModelSerializer):
    item = serializers.PrimaryKeyRelatedField(queryset=Item.objects.all())
    item_detail = serializers.SerializerMethodField()

    class Meta:
        model = PurchaseItem
        fields = ["id", "item", "item_detail", "quantity", "unit_price", "line_total"]
        read_only_fields = ["id", "item_detail", "line_total"]

    def get_item_detail(self, obj):
        return {"id": str(obj.item_id), "item_code": obj.item.item_code,
                "item_name": obj.item.item_name, "unit": obj.item.unit.symbol}


class PurchaseSerializer(serializers.ModelSerializer):
    company_id = serializers.UUIDField(source="company.id", read_only=True)
    supplier = serializers.PrimaryKeyRelatedField(queryset=BusinessPartner.objects.all())
    supplier_detail = serializers.SerializerMethodField()
    payment_ledger = serializers.PrimaryKeyRelatedField(
        queryset=Ledger.objects.all(), required=False, allow_null=True
    )
    payment_ledger_detail = serializers.SerializerMethodField()
    purchase_ledger = serializers.PrimaryKeyRelatedField(
        queryset=Ledger.objects.all(), required=False, allow_null=True
    )
    purchase_ledger_detail = serializers.SerializerMethodField()
    journal_entry_detail = serializers.SerializerMethodField()
    lines = PurchaseItemSerializer(many=True)

    class Meta:
        model = Purchase
        fields = ["id", "company_id", "supplier", "supplier_detail", "invoice_number",
                  "purchase_date", "payment_method", "payment_ledger", "payment_ledger_detail",
                  "purchase_ledger", "purchase_ledger_detail", "lines", "subtotal", "total",
                  "status", "posted_at", "reversed_at", "journal_entry_detail", "notes",
                  "created_at", "updated_at"]
        read_only_fields = ["id", "company_id", "subtotal", "total", "status", "posted_at",
                            "reversed_at", "journal_entry_detail", "created_at", "updated_at"]

    def get_supplier_detail(self, obj):
        return {"id": str(obj.supplier_id), "partner_code": obj.supplier.partner_code,
                "name": obj.supplier.name}

    def get_payment_ledger_detail(self, obj):
        if not obj.payment_ledger_id:
            return None
        return {"id": str(obj.payment_ledger_id), "ledger_code": obj.payment_ledger.ledger_code,
                "ledger_name": obj.payment_ledger.ledger_name}

    def get_purchase_ledger_detail(self, obj):
        if not obj.purchase_ledger_id:
            return None
        return {"id": str(obj.purchase_ledger_id), "ledger_code": obj.purchase_ledger.ledger_code,
                "ledger_name": obj.purchase_ledger.ledger_name}

    def get_journal_entry_detail(self, obj):
        try:
            entry = obj.journal_entry
        except JournalEntry.DoesNotExist:
            return None
        try:
            reversal = entry.reversal_entry
        except JournalEntry.DoesNotExist:
            reversal = None
        return {"id": str(entry.id), "entry_number": entry.entry_number,
                "entry_type": entry.entry_type,
                "reversal_entry_number": reversal.entry_number if reversal else None}

    def validate(self, attrs):
        company = self.context["company"]
        supplier = attrs.get("supplier", getattr(self.instance, "supplier", None))
        method = attrs.get("payment_method", getattr(self.instance, "payment_method", None))
        ledger = attrs.get("payment_ledger", getattr(self.instance, "payment_ledger", None))
        purchase_ledger = attrs.get("purchase_ledger", getattr(self.instance, "purchase_ledger", None))
        invoice_number = attrs.get("invoice_number", getattr(self.instance, "invoice_number", None))
        lines = attrs.get("lines")
        errors = {}
        if supplier and (supplier.company_id != company.id or not supplier.is_active or supplier.partner_type not in
                         (BusinessPartner.PartnerType.SUPPLIER, BusinessPartner.PartnerType.BOTH)):
            errors["supplier"] = ["Select a supplier belonging to this company."]
        if method in (Purchase.PaymentMethod.CASH, Purchase.PaymentMethod.BANK):
            if not ledger:
                errors["payment_ledger"] = ["A cash or bank ledger is required for this payment method."]
            elif (ledger.company_id != company.id or not ledger.is_active or not ledger.account_group.is_active
                  or ledger.account_group.group_type != "Asset"):
                errors["payment_ledger"] = ["Select an active Asset ledger belonging to this company."]
        elif method == Purchase.PaymentMethod.CREDIT and ledger:
            errors["payment_ledger"] = ["Credit purchases cannot have a payment ledger."]
        if purchase_ledger and (
            purchase_ledger.company_id != company.id or not purchase_ledger.is_active
            or not purchase_ledger.account_group.is_active
            or purchase_ledger.account_group.group_type != "Expense"
        ):
            errors["purchase_ledger"] = ["Select an active Expense ledger belonging to this company."]
        if invoice_number:
            qs = Purchase.objects.filter(company=company, invoice_number__iexact=invoice_number.strip())
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                errors["invoice_number"] = ["This invoice number already exists in this company."]
        if lines is not None:
            if not lines:
                errors["lines"] = ["Add at least one purchase item."]
            for index, line in enumerate(lines):
                if line["item"].company_id != company.id or not line["item"].is_active:
                    errors.setdefault("lines", []).append(f"Item on line {index + 1} is outside this company.")
        if self.instance:
            allocated = self.instance.payment_allocations.aggregate(total=Sum("amount"))["total"] or Decimal("0.0000")
            updated_total = (
                sum(
                    ((line["quantity"] * line["unit_price"]).quantize(Decimal("0.0001"))
                     for line in lines),
                    Decimal("0.0000"),
                )
                if lines is not None else self.instance.total
            )
            if allocated and supplier and supplier.id != self.instance.supplier_id:
                errors["supplier"] = ["Supplier cannot change after payments have been allocated to this purchase."]
            if allocated and (method != Purchase.PaymentMethod.CREDIT or updated_total < allocated):
                errors["lines"] = ["Purchase total and payment method must preserve its allocated payment balance."]
        if errors:
            raise serializers.ValidationError(errors)
        if method == Purchase.PaymentMethod.CREDIT:
            attrs["payment_ledger"] = None
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        lines_data = validated_data.pop("lines")
        purchase = Purchase.objects.create(company=self.context["company"], **validated_data)
        PurchaseItem.objects.bulk_create([
            PurchaseItem(
                purchase=purchase, **line,
                line_total=(line["quantity"] * line["unit_price"]).quantize(Decimal("0.0001")),
            ) for line in lines_data
        ])
        purchase.recalculate_totals(save=True)
        return purchase

    @transaction.atomic
    def update(self, instance, validated_data):
        instance = Purchase.objects.select_for_update().get(
            pk=instance.pk, company=self.context["company"]
        )
        if instance.status != Purchase.Status.DRAFT:
            raise serializers.ValidationError({"detail": ["Only draft purchases can be edited."]})
        lines_data = validated_data.pop("lines", None)
        for key, value in validated_data.items():
            setattr(instance, key, value)
        instance.save()
        if lines_data is not None:
            instance.lines.all().delete()
            PurchaseItem.objects.bulk_create([
                PurchaseItem(
                    purchase=instance, **line,
                    line_total=(line["quantity"] * line["unit_price"]).quantize(Decimal("0.0001")),
                ) for line in lines_data
            ])
            instance.recalculate_totals(save=True)
        return instance
