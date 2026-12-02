from decimal import Decimal
from rest_framework import serializers

from .models import AccountGroup, Ledger


class AccountGroupSerializer(serializers.ModelSerializer):
    """Serializer for creating, updating, and listing company-scoped Account Groups."""

    company_id = serializers.UUIDField(source="company.id", read_only=True)

    class Meta:
        model = AccountGroup
        fields = [
            "id",
            "company_id",
            "group_code",
            "group_name",
            "group_type",
            "description",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "company_id", "created_at", "updated_at"]

    def validate_group_code(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Account group code is required.")
        return cleaned

    def validate_group_name(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Account group name is required.")
        return cleaned

    def validate_description(self, value: str) -> str:
        return value.strip() if value else ""

    def validate(self, attrs):
        company = self.context["company"]
        group_code = attrs.get(
            "group_code",
            self.instance.group_code if self.instance else None,
        )
        group_name = attrs.get(
            "group_name",
            self.instance.group_name if self.instance else None,
        )

        errors = {}

        if group_code:
            code_qs = AccountGroup.objects.filter(
                company=company,
                group_code__iexact=group_code,
            )
            if self.instance:
                code_qs = code_qs.exclude(id=self.instance.id)
            if code_qs.exists():
                errors["group_code"] = [
                    "An account group with this code already exists in this company."
                ]

        if group_name:
            name_qs = AccountGroup.objects.filter(
                company=company,
                group_name__iexact=group_name,
            )
            if self.instance:
                name_qs = name_qs.exclude(id=self.instance.id)
            if name_qs.exists():
                errors["group_name"] = [
                    "An account group with this name already exists in this company."
                ]

        if errors:
            raise serializers.ValidationError(errors)

        return attrs


class LedgerSerializer(serializers.ModelSerializer):
    """Serializer for creating, updating, and listing company-scoped Ledgers."""

    company_id = serializers.UUIDField(source="company.id", read_only=True)
    account_group = serializers.PrimaryKeyRelatedField(queryset=AccountGroup.objects.all())
    account_group_detail = AccountGroupSerializer(source="account_group", read_only=True)

    class Meta:
        model = Ledger
        fields = [
            "id",
            "company_id",
            "account_group",
            "account_group_detail",
            "ledger_code",
            "ledger_name",
            "opening_balance",
            "balance_type",
            "notes",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "company_id",
            "account_group_detail",
            "created_at",
            "updated_at",
        ]

    def validate_ledger_code(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Ledger code is required.")
        return cleaned

    def validate_ledger_name(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Ledger name is required.")
        return cleaned

    def validate_opening_balance(self, value: Decimal) -> Decimal:
        if value < Decimal("0.0000"):
            raise serializers.ValidationError("Opening balance cannot be negative.")
        return value

    def validate_notes(self, value: str) -> str:
        return value.strip() if value else ""

    def validate(self, attrs):
        company = self.context["company"]
        ledger_code = attrs.get(
            "ledger_code",
            self.instance.ledger_code if self.instance else None,
        )
        account_group = attrs.get(
            "account_group",
            self.instance.account_group if self.instance else None,
        )

        errors = {}

        if ledger_code:
            code_qs = Ledger.objects.filter(
                company=company,
                ledger_code__iexact=ledger_code,
            )
            if self.instance:
                code_qs = code_qs.exclude(id=self.instance.id)
            if code_qs.exists():
                errors["ledger_code"] = [
                    "A ledger with this code already exists in this company."
                ]

        if account_group:
            if account_group.company_id != company.id:
                errors["account_group"] = [
                    "Selected account group does not belong to this company."
                ]
            elif (
                (not self.instance or "account_group" in attrs and attrs["account_group"].id != self.instance.account_group_id)
                and not account_group.is_active
            ):
                errors["account_group"] = [
                    "Cannot link a ledger to an inactive account group."
                ]

        if errors:
            raise serializers.ValidationError(errors)

        return attrs
