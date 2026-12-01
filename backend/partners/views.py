from rest_framework import status, viewsets

from activity_logs.services import get_client_ip, log_activity
from common.responses import success_response
from companies.permissions import CanManagePartners

from .models import BusinessPartner
from .serializers import BusinessPartnerSerializer


class BusinessPartnerViewSet(viewsets.ModelViewSet):
    """Company-isolated Business Partner CRUD with soft deactivation."""

    serializer_class = BusinessPartnerSerializer
    permission_classes = [CanManagePartners]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    filterset_fields = ["partner_type", "is_active"]
    search_fields = ["name", "partner_code", "email", "city"]
    ordering_fields = ["name", "partner_code", "created_at"]
    ordering = ["name"]

    def get_queryset(self):
        return BusinessPartner.objects.filter(company=self.request.active_company).order_by("name")

    def get_serializer_context(self):
        context = super().get_serializer_context()
        if hasattr(self.request, "active_company"):
            context["company"] = self.request.active_company
        return context

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        partner = serializer.save(company=request.active_company)
        log_activity(
            user=request.user,
            company=request.active_company,
            action="PARTNER_CREATED",
            module="partners",
            description=f"Created {partner.partner_type} partner '{partner.name}' ({partner.partner_code})",
            entity_type="BusinessPartner",
            entity_id=partner.id,
            ip_address=get_client_ip(request),
        )
        return success_response(
            self.get_serializer(partner).data,
            status_code=status.HTTP_201_CREATED,
        )

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        return success_response(self.get_serializer(instance).data)

    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        partner = serializer.save()
        log_activity(
            user=request.user,
            company=request.active_company,
            action="PARTNER_UPDATED",
            module="partners",
            description=f"Updated partner '{partner.name}' ({partner.partner_code})",
            entity_type="BusinessPartner",
            entity_id=partner.id,
            ip_address=get_client_ip(request),
        )
        return success_response(self.get_serializer(partner).data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.is_active = False
        instance.save(update_fields=["is_active", "updated_at"])
        log_activity(
            user=request.user,
            company=request.active_company,
            action="PARTNER_DEACTIVATED",
            module="partners",
            description=f"Deactivated partner '{instance.name}' ({instance.partner_code})",
            entity_type="BusinessPartner",
            entity_id=instance.id,
            ip_address=get_client_ip(request),
        )
        return success_response(self.get_serializer(instance).data)
