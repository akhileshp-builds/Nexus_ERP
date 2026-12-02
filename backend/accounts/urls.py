from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import AccountGroupViewSet

router = DefaultRouter()
router.register("", AccountGroupViewSet, basename="account-group")

urlpatterns = [
    path("", include(router.urls)),
]
