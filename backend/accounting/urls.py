from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import JournalEntryViewSet, SupplierOutstandingView

router = DefaultRouter()
router.register("journal-entries", JournalEntryViewSet, basename="journal-entry")

urlpatterns = [
    path("supplier-outstanding/", SupplierOutstandingView.as_view(), name="supplier-outstanding"),
    path("", include(router.urls)),
]
