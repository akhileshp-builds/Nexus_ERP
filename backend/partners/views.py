from rest_framework import status, viewsets
from rest_framework.decorators import action

from activity_logs.services import get_client_ip
from common.responses import success_response

from .models import BusinessPartner
from .permissions import CanManagePartners
from .selectors import get_company_partners
from .serializers import BusinessPartnerSerializer
from .services import (
    create_partner,
    generate_next_partner_code,
    set_partner_active_status,
    update_partner,
)


class BusinessPartnerViewSet(viewsets.ModelViewSet):
    """Company-isolated Business Partner CRUD with soft activation/deactivation."""

    serializer_class = BusinessPartnerSerializer
    permission_classes = [CanManagePartners]
    http_method_names = ["get", "post", "put", "patch", "delete", "head", "options"]
    filterset_fields = ["partner_type", "is_active"]
    search_fields = ["name", "partner_code", "email", "city"]
    ordering_fields = ["name", "partner_code", "created_at"]
    ordering = ["name"]

    def get_queryset(self):
        return get_company_partners(company=self.request.active_company)

    def get_serializer_context(self):
        context = super().get_serializer_context()
        if hasattr(self.request, "active_company"):
            context["company"] = self.request.active_company
        return context

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        partner = create_partner(
            company=request.active_company,
            user=request.user,
            validated_data=serializer.validated_data,
            ip_address=get_client_ip(request),
        )
        return success_response(
            self.get_serializer(partner).data,
            status_code=status.HTTP_201_CREATED,
        )

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        return success_response(self.get_serializer(instance).data)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        partner = update_partner(
            partner=instance,
            user=request.user,
            validated_data=serializer.validated_data,
            ip_address=get_client_ip(request),
        )
        return success_response(self.get_serializer(partner).data)

    def partial_update(self, request, *args, **kwargs):
        kwargs["partial"] = True
        return self.update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        partner = set_partner_active_status(
            partner=instance,
            user=request.user,
            is_active=False,
            ip_address=get_client_ip(request),
        )
        return success_response(self.get_serializer(partner).data)

    @action(detail=True, methods=["post"], url_path="activate")
    def activate(self, request, pk=None):
        instance = self.get_object()
        partner = set_partner_active_status(
            partner=instance,
            user=request.user,
            is_active=True,
            ip_address=get_client_ip(request),
        )
        return success_response(self.get_serializer(partner).data)

    @action(detail=True, methods=["post"], url_path="deactivate")
    def deactivate(self, request, pk=None):
        instance = self.get_object()
        partner = set_partner_active_status(
            partner=instance,
            user=request.user,
            is_active=False,
            ip_address=get_client_ip(request),
        )
        return success_response(self.get_serializer(partner).data)

    @action(detail=False, methods=["get"], url_path="next-code")
    def next_code(self, request):
        partner_type = request.query_params.get(
            "partner_type",
            BusinessPartner.PartnerType.CUSTOMER,
        ).upper()
        if partner_type not in BusinessPartner.PartnerType.values:
            partner_type = BusinessPartner.PartnerType.CUSTOMER
        code = generate_next_partner_code(
            company=request.active_company,
            partner_type=partner_type,
        )
        return success_response({"partner_type": partner_type, "partner_code": code})
