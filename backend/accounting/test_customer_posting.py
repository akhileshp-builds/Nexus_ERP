from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.exceptions import ValidationError

from accounts.models import AccountGroup, Ledger
from companies.models import Company
from partners.models import BusinessPartner
from receipts.models import Receipt, ReceiptAllocation
from sales.models import Sale
from .customer_services import post_receipt, post_sale, reverse_customer_transaction


class CustomerPostingTests(TestCase):
    def setUp(self):
        self.company = Company.objects.create(name="Customer accounting")
        self.user = get_user_model().objects.create_user(email="posting@example.test", username="posting")
        def ledger(code, kind):
            group = AccountGroup.objects.create(company=self.company, group_code=code, group_name=code, group_type=kind)
            return Ledger.objects.create(company=self.company, account_group=group, ledger_code=code, ledger_name=code)
        self.cash = ledger("cash", "Asset")
        self.ar = ledger("ar", "Asset")
        self.revenue = ledger("revenue", "Income")
        self.customer = BusinessPartner.objects.create(company=self.company, partner_code="C", name="Customer", partner_type="CUSTOMER", customer_ledger=self.ar)
        self.sale = Sale.objects.create(company=self.company, customer=self.customer, invoice_number="S1", sale_date="2026-12-01", payment_method="CREDIT", sales_ledger=self.revenue, total="100")

    def test_credit_sale_receipt_and_reversal(self):
        _, entry = post_sale(sale_id=self.sale.pk, company=self.company, user=self.user)
        self.assertEqual(entry.debit_total, entry.credit_total)
        receipt = Receipt.objects.create(company=self.company, customer=self.customer, ledger=self.cash, reference_number="R1", receipt_date="2026-12-02", method="CASH", amount="60")
        ReceiptAllocation.objects.create(receipt=receipt, sale=self.sale, amount="60")
        _, entry = post_receipt(receipt_id=receipt.pk, company=self.company, user=self.user)
        self.assertEqual(entry.debit_total, entry.credit_total)
        with self.assertRaises(ValidationError):
            reverse_customer_transaction(sale_id=self.sale.pk, company=self.company, user=self.user)
        reverse_customer_transaction(receipt_id=receipt.pk, company=self.company, user=self.user)
        reverse_customer_transaction(sale_id=self.sale.pk, company=self.company, user=self.user)
