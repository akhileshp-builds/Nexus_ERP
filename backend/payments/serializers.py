from decimal import Decimal

from rest_framework import serializers

from accounts.models import Ledger
from accounting.models import JournalEntry
from partners.models import BusinessPartner
from purchases.models import Purchase

from .models import Payment, PaymentAllocation


class PaymentAllocationSerializer(serializers.ModelSerializer):
    purchase = serializers.PrimaryKeyRelatedField(queryset=Purchase.objects.all())
    purchase_detail = serializers.SerializerMethodField()

    class Meta:
        model = PaymentAllocation
        fields = ["id", "purchase", "purchase_detail", "amount"]
        read_only_fields = ["id", "purchase_detail"]

    def get_purchase_detail(self, obj):
        return {
            "id": str(obj.purchase_id),
            "invoice_number": obj.purchase.invoice_number,
            "purchase_date": obj.purchase.purchase_date,
            "total": obj.purchase.total,
        }


class PaymentSerializer(serializers.ModelSerializer):
    company_id = serializers.UUIDField(source="company.id", read_only=True)
    supplier = serializers.PrimaryKeyRelatedField(queryset=BusinessPartner.objects.all())
    supplier_detail = serializers.SerializerMethodField()
    payment_ledger = serializers.PrimaryKeyRelatedField(queryset=Ledger.objects.all())
    payment_ledger_detail = serializers.SerializerMethodField()
    allocations = PaymentAllocationSerializer(many=True, required=False)
    allocated_amount = serializers.SerializerMethodField()
    unallocated_amount = serializers.SerializerMethodField()
    journal_entry_detail = serializers.SerializerMethodField()

    class Meta:
        model = Payment
        fields = ["id", "company_id", "supplier", "supplier_detail", "payment_date",
                  "payment_method", "payment_ledger", "payment_ledger_detail", "reference_number",
                  "amount", "allocated_amount", "unallocated_amount", "allocations", "notes",
                  "status", "posted_at", "reversed_at", "journal_entry_detail",
                  "created_at", "updated_at"]
        read_only_fields = ["id", "company_id", "allocated_amount", "unallocated_amount",
                            "status", "posted_at", "reversed_at", "journal_entry_detail",
                            "created_at", "updated_at"]

    def get_supplier_detail(self, obj):
        return {"id": str(obj.supplier_id), "partner_code": obj.supplier.partner_code,
                "name": obj.supplier.name}

    def get_payment_ledger_detail(self, obj):
        return {"id": str(obj.payment_ledger_id), "ledger_code": obj.payment_ledger.ledger_code,
                "ledger_name": obj.payment_ledger.ledger_name}

    def get_allocated_amount(self, obj):
        return sum((row.amount for row in obj.allocations.all()), Decimal("0.0000"))

    def get_unallocated_amount(self, obj):
        return obj.amount - self.get_allocated_amount(obj)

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

    def validate_reference_number(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Reference number is required.")
        return cleaned

    def validate(self, attrs):
        company = self.context["company"]
        supplier = attrs.get("supplier", getattr(self.instance, "supplier", None))
        ledger = attrs.get("payment_ledger", getattr(self.instance, "payment_ledger", None))
        reference = attrs.get("reference_number", getattr(self.instance, "reference_number", None))
        allocations = attrs.get("allocations")
        errors = {}

        if supplier and (
            supplier.company_id != company.id
            or not supplier.is_active
            or supplier.partner_type not in (BusinessPartner.PartnerType.SUPPLIER,
                                               BusinessPartner.PartnerType.BOTH)
        ):
            errors["supplier"] = ["Select an active supplier belonging to this company."]
        if ledger and (
            ledger.company_id != company.id or not ledger.is_active
            or not ledger.account_group.is_active
            or ledger.account_group.group_type != "Asset"
        ):
            errors["payment_ledger"] = ["Select an active Asset ledger belonging to this company."]
        if reference:
            qs = Payment.objects.filter(company=company, reference_number__iexact=reference.strip())
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                errors["reference_number"] = ["This reference number already exists in this company."]

        if allocations is not None:
            purchase_ids = [row["purchase"].pk for row in allocations]
            if len(purchase_ids) != len(set(purchase_ids)):
                errors["allocations"] = ["Each purchase invoice can appear only once per payment."]
            for index, row in enumerate(allocations):
                purchase = row["purchase"]
                if purchase.company_id != company.id:
                    errors.setdefault("allocations", []).append(
                        f"Purchase invoice on allocation {index + 1} is outside this company."
                    )
                elif supplier and purchase.supplier_id != supplier.id:
                    errors.setdefault("allocations", []).append(
                        f"Invoice {purchase.invoice_number} belongs to a different supplier."
                    )
                elif purchase.payment_method != Purchase.PaymentMethod.CREDIT:
                    errors.setdefault("allocations", []).append(
                        f"Invoice {purchase.invoice_number} is not a credit purchase."
                    )
                elif purchase.status != Purchase.Status.POSTED:
                    errors.setdefault("allocations", []).append(
                        f"Invoice {purchase.invoice_number} must be posted before it can be paid."
                    )
        if errors:
            raise serializers.ValidationError(errors)
        return attrs
