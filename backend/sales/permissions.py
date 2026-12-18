from rest_framework.permissions import SAFE_METHODS

from companies.models import CompanyUser
from companies.permissions import HasActiveCompanyMembership


class CanManageSales(HasActiveCompanyMembership):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        if request.method in SAFE_METHODS:
            return True
        return request.company_membership.role in (CompanyUser.Role.ADMIN, CompanyUser.Role.SALES)
