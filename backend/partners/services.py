"""Reusable business logic services for the Business Partners module."""

from typing import Optional
from django.db import transaction

from activity_logs.services import log_activity

from .models import BusinessPartner

PARTNER_CODE_PREFIXES = {
    BusinessPartner.PartnerType.CUSTOMER: "CUST-",
    BusinessPartner.PartnerType.SUPPLIER: "SPLR-",
    BusinessPartner.PartnerType.BOTH: "PRTN-",
}


def generate_next_partner_code(*, company, partner_type: str) -> str:
    """Return the next sequential partner_code (e.g. CUST-001, SPLR-001) for a company."""
    prefix = PARTNER_CODE_PREFIXES.get(partner_type, "PRTN-")
    existing_codes = BusinessPartner.objects.filter(
        company=company,
        partner_code__istartswith=prefix,
    ).values_list("partner_code", flat=True)
    max_seq = 0
    prefix_len = len(prefix)
    for code in existing_codes:
        suffix = code[prefix_len:]
        if suffix.isdigit():
            max_seq = max(max_seq, int(suffix))
    return f"{prefix}{max_seq + 1:03d}"


@transaction.atomic
def create_partner(
    *,
    company,
    user,
    validated_data: dict,
    ip_address: Optional[str] = None,
) -> BusinessPartner:
    """Create a BusinessPartner under the active company and record an activity log."""
    partner = BusinessPartner.objects.create(company=company, **validated_data)
    log_activity(
        user=user,
        company=company,
        action="PARTNER_CREATED",
        module="partners",
        description=f"Created {partner.partner_type} partner '{partner.name}' ({partner.partner_code})",
        entity_type="BusinessPartner",
        entity_id=partner.id,
        ip_address=ip_address,
    )
    return partner


@transaction.atomic
def update_partner(
    *,
    partner: BusinessPartner,
    user,
    validated_data: dict,
    ip_address: Optional[str] = None,
) -> BusinessPartner:
    """Update BusinessPartner fields and record an activity log."""
    for field, value in validated_data.items():
        setattr(partner, field, value)
    partner.save()
    log_activity(
        user=user,
        company=partner.company,
        action="PARTNER_UPDATED",
        module="partners",
        description=f"Updated partner '{partner.name}' ({partner.partner_code})",
        entity_type="BusinessPartner",
        entity_id=partner.id,
        ip_address=ip_address,
    )
    return partner


@transaction.atomic
def set_partner_active_status(
    *,
    partner: BusinessPartner,
    user,
    is_active: bool,
    ip_address: Optional[str] = None,
) -> BusinessPartner:
    """Activate or soft-deactivate a BusinessPartner without deleting historical records."""
    partner.is_active = is_active
    partner.save(update_fields=["is_active", "updated_at"])
    action = "PARTNER_ACTIVATED" if is_active else "PARTNER_DEACTIVATED"
    verb = "Activated" if is_active else "Deactivated"
    log_activity(
        user=user,
        company=partner.company,
        action=action,
        module="partners",
        description=f"{verb} partner '{partner.name}' ({partner.partner_code})",
        entity_type="BusinessPartner",
        entity_id=partner.id,
        ip_address=ip_address,
    )
    return partner
