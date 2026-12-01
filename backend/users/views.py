from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from activity_logs.services import get_client_ip, log_activity
from common.responses import error_response, success_response
from companies.services import resolve_active_company_and_membership

from .serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    LogoutSerializer,
    RegisterSerializer,
    SwitchCompanySerializer,
    build_auth_context,
)

User = get_user_model()


class RegisterView(APIView):
    """Atomic company + Admin user registration."""

    permission_classes = [AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = serializer.save()
        user = result["user"]
        company = result["company"]
        membership = result["membership"]

        refresh = RefreshToken.for_user(user)
        log_activity(
            user=user,
            company=company,
            action="COMPANY_REGISTERED",
            module="auth",
            description=f"Registered company '{company.name}' and Admin user '{user.email}'",
            entity_type="Company",
            entity_id=company.id,
            ip_address=get_client_ip(request),
        )

        payload = {
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            **build_auth_context(user, active_company=company, active_membership=membership),
        }
        return success_response(payload, status_code=status.HTTP_201_CREATED)


class LoginView(APIView):
    """Email + password login returning JWT tokens and active company context."""

    permission_classes = [AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        if not serializer.is_valid():
            attempted_email = (request.data.get("email") or "").strip().lower()
            attempted_user = User.objects.filter(email__iexact=attempted_email).first() if attempted_email else None
            log_activity(
                user=attempted_user,
                company=None,
                action="LOGIN_FAILED",
                module="auth",
                description=f"Failed login attempt for '{attempted_email or 'unknown'}'",
                ip_address=get_client_ip(request),
            )
            return error_response(serializer.errors, status_code=status.HTTP_400_BAD_REQUEST)

        user = serializer.validated_data["user"]
        company, membership = resolve_active_company_and_membership(
            user,
            requested_company_id=request.headers.get("X-Company-ID"),
        )
        refresh = RefreshToken.for_user(user)
        log_activity(
            user=user,
            company=company,
            action="LOGIN_SUCCESS",
            module="auth",
            description=f"User '{user.email}' logged in",
            entity_type="User",
            entity_id=user.id,
            ip_address=get_client_ip(request),
        )

        payload = {
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            **build_auth_context(user, active_company=company, active_membership=membership),
        }
        return success_response(payload)


class LogoutView(APIView):
    """Blacklist refresh token on logout."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            token = RefreshToken(serializer.validated_data["refresh"])
            token.blacklist()
        except TokenError:
            return error_response(
                {"refresh": ["Invalid or expired refresh token."]},
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        company = None
        try:
            company, _ = resolve_active_company_and_membership(
                request.user,
                requested_company_id=request.headers.get("X-Company-ID"),
            )
        except Exception:
            company = None

        log_activity(
            user=request.user,
            company=company,
            action="LOGOUT",
            module="auth",
            description=f"User '{request.user.email}' logged out",
            entity_type="User",
            entity_id=request.user.id,
            ip_address=get_client_ip(request),
        )
        return success_response({"message": "Logged out successfully."})


class TokenRefreshEnvelopeView(TokenRefreshView):
    """Wrap SimpleJWT token refresh in the standard response envelope."""

    throttle_scope = "auth"

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code == status.HTTP_200_OK:
            return success_response(response.data, status_code=status.HTTP_200_OK)
        return response


class MeView(APIView):
    """Return current authenticated user, active company, memberships, role, and permissions."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        company, membership = resolve_active_company_and_membership(
            request.user,
            requested_company_id=request.headers.get("X-Company-ID"),
        )
        return success_response(
            build_auth_context(request.user, active_company=company, active_membership=membership)
        )


class ChangePasswordView(APIView):
    """Change authenticated user's password."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password", "updated_at"])

        company = None
        try:
            company, _ = resolve_active_company_and_membership(
                request.user,
                requested_company_id=request.headers.get("X-Company-ID"),
            )
        except Exception:
            company = None

        log_activity(
            user=request.user,
            company=company,
            action="PASSWORD_CHANGED",
            module="auth",
            description=f"User '{request.user.email}' changed password",
            entity_type="User",
            entity_id=request.user.id,
            ip_address=get_client_ip(request),
        )
        return success_response({"message": "Password updated successfully."})


class SwitchCompanyView(APIView):
    """Validate CompanyUser membership and return updated active company context."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = SwitchCompanySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        company_id = str(serializer.validated_data["company_id"])

        company, membership = resolve_active_company_and_membership(
            request.user,
            requested_company_id=company_id,
        )
        log_activity(
            user=request.user,
            company=company,
            action="COMPANY_SWITCHED",
            module="auth",
            description=f"Switched active company to '{company.name}'",
            entity_type="Company",
            entity_id=company.id,
            ip_address=get_client_ip(request),
        )
        return success_response(
            build_auth_context(request.user, active_company=company, active_membership=membership)
        )
