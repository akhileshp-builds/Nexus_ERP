from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny

from common.responses import success_response


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    return success_response({"status": "ok", "service": "nexus-erp-backend"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/health/", health_check, name="health-check"),
    path("api/v1/auth/", include("users.urls")),
    path("api/v1/", include("companies.urls")),
    path("api/v1/partners/", include("partners.urls")),
    path("api/v1/items/", include("items.urls")),
    path("api/v1/units/", include("items.unit_urls")),
    path("api/v1/account-groups/", include("accounts.urls")),
    path("api/v1/ledgers/", include("accounts.ledger_urls")),
    path("api/v1/purchases/", include("purchases.urls")),
    path("api/v1/payments/", include("payments.urls")),
    path("api/v1/accounting/", include("accounting.urls")),
    path("api/v1/activity-logs/", include("activity_logs.urls")),
    path("api/v1/sales/", include("sales.urls")),
    path("api/v1/receipts/", include("receipts.urls")),
    path("api/v1/dashboard/", include("dashboard.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]
