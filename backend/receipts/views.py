from rest_framework import status, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.decorators import action
from accounting.permissions import CanPostAccounting
from accounting.customer_services import post_receipt, reverse_customer_transaction
from common.responses import success_response
from sales.permissions import CanManageSales
from .models import Receipt
from .serializers import ReceiptSerializer
from .services import save_receipt


class ReceiptViewSet(viewsets.ModelViewSet):
    serializer_class = ReceiptSerializer
    permission_classes = [CanManageSales]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    filterset_fields = ["customer", "status", "method"]
    search_fields = ["reference_number", "customer__name"]

    def get_queryset(self):
        return Receipt.objects.filter(company=self.request.active_company).select_related("customer", "ledger").prefetch_related("allocations__sale")

    def get_serializer_context(self):
        return {**super().get_serializer_context(), "company": self.request.active_company}

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        receipt = save_receipt(company=request.active_company, data=serializer.validated_data)
        return success_response(self.get_serializer(receipt).data, status_code=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        receipt = self.get_object()
        serializer = self.get_serializer(receipt, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        receipt = save_receipt(company=request.active_company, data=serializer.validated_data, instance=receipt)
        return success_response(self.get_serializer(receipt).data)

    def retrieve(self, request, *args, **kwargs):
        return success_response(self.get_serializer(self.get_object()).data)

    def destroy(self, request, *args, **kwargs):
        receipt = self.get_object()
        if receipt.status != Receipt.Status.DRAFT:
            raise ValidationError("Only draft receipts can be deleted.")
        receipt.delete()
        return success_response({"deleted": True})

    @action(detail=True, methods=["post"], permission_classes=[CanPostAccounting])
    def post(self, request, pk=None):
        receipt, _ = post_receipt(receipt_id=self.get_object().pk, company=request.active_company, user=request.user)
        return success_response(self.get_serializer(receipt).data)

    @action(detail=True, methods=["post"], permission_classes=[CanPostAccounting])
    def reverse(self, request, pk=None):
        receipt, _ = reverse_customer_transaction(receipt_id=self.get_object().pk, company=request.active_company, user=request.user)
        return success_response(self.get_serializer(receipt).data)
