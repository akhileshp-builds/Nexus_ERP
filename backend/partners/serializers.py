from decimal import Decimal
from rest_framework import serializers

from accounts.models import AccountGroup, Ledger

from .models import BusinessPartner


class BusinessPartnerSerializer(serializers.ModelSerializer):
    company_id = serializers.UUIDField(source="company.id", read_only=True)
    supplier_ledger = serializers.PrimaryKeyRelatedField(
        queryset=Ledger.objects.all(), required=False, allow_null=True
    )
    supplier_ledger_detail = serializers.SerializerMethodField()
    customer_ledger = serializers.PrimaryKeyRelatedField(queryset=Ledger.objects.all(), required=False, allow_null=True)

    class Meta:
        model = BusinessPartner
        fields = [
            "id",
            "company_id",
            "partner_code",
            "name",
            "partner_type",
            "supplier_ledger",
            "supplier_ledger_detail",
            "customer_ledger",
            "email",
            "phone",
            "address",
            "city",
            "state",
            "country",
            "pincode",
            "opening_balance",
            "balance_type",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "company_id", "supplier_ledger_detail", "created_at", "updated_at"]

    def get_supplier_ledger_detail(self, obj):
        if not obj.supplier_ledger_id:
            return None
        return {"id": str(obj.supplier_ledger_id), "ledger_code": obj.supplier_ledger.ledger_code,
                "ledger_name": obj.supplier_ledger.ledger_name}

    def validate_name(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Partner name is required.")
        return cleaned

    def validate_partner_code(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Partner code is required.")
        return cleaned

    def validate_opening_balance(self, value: Decimal) -> Decimal:
        if value < Decimal("0.0000"):
            raise serializers.ValidationError("Opening balance cannot be negative.")
        return value

    def validate(self, attrs):
        company = self.context["company"]
        partner_code = attrs.get(
            "partner_code",
            self.instance.partner_code if self.instance else None,
        )
        if partner_code:
            qs = BusinessPartner.objects.filter(
                company=company,
                partner_code__iexact=partner_code,
            )
            if self.instance:
                qs = qs.exclude(id=self.instance.id)
            if qs.exists():
                raise serializers.ValidationError(
                    {"partner_code": ["A partner with this code already exists in this company."]}
                )

        partner_type = attrs.get(
            "partner_type",
            self.instance.partner_type if self.instance else None,
        )
        customer_ledger = attrs.get("customer_ledger", self.instance.customer_ledger if self.instance else None)
        if customer_ledger:
            if (partner_type not in (BusinessPartner.PartnerType.CUSTOMER, BusinessPartner.PartnerType.BOTH)
                    or customer_ledger.company_id != company.id or not customer_ledger.is_active
                    or not customer_ledger.account_group.is_active
                    or customer_ledger.account_group.group_type != AccountGroup.GroupType.ASSET):
                raise serializers.ValidationError({"customer_ledger": ["Select an active asset ledger for a customer in this company."]})
        if self.instance and customer_ledger != self.instance.customer_ledger:
            from accounting.models import JournalLine
            if JournalLine.objects.filter(partner=self.instance).exists():
                raise serializers.ValidationError({"customer_ledger": ["Cannot change a posted partner ledger."]})
        supplier_ledger = attrs.get(
            "supplier_ledger", self.instance.supplier_ledger if self.instance else None
        )
        if supplier_ledger:
            if partner_type not in (BusinessPartner.PartnerType.SUPPLIER, BusinessPartner.PartnerType.BOTH):
                raise serializers.ValidationError(
                    {"supplier_ledger": ["A supplier ledger can only be assigned to a supplier."]}
                )
            if (supplier_ledger.company_id != company.id or not supplier_ledger.is_active
                    or not supplier_ledger.account_group.is_active):
                raise serializers.ValidationError(
                    {"supplier_ledger": ["Select an active ledger belonging to this company."]}
                )
            if supplier_ledger.account_group.group_type != AccountGroup.GroupType.LIABILITY:
                raise serializers.ValidationError(
                    {"supplier_ledger": ["Supplier ledger must belong to a Liability account group."]}
                )
        if self.instance and supplier_ledger != self.instance.supplier_ledger:
            from accounting.models import JournalLine

            if JournalLine.objects.filter(partner=self.instance).exists():
                raise serializers.ValidationError(
                    {"supplier_ledger": ["Cannot change the supplier ledger after posting journal entries."]}
                )
        if partner_type == BusinessPartner.PartnerType.CUSTOMER:
            requested_balance_type = attrs.get("balance_type")
            if (
                requested_balance_type is not None
                and requested_balance_type != BusinessPartner.BalanceType.DEBIT
            ):
                raise serializers.ValidationError(
                    {"balance_type": ["Customer balance type must be DEBIT (Dr)."]}
                )
            attrs["balance_type"] = BusinessPartner.BalanceType.DEBIT
        elif partner_type == BusinessPartner.PartnerType.SUPPLIER:
            requested_balance_type = attrs.get("balance_type")
            if (
                requested_balance_type is not None
                and requested_balance_type != BusinessPartner.BalanceType.CREDIT
            ):
                raise serializers.ValidationError(
                    {"balance_type": ["Supplier balance type must be CREDIT (Cr)."]}
                )
            attrs["balance_type"] = BusinessPartner.BalanceType.CREDIT

        return attrs
