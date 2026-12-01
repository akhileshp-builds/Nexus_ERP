from django.utils.dateparse import parse_date
from rest_framework import viewsets

from common.responses import success_response
from companies.permissions import IsAccountantOrAdmin

from .models import ActivityLog
from .serializers import ActivityLogSerializer


class ActivityLogViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only, company-isolated activity log endpoint."""

    serializer_class = ActivityLogSerializer
    permission_classes = [IsAccountantOrAdmin]
    filterset_fields = ["module", "action"]
    search_fields = ["action", "module", "description", "entity_type", "user__email"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]

    def get_queryset(self):
        qs = (
            ActivityLog.objects.select_related("user", "company")
            .filter(company=self.request.active_company)
            .order_by("-created_at")
        )
        from_date = self.request.query_params.get("from_date")
        to_date = self.request.query_params.get("to_date")
        if from_date:
            parsed_from = parse_date(from_date)
            if parsed_from:
                qs = qs.filter(created_at__date__gte=parsed_from)
        if to_date:
            parsed_to = parse_date(to_date)
            if parsed_to:
                qs = qs.filter(created_at__date__lte=parsed_to)
        return qs

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return success_response(serializer.data)
