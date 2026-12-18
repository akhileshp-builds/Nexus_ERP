from companies.models import CompanyUser
from companies.permissions import HasActiveCompanyMembership


class CanViewAccounting(HasActiveCompanyMembership):
    """Active members may read their company's journals and supplier balances."""


class CanPostAccounting(HasActiveCompanyMembership):
    """Only Admin and Accountant roles may post or reverse accounting transactions."""

    allowed_roles = (CompanyUser.Role.ADMIN, CompanyUser.Role.ACCOUNTANT)
