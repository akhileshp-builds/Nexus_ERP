from rest_framework import status, viewsets
from rest_framework.decorators import action
from django.db import transaction

from accounting.permissions import CanPostAccounting
from accounting.services import post_payment, reverse_payment
from common.responses import error_response, success_response

from .models import Payment
from .permissions import CanManagePayments
from .serializers import PaymentSerializer
from .services import create_payment, update_payment


class PaymentViewSet(viewsets.ModelViewSet):
    serializer_class = PaymentSerializer
    permission_classes = [CanManagePayments]
    filterset_fields = ["supplier", "payment_method", "payment_date"]
    search_fields = ["reference_number", "supplier__name", "supplier__partner_code"]
    ordering_fields = ["payment_date", "reference_number", "amount", "created_at"]
    ordering = ["-payment_date", "-created_at"]

    def get_permissions(self):
        if self.action in ("post", "reverse"):
            return [CanPostAccounting()]
        return super().get_permissions()

    def get_queryset(self):
        return (Payment.objects.filter(company=self.request.active_company)
                .select_related("supplier", "supplier__supplier_ledger", "payment_ledger")
                .prefetch_related("allocations__purchase"))

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["company"] = self.request.active_company
        return context

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payment = create_payment(
            company=request.active_company,
            validated_data=dict(serializer.validated_data),
        )
        return success_response(self.get_serializer(payment).data, status_code=status.HTTP_201_CREATED)

    def retrieve(self, request, *args, **kwargs):
        return success_response(self.get_serializer(self.get_object()).data)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        payment = self.get_object()
        if payment.status != Payment.Status.DRAFT:
            return error_response(
                {"detail": ["Only draft supplier payments can be edited. Reverse this payment first."]},
                status_code=status.HTTP_409_CONFLICT,
            )
        serializer = self.get_serializer(payment, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        payment = update_payment(
            payment=payment,
            company=request.active_company,
            validated_data=dict(serializer.validated_data),
        )
        return success_response(self.get_serializer(payment).data)

    def partial_update(self, request, *args, **kwargs):
        kwargs["partial"] = True
        return self.update(request, *args, **kwargs)

    @action(detail=True, methods=["post"], url_path="post")
    def post(self, request, pk=None):
        payment, _entry = post_payment(
            payment_id=self.get_object().pk,
            company=request.active_company,
            user=request.user,
        )
        return success_response(self.get_serializer(payment).data)

    @action(detail=True, methods=["post"], url_path="reverse")
    def reverse(self, request, pk=None):
        payment, _entry = reverse_payment(
            payment_id=self.get_object().pk,
            company=request.active_company,
            user=request.user,
        )
        return success_response(self.get_serializer(payment).data)

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        payment = Payment.objects.select_for_update().get(
            pk=self.get_object().pk, company=request.active_company
        )
        if payment.status != Payment.Status.DRAFT:
            return error_response(
                {"detail": ["Only draft payments can be deleted. Reverse posted payments first."]},
                status_code=status.HTTP_409_CONFLICT,
            )
        payment.delete()
        return success_response(None, status_code=status.HTTP_204_NO_CONTENT)
