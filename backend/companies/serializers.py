from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import serializers

from common.storage import resolve_supabase_object_url

from .models import Company, CompanyUser

User = get_user_model()


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = [
            "id",
            "name",
            "legal_name",
            "tax_number",
            "email",
            "phone",
            "address",
            "city",
            "state",
            "country",
            "pincode",
            "currency_code",
            "fiscal_year_start_month",
            "logo_url",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "logo_url", "is_active", "created_at", "updated_at"]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if data.get("logo_url"):
            data["logo_url"] = resolve_supabase_object_url(data["logo_url"])
        return data

    def validate_name(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Company name is required.")
        return cleaned

    def validate_currency_code(self, value: str) -> str:
        cleaned = value.strip().upper()
        if len(cleaned) != 3 or not cleaned.isalpha():
            raise serializers.ValidationError("Currency code must be a 3-letter ISO code (e.g. USD, INR).")
        return cleaned

    def validate_fiscal_year_start_month(self, value: int) -> int:
        if value < 1 or value > 12:
            raise serializers.ValidationError("Fiscal year start month must be between 1 and 12.")
        return value


class CompanyLogoUploadSerializer(serializers.Serializer):
    logo = serializers.FileField()


class MembershipUserSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "full_name", "is_active"]
        read_only_fields = fields


class CompanyUserSerializer(serializers.ModelSerializer):
    user = MembershipUserSummarySerializer(read_only=True)
    company_id = serializers.UUIDField(source="company.id", read_only=True)
    company_name = serializers.CharField(source="company.name", read_only=True)

    class Meta:
        model = CompanyUser
        fields = [
            "id",
            "company_id",
            "company_name",
            "user",
            "role",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "company_id", "company_name", "user", "created_at", "updated_at"]


class CompanyUserCreateSerializer(serializers.Serializer):
    email = serializers.EmailField()
    role = serializers.ChoiceField(choices=CompanyUser.Role.choices, default=CompanyUser.Role.VIEWER)
    username = serializers.CharField(required=False, allow_blank=True, max_length=150)
    full_name = serializers.CharField(required=False, allow_blank=True, max_length=200)
    password = serializers.CharField(required=False, write_only=True, min_length=8)

    def validate(self, attrs):
        company = self.context["company"]
        email = attrs["email"].strip().lower()
        attrs["email"] = email

        existing_user = User.objects.filter(email__iexact=email).first()
        if existing_user:
            if CompanyUser.objects.filter(company=company, user=existing_user).exists():
                raise serializers.ValidationError(
                    {"email": ["This user is already a member of the company."]}
                )
            attrs["existing_user"] = existing_user
        else:
            if not attrs.get("password"):
                raise serializers.ValidationError(
                    {"password": ["Password is required when creating a new user."]}
                )
            username = (attrs.get("username") or email).strip()
            if User.objects.filter(username__iexact=username).exists():
                raise serializers.ValidationError(
                    {"username": ["A user with this username already exists."]}
                )
            attrs["username"] = username
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        company = self.context["company"]
        user = validated_data.get("existing_user")
        if user is None:
            user = User.objects.create_user(
                email=validated_data["email"],
                username=validated_data["username"],
                full_name=validated_data.get("full_name", "").strip(),
                password=validated_data["password"],
            )
        return CompanyUser.objects.create(
            company=company,
            user=user,
            role=validated_data["role"],
            is_active=True,
        )


class CompanyUserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CompanyUser
        fields = ["role", "is_active"]

    def validate(self, attrs):
        instance: CompanyUser = self.instance
        new_role = attrs.get("role", instance.role)
        new_active = attrs.get("is_active", instance.is_active)

        is_losing_admin = instance.role == CompanyUser.Role.ADMIN and (
            new_role != CompanyUser.Role.ADMIN or not new_active
        )
        if is_losing_admin:
            other_admins = (
                CompanyUser.objects.filter(
                    company=instance.company,
                    role=CompanyUser.Role.ADMIN,
                    is_active=True,
                )
                .exclude(id=instance.id)
                .exists()
            )
            if not other_admins:
                raise serializers.ValidationError(
                    {"detail": ["Company must retain at least one active Admin."]}
                )
        return attrs
