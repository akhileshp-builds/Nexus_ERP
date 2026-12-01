from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import BusinessPartnerViewSet

router = DefaultRouter()
router.register("", BusinessPartnerViewSet, basename="partner")

urlpatterns = [
    path("", include(router.urls)),
]
