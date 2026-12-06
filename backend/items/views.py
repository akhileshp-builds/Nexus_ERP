from django.db.models import ProtectedError
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, MultiPartParser

from activity_logs.services import get_client_ip, log_activity
from common.responses import error_response, success_response
from companies.permissions import CanManageItems

from .models import Item, Unit
from .serializers import ItemSerializer, UnitSerializer
from .services import upload_item_image


class UnitViewSet(viewsets.ModelViewSet):
    """Company-isolated measurement Unit CRUD with protected delete."""

    serializer_class = UnitSerializer
    permission_classes = [CanManageItems]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    search_fields = ["unit_name", "symbol"]
    ordering_fields = ["unit_name", "symbol", "created_at"]
    ordering = ["unit_name"]

    def get_queryset(self):
        return Unit.objects.filter(company=self.request.active_company).order_by("unit_name")

    def get_serializer_context(self):
        context = super().get_serializer_context()
        if hasattr(self.request, "active_company"):
            context["company"] = self.request.active_company
        return context

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        unit = serializer.save(company=request.active_company)
        log_activity(
            user=request.user,
            company=request.active_company,
            action="UNIT_CREATED",
            module="items",
            description=f"Created unit '{unit.unit_name}' ({unit.symbol})",
            entity_type="Unit",
            entity_id=unit.id,
            ip_address=get_client_ip(request),
        )
        return success_response(
            self.get_serializer(unit).data,
            status_code=status.HTTP_201_CREATED,
        )

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        return success_response(self.get_serializer(instance).data)

    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        unit = serializer.save()
        log_activity(
            user=request.user,
            company=request.active_company,
            action="UNIT_UPDATED",
            module="items",
            description=f"Updated unit '{unit.unit_name}' ({unit.symbol})",
            entity_type="Unit",
            entity_id=unit.id,
            ip_address=get_client_ip(request),
        )
        return success_response(self.get_serializer(unit).data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        unit_id = instance.id
        unit_name = instance.unit_name
        symbol = instance.symbol

        try:
            instance.delete()
        except ProtectedError:
            return error_response(
                {
                    "detail": [
                        "Cannot delete this unit because it is referenced by existing items."
                    ]
                },
                status_code=status.HTTP_409_CONFLICT,
            )

        log_activity(
            user=request.user,
            company=request.active_company,
            action="UNIT_DELETED",
            module="items",
            description=f"Deleted unit '{unit_name}' ({symbol})",
            entity_type="Unit",
            entity_id=unit_id,
            ip_address=get_client_ip(request),
        )
        return success_response({"id": str(unit_id), "deleted": True})


class ItemViewSet(viewsets.ModelViewSet):
    """Company-isolated Item Master CRUD with Supabase image upload and soft deactivation."""

    serializer_class = ItemSerializer
    permission_classes = [CanManageItems]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    filterset_fields = ["unit", "is_active"]
    search_fields = ["item_name", "item_code", "unit__unit_name", "unit__symbol"]
    ordering_fields = ["item_name", "item_code", "base_price", "created_at"]
    ordering = ["item_name"]

    def get_queryset(self):
        return (
            Item.objects.filter(company=self.request.active_company)
            .select_related("unit")
            .order_by("item_name")
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        if hasattr(self.request, "active_company"):
            context["company"] = self.request.active_company
        return context

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = serializer.save(company=request.active_company)
        log_activity(
            user=request.user,
            company=request.active_company,
            action="ITEM_CREATED",
            module="items",
            description=f"Created item '{item.item_name}' ({item.item_code})",
            entity_type="Item",
            entity_id=item.id,
            ip_address=get_client_ip(request),
        )
        return success_response(
            self.get_serializer(item).data,
            status_code=status.HTTP_201_CREATED,
        )

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        return success_response(self.get_serializer(instance).data)

    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        item = serializer.save()
        log_activity(
            user=request.user,
            company=request.active_company,
            action="ITEM_UPDATED",
            module="items",
            description=f"Updated item '{item.item_name}' ({item.item_code})",
            entity_type="Item",
            entity_id=item.id,
            ip_address=get_client_ip(request),
        )
        return success_response(self.get_serializer(item).data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.is_active = False
        instance.save(update_fields=["is_active", "updated_at"])
        log_activity(
            user=request.user,
            company=request.active_company,
            action="ITEM_DEACTIVATED",
            module="items",
            description=f"Deactivated item '{instance.item_name}' ({instance.item_code})",
            entity_type="Item",
            entity_id=instance.id,
            ip_address=get_client_ip(request),
        )
        return success_response(self.get_serializer(instance).data)

    @action(
        detail=True,
        methods=["post"],
        url_path="image",
        parser_classes=[MultiPartParser, FormParser],
    )
    def upload_image(self, request, pk=None):
        item = self.get_object()
        file_obj = request.FILES.get("image")
        updated_item = upload_item_image(
            item=item,
            user=request.user,
            file_obj=file_obj,
            ip_address=get_client_ip(request),
        )
        return success_response(self.get_serializer(updated_item).data)
