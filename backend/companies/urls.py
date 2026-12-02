from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import CompanyUserViewSet, CompanyViewSet

company_router = DefaultRouter()
company_router.register("", CompanyViewSet, basename="company")

company_user_router = DefaultRouter()
company_user_router.register("", CompanyUserViewSet, basename="company-user")

urlpatterns = [
    path("companies/", include(company_router.urls)),
    path("company-users/", include(company_user_router.urls)),
]
