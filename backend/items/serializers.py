from decimal import Decimal
from rest_framework import serializers

from .models import Item, Unit


class UnitSerializer(serializers.ModelSerializer):
    """Serializer for company-scoped measurement units."""

    company_id = serializers.UUIDField(source="company.id", read_only=True)

    class Meta:
        model = Unit
        fields = [
            "id",
            "company_id",
            "unit_name",
            "symbol",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "company_id", "created_at", "updated_at"]

    def validate_unit_name(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Unit name is required.")
        return cleaned

    def validate_symbol(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Unit symbol is required.")
        return cleaned

    def validate(self, attrs):
        company = self.context["company"]
        symbol = attrs.get("symbol", self.instance.symbol if self.instance else None)
        if symbol:
            qs = Unit.objects.filter(company=company, symbol__iexact=symbol)
            if self.instance:
                qs = qs.exclude(id=self.instance.id)
            if qs.exists():
                raise serializers.ValidationError(
                    {"symbol": [f"A unit with symbol '{symbol}' already exists in this company."]}
                )
        return attrs


class ItemSerializer(serializers.ModelSerializer):
    """Serializer for company-scoped Item Master records."""

    company_id = serializers.UUIDField(source="company.id", read_only=True)
    unit = serializers.PrimaryKeyRelatedField(queryset=Unit.objects.all())
    unit_detail = UnitSerializer(source="unit", read_only=True)

    class Meta:
        model = Item
        fields = [
            "id",
            "company_id",
            "unit",
            "unit_detail",
            "item_code",
            "item_name",
            "base_price",
            "image_url",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "company_id",
            "unit_detail",
            "created_at",
            "updated_at",
        ]

    def validate_item_code(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Item code is required.")
        return cleaned

    def validate_item_name(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Item name is required.")
        return cleaned

    def validate_base_price(self, value: Decimal) -> Decimal:
        if value < Decimal("0.0000"):
            raise serializers.ValidationError("Base price cannot be negative.")
        return value

    def validate_image_url(self, value: str) -> str:
        return value.strip() if value else ""

    def validate(self, attrs):
        company = self.context["company"]
        item_code = attrs.get(
            "item_code",
            self.instance.item_code if self.instance else None,
        )
        unit = attrs.get(
            "unit",
            self.instance.unit if self.instance else None,
        )

        errors = {}

        if unit and unit.company_id != company.id:
            errors["unit"] = ["Selected unit does not belong to this company."]

        if item_code:
            code_qs = Item.objects.filter(
                company=company,
                item_code__iexact=item_code,
            )
            if self.instance:
                code_qs = code_qs.exclude(id=self.instance.id)
            if code_qs.exists():
                errors["item_code"] = [
                    "An item with this code already exists in this company."
                ]

        if errors:
            raise serializers.ValidationError(errors)

        return attrs
