"""Reusable DRF RBAC permissions and active-company resolution."""

from rest_framework.permissions import SAFE_METHODS, BasePermission

from .models import CompanyUser
from .services import resolve_active_company_and_membership

ROLE_PERMISSIONS: dict[str, list[str]] = {
    CompanyUser.Role.ADMIN: [
        "company:view",
        "company:update",
        "company_users:manage",
        "partners:view",
        "partners:manage",
        "items:view",
        "items:manage",
        "account_groups:view",
        "account_groups:manage",
        "ledgers:view",
        "ledgers:manage",
        "activity_logs:view",
        "reports:view",
        "sales:view",
        "sales:create",
        "purchases:create",
        "purchases:view",
        "payments:create",
        "payments:view",
        "accounting:post",
        "accounting:view",
    ],
    CompanyUser.Role.ACCOUNTANT: [
        "company:view",
        "partners:view",
        "partners:manage",
        "items:view",
        "items:manage",
        "account_groups:view",
        "account_groups:manage",
        "ledgers:view",
        "ledgers:manage",
        "activity_logs:view",
        "reports:view",
        "sales:view",
        "accounting:post",
        "purchases:view",
        "payments:create",
        "payments:view",
        "accounting:view",
    ],
    CompanyUser.Role.SALES: [
        "company:view",
        "partners:view",
        "items:view",
        "account_groups:view",
        "ledgers:view",
        "sales:view",
        "sales:create",
        "purchases:view",
        "payments:view",
        "accounting:view",
    ],
    CompanyUser.Role.PURCHASE: [
        "company:view",
        "partners:view",
        "items:view",
        "account_groups:view",
        "ledgers:view",
        "sales:view",
        "purchases:create",
        "purchases:view",
        "payments:create",
        "payments:view",
        "accounting:view",
    ],
    CompanyUser.Role.VIEWER: [
        "company:view",
        "partners:view",
        "items:view",
        "account_groups:view",
        "ledgers:view",
        "sales:view",
        "purchases:view",
        "payments:view",
        "accounting:view",
        "sales:view",
    ],
}


def get_permissions_for_role(role: str) -> list[str]:
    return ROLE_PERMISSIONS.get(role, [])


class HasActiveCompanyMembership(BasePermission):
    """Attach request.active_company and request.company_membership after validation."""

    allowed_roles: tuple[str, ...] | None = None

    def has_permission(self, request, view) -> bool:
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated or not user.is_active:
            return False

        requested_company_id = request.headers.get("X-Company-ID")
        company, membership = resolve_active_company_and_membership(
            user,
            requested_company_id=requested_company_id,
        )
        request.active_company = company
        request.company_membership = membership

        if self.allowed_roles is not None:
            return membership.role in self.allowed_roles
        return True


class IsViewerOrAbove(HasActiveCompanyMembership):
    allowed_roles = (
        CompanyUser.Role.ADMIN,
        CompanyUser.Role.ACCOUNTANT,
        CompanyUser.Role.SALES,
        CompanyUser.Role.PURCHASE,
        CompanyUser.Role.VIEWER,
    )


class IsCompanyAdmin(HasActiveCompanyMembership):
    allowed_roles = (CompanyUser.Role.ADMIN,)


class IsAccountantOrAdmin(HasActiveCompanyMembership):
    allowed_roles = (
        CompanyUser.Role.ADMIN,
        CompanyUser.Role.ACCOUNTANT,
    )


class CanManagePartners(HasActiveCompanyMembership):
    """All active company members can view partners; Admin/Accountant can mutate."""

    def has_permission(self, request, view) -> bool:
        if not super().has_permission(request, view):
            return False
        if request.method in SAFE_METHODS:
            return True
        return request.company_membership.role in (
            CompanyUser.Role.ADMIN,
            CompanyUser.Role.ACCOUNTANT,
        )


class CanManageAccountGroups(HasActiveCompanyMembership):
    """All active company members can view account groups; Admin/Accountant can mutate."""

    def has_permission(self, request, view) -> bool:
        if not super().has_permission(request, view):
            return False
        if request.method in SAFE_METHODS:
            return True
        return request.company_membership.role in (
            CompanyUser.Role.ADMIN,
            CompanyUser.Role.ACCOUNTANT,
        )


class CanManageLedgers(HasActiveCompanyMembership):
    """All active company members can view ledgers; Admin/Accountant can mutate."""

    def has_permission(self, request, view) -> bool:
        if not super().has_permission(request, view):
            return False
        if request.method in SAFE_METHODS:
            return True
        return request.company_membership.role in (
            CompanyUser.Role.ADMIN,
            CompanyUser.Role.ACCOUNTANT,
        )


class CanManageItems(HasActiveCompanyMembership):
    """All active company members can view items and units; Admin/Accountant can mutate."""

    def has_permission(self, request, view) -> bool:
        if not super().has_permission(request, view):
            return False
        if request.method in SAFE_METHODS:
            return True
        return request.company_membership.role in (
            CompanyUser.Role.ADMIN,
            CompanyUser.Role.ACCOUNTANT,
        )
