"""Permissions for Business Partners, reusing company-level RBAC."""

from companies.permissions import CanManagePartners

__all__ = ["CanManagePartners"]
