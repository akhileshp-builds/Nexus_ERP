from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers

from companies.models import Company, CompanyUser
from companies.permissions import get_permissions_for_role
from companies.serializers import CompanySerializer

User = get_user_model()


class RegisterSerializer(serializers.Serializer):
    # Company fields
    company_name = serializers.CharField(max_length=200)
    legal_name = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    company_email = serializers.EmailField(required=False, allow_blank=True, default="")
    phone = serializers.CharField(max_length=30, required=False, allow_blank=True, default="")
    address = serializers.CharField(required=False, allow_blank=True, default="")
    currency_code = serializers.CharField(max_length=3, required=False, default="USD")
    fiscal_year_start_month = serializers.IntegerField(required=False, min_value=1, max_value=12, default=1)

    # Owner user fields
    full_name = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True, min_length=8)

    def validate_email(self, value: str) -> str:
        email = value.strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return email

    def validate_username(self, value: str) -> str:
        username = value.strip()
        if not username:
            raise serializers.ValidationError("Username is required.")
        if User.objects.filter(username__iexact=username).exists():
            raise serializers.ValidationError("A user with this username already exists.")
        return username

    def validate_company_name(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Company name is required.")
        return cleaned

    def validate_currency_code(self, value: str) -> str:
        cleaned = value.strip().upper()
        if len(cleaned) != 3 or not cleaned.isalpha():
            raise serializers.ValidationError("Currency code must be a 3-letter ISO code.")
        return cleaned

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError({"password_confirm": ["Passwords do not match."]})
        validate_password(attrs["password"])
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        company = Company.objects.create(
            name=validated_data["company_name"],
            legal_name=validated_data.get("legal_name", "").strip(),
            email=validated_data.get("company_email") or validated_data["email"],
            phone=validated_data.get("phone", "").strip(),
            address=validated_data.get("address", "").strip(),
            currency_code=validated_data.get("currency_code", "USD"),
            fiscal_year_start_month=validated_data.get("fiscal_year_start_month", 1),
        )
        user = User.objects.create_user(
            email=validated_data["email"],
            username=validated_data["username"],
            full_name=validated_data.get("full_name", "").strip(),
            password=validated_data["password"],
        )
        membership = CompanyUser.objects.create(
            company=company,
            user=user,
            role=CompanyUser.Role.ADMIN,
            is_active=True,
        )
        return {"user": user, "company": company, "membership": membership}


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs["email"].strip().lower()
        password = attrs["password"]
        user = authenticate(
            request=self.context.get("request"),
            username=email,
            password=password,
        )
        if user is None:
            raise serializers.ValidationError({"detail": ["Invalid email or password."]})
        if not user.is_active:
            raise serializers.ValidationError({"detail": ["This user account is inactive."]})
        attrs["user"] = user
        return attrs


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)
    new_password_confirm = serializers.CharField(write_only=True, min_length=8)

    def validate_old_password(self, value: str) -> str:
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value

    def validate(self, attrs):
        if attrs["new_password"] != attrs["new_password_confirm"]:
            raise serializers.ValidationError({"new_password_confirm": ["New passwords do not match."]})
        validate_password(attrs["new_password"], user=self.context["request"].user)
        return attrs


class SwitchCompanySerializer(serializers.Serializer):
    company_id = serializers.UUIDField()


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()


def build_auth_context(user, active_company=None, active_membership=None) -> dict:
    """Build safe user, memberships, active company, and permissions payload."""
    memberships_qs = (
        CompanyUser.objects.select_related("company")
        .filter(user=user, is_active=True, company__is_active=True)
        .order_by("created_at")
    )
    memberships = [
        {
            "id": str(m.id),
            "company_id": str(m.company.id),
            "company_name": m.company.name,
            "currency_code": m.company.currency_code,
            "role": m.role,
            "is_active": m.is_active,
        }
        for m in memberships_qs
    ]

    if active_membership is None and memberships_qs.exists():
        active_membership = memberships_qs.first()
        active_company = active_membership.company

    current_role = active_membership.role if active_membership else None
    permissions = get_permissions_for_role(current_role) if current_role else []

    return {
        "user": {
            "id": str(user.id),
            "username": user.username,
            "email": user.email,
            "full_name": user.full_name,
        },
        "active_company": CompanySerializer(active_company).data if active_company else None,
        "memberships": memberships,
        "current_role": current_role,
        "permissions": permissions,
    }
