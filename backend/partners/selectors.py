"""Reusable company-scoped read queries (selectors) for Business Partners."""

import uuid
from typing import Optional
from django.db.models import QuerySet

from .models import BusinessPartner


def get_company_partners(*, company) -> QuerySet[BusinessPartner]:
    """Return all BusinessPartners belonging to the given company."""
    return BusinessPartner.objects.select_related("company").filter(company=company).order_by("name")


def get_company_partner_by_id(
    *,
    company,
    partner_id: uuid.UUID,
) -> Optional[BusinessPartner]:
    """Return a single BusinessPartner scoped strictly to the given company."""
    return get_company_partners(company=company).filter(id=partner_id).first()


def get_active_customers(*, company) -> QuerySet[BusinessPartner]:
    """Return active partners eligible for Sales & Receipts (CUSTOMER or BOTH)."""
    return get_company_partners(company=company).filter(
        is_active=True,
        partner_type__in=[
            BusinessPartner.PartnerType.CUSTOMER,
            BusinessPartner.PartnerType.BOTH,
        ],
    )


def get_active_suppliers(*, company) -> QuerySet[BusinessPartner]:
    """Return active partners eligible for Purchases & Payments (SUPPLIER or BOTH)."""
    return get_company_partners(company=company).filter(
        is_active=True,
        partner_type__in=[
            BusinessPartner.PartnerType.SUPPLIER,
            BusinessPartner.PartnerType.BOTH,
        ],
    )
