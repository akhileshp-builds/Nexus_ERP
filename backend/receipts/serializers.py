from rest_framework import serializers

from .models import Receipt, ReceiptAllocation


class AllocationSerializer(serializers.ModelSerializer):
    invoice_number = serializers.CharField(source="sale.invoice_number", read_only=True)

    class Meta:
        model = ReceiptAllocation
        fields = ["id", "sale", "invoice_number", "amount"]
        read_only_fields = ["id"]


class ReceiptSerializer(serializers.ModelSerializer):
    allocations = AllocationSerializer(many=True, required=False)
    customer_name = serializers.CharField(source="customer.name", read_only=True)
    ledger_name = serializers.CharField(source="ledger.ledger_name", read_only=True)

    class Meta:
        model = Receipt
        fields = ["id", "reference_number", "receipt_date", "customer", "customer_name", "ledger", "ledger_name",
                  "method", "amount", "status", "allocations", "notes", "posted_at", "reversed_at"]
        read_only_fields = ["id", "status", "posted_at", "reversed_at"]

    def validate(self, attrs):
        from accounts.models import AccountGroup
        from partners.models import BusinessPartner

        company = self.context["company"]
        customer = attrs.get("customer", getattr(self.instance, "customer", None))
        ledger = attrs.get("ledger", getattr(self.instance, "ledger", None))
        if customer and (customer.company_id != company.id or not customer.is_active or customer.partner_type not in (BusinessPartner.PartnerType.CUSTOMER, BusinessPartner.PartnerType.BOTH)):
            raise serializers.ValidationError({"customer": "Select an active customer in this company."})
        if ledger and (ledger.company_id != company.id or not ledger.is_active or not ledger.account_group.is_active or ledger.account_group.group_type != AccountGroup.GroupType.ASSET):
            raise serializers.ValidationError({"ledger": "Select an active asset ledger in this company."})
        return attrs
