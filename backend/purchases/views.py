from django.db import transaction
from django.db.models import ProtectedError
from rest_framework import status, viewsets
from rest_framework.decorators import action

from common.responses import error_response, success_response
from accounting.permissions import CanPostAccounting
from accounting.services import post_purchase, reverse_purchase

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

    def get_permissions(self):
        if self.action in ("post", "reverse"):
            return [CanPostAccounting()]
        return super().get_permissions()

    def get_queryset(self):
        return (Purchase.objects.filter(company=self.request.active_company)
                .select_related("supplier", "supplier__supplier_ledger", "payment_ledger", "purchase_ledger")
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
        if purchase.status != Purchase.Status.DRAFT:
            return error_response(
                {"detail": ["Only draft purchases can be edited. Reverse this purchase first." ]},
                status_code=status.HTTP_409_CONFLICT,
            )
        serializer = self.get_serializer(purchase, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        purchase = serializer.save()
        return success_response(self.get_serializer(purchase).data)

    def partial_update(self, request, *args, **kwargs):
        kwargs["partial"] = True
        return self.update(request, *args, **kwargs)

    @action(detail=True, methods=["post"], url_path="post")
    def post(self, request, pk=None):
        purchase, _entry = post_purchase(
            purchase_id=self.get_object().pk,
            company=request.active_company,
            user=request.user,
        )
        return success_response(self.get_serializer(purchase).data)

    @action(detail=True, methods=["post"], url_path="reverse")
    def reverse(self, request, pk=None):
        purchase, _entry = reverse_purchase(
            purchase_id=self.get_object().pk,
            company=request.active_company,
            user=request.user,
        )
        return success_response(self.get_serializer(purchase).data)

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        purchase = Purchase.objects.select_for_update().get(
            pk=self.get_object().pk, company=request.active_company
        )
        if purchase.status != Purchase.Status.DRAFT:
            return error_response(
                {"detail": ["Only draft purchases can be deleted. Reverse posted purchases first."]},
                status_code=status.HTTP_409_CONFLICT,
            )
        try:
            purchase.delete()
        except ProtectedError:
            return error_response(
                {"detail": ["Cannot delete a purchase invoice while supplier payments are allocated to it."]},
                status_code=status.HTTP_409_CONFLICT,
            )
        return success_response(None, status_code=status.HTTP_204_NO_CONTENT)
