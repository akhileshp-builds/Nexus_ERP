from rest_framework import serializers

from .models import AccountGroup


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
