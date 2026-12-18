from rest_framework.permissions import SAFE_METHODS

from companies.models import CompanyUser
from companies.permissions import HasActiveCompanyMembership


class CanManagePayments(HasActiveCompanyMembership):
    """Every company member can read; Admin, Accountant, and Purchase can manage."""

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        if request.method in SAFE_METHODS:
            return True
        return request.company_membership.role in (
            CompanyUser.Role.ADMIN,
            CompanyUser.Role.ACCOUNTANT,
            CompanyUser.Role.PURCHASE,
        )
