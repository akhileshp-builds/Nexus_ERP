from decimal import Decimal
from rest_framework import serializers

from .models import BusinessPartner


class BusinessPartnerSerializer(serializers.ModelSerializer):
    company_id = serializers.UUIDField(source="company.id", read_only=True)

    class Meta:
        model = BusinessPartner
        fields = [
            "id",
            "company_id",
            "partner_code",
            "name",
            "partner_type",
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
        read_only_fields = ["id", "company_id", "created_at", "updated_at"]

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
