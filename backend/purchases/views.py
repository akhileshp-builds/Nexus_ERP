from django.db.models import ProtectedError
from rest_framework import status, viewsets

from common.responses import error_response, success_response

from .models import Purchase
from .permissions import CanManagePurchases
from .serializers import PurchaseSerializer


class PurchaseViewSet(viewsets.ModelViewSet):
    serializer_class = PurchaseSerializer
    permission_classes = [CanManagePurchases]
    filterset_fields = ["supplier", "payment_method", "purchase_date"]
    search_fields = ["invoice_number", "supplier__name", "supplier__partner_code"]
    ordering_fields = ["purchase_date", "invoice_number", "total", "created_at"]
    ordering = ["-purchase_date", "-created_at"]

    def get_queryset(self):
        return (Purchase.objects.filter(company=self.request.active_company)
                .select_related("supplier", "payment_ledger")
                .prefetch_related("lines__item__unit"))

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["company"] = self.request.active_company
        return context

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        purchase = serializer.save()
        return success_response(self.get_serializer(purchase).data, status_code=status.HTTP_201_CREATED)

    def retrieve(self, request, *args, **kwargs):
        return success_response(self.get_serializer(self.get_object()).data)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        purchase = self.get_object()
        serializer = self.get_serializer(purchase, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        purchase = serializer.save()
        return success_response(self.get_serializer(purchase).data)

    def partial_update(self, request, *args, **kwargs):
        kwargs["partial"] = True
        return self.update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        purchase = self.get_object()
        try:
            purchase.delete()
        except ProtectedError:
            return error_response(
                {"detail": ["Cannot delete a purchase invoice while supplier payments are allocated to it."]},
                status_code=status.HTTP_409_CONFLICT,
            )
        return success_response(None, status_code=status.HTTP_204_NO_CONTENT)
