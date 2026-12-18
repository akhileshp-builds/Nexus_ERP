from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from accounting.permissions import CanPostAccounting
from accounting.customer_services import post_sale, reverse_customer_transaction

from common.responses import success_response

from .models import Sale
from .permissions import CanManageSales
from .serializers import SaleSerializer


class SaleViewSet(viewsets.ModelViewSet):
    serializer_class = SaleSerializer
    permission_classes = [CanManageSales]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    search_fields = ["invoice_number", "customer__name", "customer__partner_code"]
    filterset_fields = ["payment_method", "customer"]
    ordering_fields = ["sale_date", "invoice_number", "total", "created_at"]
    ordering = ["-sale_date", "-created_at"]

    def get_queryset(self):
        return Sale.objects.filter(company=self.request.active_company).select_related("customer", "payment_ledger").prefetch_related("lines__item__unit")

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["company"] = self.request.active_company
        return context

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        sale = serializer.save()
        return success_response(self.get_serializer(sale).data, status_code=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        if instance.status != Sale.Status.DRAFT:
            raise ValidationError("Only draft sales can be edited.")
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        return success_response(self.get_serializer(serializer.save()).data)

    def partial_update(self, request, *args, **kwargs):
        kwargs["partial"] = True
        return self.update(request, *args, **kwargs)

    def retrieve(self, request, *args, **kwargs):
        return success_response(self.get_serializer(self.get_object()).data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.status != Sale.Status.DRAFT:
            raise ValidationError("Only draft sales can be deleted.")
        instance.delete()
        return success_response({"deleted": True})

    @action(detail=True, methods=["post"], permission_classes=[CanPostAccounting])
    def post(self, request, pk=None):
        sale, _ = post_sale(sale_id=self.get_object().pk, company=request.active_company, user=request.user)
        return success_response(self.get_serializer(sale).data)

    @action(detail=True, methods=["post"], permission_classes=[CanPostAccounting])
    def reverse(self, request, pk=None):
        sale, _ = reverse_customer_transaction(sale_id=self.get_object().pk, company=request.active_company, user=request.user)
        return success_response(self.get_serializer(sale).data)
