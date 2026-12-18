from decimal import Decimal

from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from accounting.models import JournalEntry
from accounting.services import get_supplier_outstanding
from partners.models import BusinessPartner
from receipts.models import Receipt
from sales.models import Sale

ZERO = Decimal("0.0000")


def dashboard_summary(company):
    today = timezone.localdate()
    posted_sales = Sale.objects.filter(company=company, status=Sale.Status.POSTED)
    credit = posted_sales.filter(payment_method=Sale.PaymentMethod.CREDIT)
    receipts = Receipt.objects.filter(company=company, status=Receipt.Status.POSTED)
    customers = BusinessPartner.objects.filter(company=company, partner_type__in=["CUSTOMER", "BOTH"])
    opening = sum((p.opening_balance if p.balance_type == "DEBIT" else -p.opening_balance for p in customers), ZERO)
    credit_total = credit.aggregate(n=Sum("total"))["n"] or ZERO
    received = receipts.aggregate(n=Sum("amount"))["n"] or ZERO
    monthly = posted_sales.filter(sale_date__year__in=[today.year - 1, today.year]).annotate(month=TruncMonth("sale_date")).values("month").annotate(total=Sum("total"))
    totals = {(row["month"].year, row["month"].month): row["total"] for row in monthly}
    recent = JournalEntry.objects.filter(company=company).order_by("-created_at")[:10]
    return {
        "receivables": str(opening + credit_total - received),
        "supplier_outstanding": str(sum((r["outstanding"] for r in get_supplier_outstanding(company=company)), ZERO)),
        "credit_sales": str(credit_total),
        "posted_receipts": str(received),
        "sales_comparison": [{"month": month, "current": str(totals.get((today.year, month), ZERO)),
                              "previous": str(totals.get((today.year - 1, month), ZERO))} for month in range(1, 13)],
        "years": [today.year, today.year - 1],
        "recent_activity": [{"id": str(e.pk), "number": e.entry_number, "description": e.description,
                             "date": str(e.entry_date), "type": e.entry_type} for e in recent],
    }
