from rest_framework import serializers

from .models import JournalEntry, JournalLine


class JournalLineSerializer(serializers.ModelSerializer):
    ledger_detail = serializers.SerializerMethodField()
    partner_detail = serializers.SerializerMethodField()

    class Meta:
        model = JournalLine
        fields = ["id", "ledger", "ledger_detail", "partner", "partner_detail",
                  "description", "debit", "credit"]

    def get_ledger_detail(self, obj):
        return {"id": str(obj.ledger_id), "ledger_code": obj.ledger.ledger_code,
                "ledger_name": obj.ledger.ledger_name,
                "account_group": obj.ledger.account_group.group_name}

    def get_partner_detail(self, obj):
        if not obj.partner_id:
            return None
        return {"id": str(obj.partner_id), "partner_code": obj.partner.partner_code,
                "name": obj.partner.name}


class JournalEntrySerializer(serializers.ModelSerializer):
    company_id = serializers.UUIDField(source="company.id", read_only=True)
    lines = JournalLineSerializer(many=True, read_only=True)
    debit_total = serializers.DecimalField(max_digits=18, decimal_places=4, read_only=True)
    credit_total = serializers.DecimalField(max_digits=18, decimal_places=4, read_only=True)
    source_purchase_id = serializers.UUIDField(source="source_purchase.id", read_only=True, allow_null=True)
    source_payment_id = serializers.UUIDField(source="source_payment.id", read_only=True, allow_null=True)
    source_sale_id = serializers.UUIDField(source="source_sale.id", read_only=True, allow_null=True)
    source_receipt_id = serializers.UUIDField(source="source_receipt.id", read_only=True, allow_null=True)
    reversal_of_id = serializers.UUIDField(source="reversal_of.id", read_only=True, allow_null=True)

    class Meta:
        model = JournalEntry
        fields = ["id", "company_id", "entry_number", "entry_date", "description", "entry_type",
                  "source_purchase_id", "source_payment_id", "source_sale_id", "source_receipt_id", "reversal_of_id", "debit_total",
                  "credit_total", "lines", "created_at"]
