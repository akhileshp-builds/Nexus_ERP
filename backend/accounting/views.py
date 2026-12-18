from rest_framework import generics, viewsets
from rest_framework.exceptions import NotFound
from rest_framework import serializers

from common.responses import success_response
from partners.models import BusinessPartner

from .models import JournalEntry
from .permissions import CanViewAccounting
from .serializers import JournalEntrySerializer
from .services import get_supplier_outstanding


class JournalEntryViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = JournalEntrySerializer
    permission_classes = [CanViewAccounting]
    filterset_fields = ["entry_type", "entry_date", "source_purchase", "source_payment", "source_sale", "source_receipt"]
    search_fields = ["entry_number", "description", "lines__partner__name", "lines__ledger__ledger_name"]
    ordering_fields = ["entry_date", "entry_number", "created_at"]
    ordering = ["-entry_date", "-created_at"]

    def get_queryset(self):
        return (JournalEntry.objects.filter(company=self.request.active_company)
                .select_related("source_purchase", "source_payment", "source_sale", "source_receipt", "reversal_of")
                .prefetch_related("lines__ledger__account_group", "lines__partner"))


class SupplierOutstandingView(generics.GenericAPIView):
    permission_classes = [CanViewAccounting]

    def get(self, request):
        supplier_id = request.query_params.get("supplier")
        if supplier_id:
            try:
                supplier_id = serializers.UUIDField().to_internal_value(supplier_id)
            except serializers.ValidationError:
                raise NotFound("Supplier was not found in the active company.")
            supplier = BusinessPartner.objects.filter(
                company=request.active_company,
                partner_type__in=(BusinessPartner.PartnerType.SUPPLIER,
                                  BusinessPartner.PartnerType.BOTH),
            ).filter(pk=supplier_id).first()
            if supplier is None:
                raise NotFound("Supplier was not found in the active company.")
        results = get_supplier_outstanding(
            company=request.active_company, supplier_id=supplier_id
        )
        page = self.paginate_queryset(results)
        if page is not None:
            return self.get_paginated_response(page)
        return success_response(results)
