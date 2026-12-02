from django.db.models import ProtectedError
from rest_framework import status, viewsets

from activity_logs.services import get_client_ip, log_activity
from common.responses import error_response, success_response
from companies.permissions import CanManageAccountGroups, CanManageLedgers

from .models import AccountGroup, Ledger
from .serializers import AccountGroupSerializer, LedgerSerializer


class AccountGroupViewSet(viewsets.ModelViewSet):
    """Company-isolated Account Group CRUD with filtering, search, and protected delete."""

    serializer_class = AccountGroupSerializer
    permission_classes = [CanManageAccountGroups]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    filterset_fields = ["group_type", "is_active"]
    search_fields = ["group_name", "group_code", "description"]
    ordering_fields = ["group_name", "group_code", "group_type", "created_at"]
    ordering = ["group_name"]

    def get_queryset(self):
        return AccountGroup.objects.filter(company=self.request.active_company).order_by(
            "group_name"
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        if hasattr(self.request, "active_company"):
            context["company"] = self.request.active_company
        return context

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        group = serializer.save(company=request.active_company)
        log_activity(
            user=request.user,
            company=request.active_company,
            action="ACCOUNT_GROUP_CREATED",
            module="accounts",
            description=(
                f"Created {group.group_type} account group "
                f"'{group.group_name}' ({group.group_code})"
            ),
            entity_type="AccountGroup",
            entity_id=group.id,
            ip_address=get_client_ip(request),
        )
        return success_response(
            self.get_serializer(group).data,
            status_code=status.HTTP_201_CREATED,
        )

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        return success_response(self.get_serializer(instance).data)

    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        group = serializer.save()
        log_activity(
            user=request.user,
            company=request.active_company,
            action="ACCOUNT_GROUP_UPDATED",
            module="accounts",
            description=f"Updated account group '{group.group_name}' ({group.group_code})",
            entity_type="AccountGroup",
            entity_id=group.id,
            ip_address=get_client_ip(request),
        )
        return success_response(self.get_serializer(group).data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        group_id = instance.id
        group_name = instance.group_name
        group_code = instance.group_code

        try:
            instance.delete()
        except ProtectedError:
            return error_response(
                {
                    "detail": [
                        "Cannot delete this account group because it is referenced by existing ledgers or accounting records."
                    ]
                },
                status_code=status.HTTP_409_CONFLICT,
            )

        log_activity(
            user=request.user,
            company=request.active_company,
            action="ACCOUNT_GROUP_DELETED",
            module="accounts",
            description=f"Deleted account group '{group_name}' ({group_code})",
            entity_type="AccountGroup",
            entity_id=group_id,
            ip_address=get_client_ip(request),
        )
        return success_response({"id": str(group_id), "deleted": True})


class LedgerViewSet(viewsets.ModelViewSet):
    """Company-isolated Ledger CRUD with filtering, search, and soft deactivation."""

    serializer_class = LedgerSerializer
    permission_classes = [CanManageLedgers]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    filterset_fields = ["account_group", "is_active", "balance_type"]
    search_fields = ["ledger_name", "ledger_code", "notes", "account_group__group_name"]
    ordering_fields = [
        "ledger_name",
        "ledger_code",
        "opening_balance",
        "balance_type",
        "created_at",
    ]
    ordering = ["ledger_name"]

    def get_queryset(self):
        return (
            Ledger.objects.filter(company=self.request.active_company)
            .select_related("account_group")
            .order_by("ledger_name")
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        if hasattr(self.request, "active_company"):
            context["company"] = self.request.active_company
        return context

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ledger = serializer.save(company=request.active_company)
        log_activity(
            user=request.user,
            company=request.active_company,
            action="LEDGER_CREATED",
            module="accounts",
            description=f"Created ledger '{ledger.ledger_name}' ({ledger.ledger_code})",
            entity_type="Ledger",
            entity_id=ledger.id,
            ip_address=get_client_ip(request),
        )
        return success_response(
            self.get_serializer(ledger).data,
            status_code=status.HTTP_201_CREATED,
        )

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        return success_response(self.get_serializer(instance).data)

    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        ledger = serializer.save()
        log_activity(
            user=request.user,
            company=request.active_company,
            action="LEDGER_UPDATED",
            module="accounts",
            description=f"Updated ledger '{ledger.ledger_name}' ({ledger.ledger_code})",
            entity_type="Ledger",
            entity_id=ledger.id,
            ip_address=get_client_ip(request),
        )
        return success_response(self.get_serializer(ledger).data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.is_active = False
        instance.save(update_fields=["is_active", "updated_at"])
        log_activity(
            user=request.user,
            company=request.active_company,
            action="LEDGER_DEACTIVATED",
            module="accounts",
            description=f"Deactivated ledger '{instance.ledger_name}' ({instance.ledger_code})",
            entity_type="Ledger",
            entity_id=instance.id,
            ip_address=get_client_ip(request),
        )
        return success_response(self.get_serializer(instance).data)
