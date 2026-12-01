from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated

from activity_logs.services import get_client_ip, log_activity
from common.responses import success_response

from .models import Company, CompanyUser
from .permissions import IsCompanyAdmin, IsViewerOrAbove
from .serializers import (
    CompanyLogoUploadSerializer,
    CompanySerializer,
    CompanyUserCreateSerializer,
    CompanyUserSerializer,
    CompanyUserUpdateSerializer,
)
from .services import create_company_with_admin, upload_company_logo


class CompanyViewSet(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    """Company profile creation, retrieval, update, and logo upload."""

    serializer_class = CompanySerializer
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_permissions(self):
        if self.action == "create":
            return [IsAuthenticated()]
        if self.action in ("partial_update", "update", "upload_logo"):
            return [IsCompanyAdmin()]
        return [IsViewerOrAbove()]

    def get_queryset(self):
        user = self.request.user
        if not user or not user.is_authenticated:
            return Company.objects.none()
        return Company.objects.filter(
            memberships__user=user,
            memberships__is_active=True,
            is_active=True,
        ).distinct()

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        company = create_company_with_admin(
            user=request.user,
            validated_data=serializer.validated_data,
            ip_address=get_client_ip(request),
        )
        return success_response(
            self.get_serializer(company).data,
            status_code=status.HTTP_201_CREATED,
        )

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        return success_response(self.get_serializer(instance).data)

    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.id != request.active_company.id:
            return success_response(None, status_code=status.HTTP_403_FORBIDDEN)
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        company = serializer.save()
        log_activity(
            user=request.user,
            company=company,
            action="COMPANY_UPDATED",
            module="companies",
            description=f"Updated company profile for '{company.name}'",
            entity_type="Company",
            entity_id=company.id,
            ip_address=get_client_ip(request),
        )
        return success_response(self.get_serializer(company).data)

    @action(detail=False, methods=["get"], url_path="me")
    def me(self, request):
        serializer = self.get_serializer(request.active_company)
        return success_response(serializer.data)

    @action(
        detail=False,
        methods=["post"],
        url_path="logo",
        parser_classes=[MultiPartParser, FormParser],
    )
    def upload_logo(self, request):
        serializer = CompanyLogoUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        company = upload_company_logo(
            company=request.active_company,
            user=request.user,
            file_obj=serializer.validated_data["logo"],
            ip_address=get_client_ip(request),
        )
        return success_response(CompanySerializer(company).data)


class CompanyUserViewSet(viewsets.ModelViewSet):
    """Company-scoped user membership management (Admin only)."""

    permission_classes = [IsCompanyAdmin]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    filterset_fields = ["role", "is_active"]
    search_fields = ["user__email", "user__username", "user__full_name"]

    def get_queryset(self):
        return (
            CompanyUser.objects.select_related("user", "company")
            .filter(company=self.request.active_company)
            .order_by("user__email")
        )

    def get_serializer_class(self):
        if self.action == "create":
            return CompanyUserCreateSerializer
        if self.action in ("partial_update", "update"):
            return CompanyUserUpdateSerializer
        return CompanyUserSerializer

    def create(self, request, *args, **kwargs):
        serializer = CompanyUserCreateSerializer(
            data=request.data,
            context={"company": request.active_company},
        )
        serializer.is_valid(raise_exception=True)
        membership = serializer.save()
        log_activity(
            user=request.user,
            company=request.active_company,
            action="USER_ADDED_TO_COMPANY",
            module="companies",
            description=f"Added {membership.user.email} as {membership.role}",
            entity_type="CompanyUser",
            entity_id=membership.id,
            ip_address=get_client_ip(request),
        )
        return success_response(
            CompanyUserSerializer(membership).data,
            status_code=status.HTTP_201_CREATED,
        )

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        return success_response(CompanyUserSerializer(instance).data)

    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        old_role = instance.role
        serializer = CompanyUserUpdateSerializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        membership = serializer.save()
        log_activity(
            user=request.user,
            company=request.active_company,
            action="USER_ROLE_UPDATED",
            module="companies",
            description=(
                f"Updated membership for {membership.user.email} "
                f"(role: {old_role} -> {membership.role}, active={membership.is_active})"
            ),
            entity_type="CompanyUser",
            entity_id=membership.id,
            ip_address=get_client_ip(request),
        )
        return success_response(CompanyUserSerializer(membership).data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = CompanyUserUpdateSerializer(
            instance,
            data={"is_active": False},
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        membership = serializer.save()
        log_activity(
            user=request.user,
            company=request.active_company,
            action="USER_MEMBERSHIP_DEACTIVATED",
            module="companies",
            description=f"Deactivated membership for {membership.user.email}",
            entity_type="CompanyUser",
            entity_id=membership.id,
            ip_address=get_client_ip(request),
        )
        return success_response(
            CompanyUserSerializer(membership).data,
            status_code=status.HTTP_200_OK,
        )
