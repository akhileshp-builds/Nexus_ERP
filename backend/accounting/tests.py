from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.exceptions import ValidationError

from accounts.models import AccountGroup, Ledger
from companies.models import Company
from partners.models import BusinessPartner
from payments.models import Payment, PaymentAllocation
from purchases.models import Purchase

from .models import JournalEntry
from .services import (
    create_journal_entry,
    get_supplier_outstanding,
    post_payment,
    post_purchase,
    reverse_payment,
    reverse_purchase,
)


class PurchasePaymentAccountingTests(TestCase):
    def setUp(self):
        self.company = Company.objects.create(name="Ledger Test Co")
        self.user = get_user_model().objects.create_user(
            email="accountant@example.com", password="test-password"
        )
        self.expense_ledger = self._create_ledger("Expense", "PUR", "Purchases")
        self.liability_ledger = self._create_ledger("Liability", "SUP", "Suppliers")
        self.bank_ledger = self._create_ledger("Asset", "BANK", "Bank")
        self.supplier = BusinessPartner.objects.create(
            company=self.company,
            partner_code="SUP-001",
            name="Supplier One",
            partner_type=BusinessPartner.PartnerType.SUPPLIER,
            supplier_ledger=self.liability_ledger,
            opening_balance=Decimal("10.0000"),
            balance_type=BusinessPartner.BalanceType.CREDIT,
        )

    def _create_ledger(self, group_type, code, name):
        group = AccountGroup.objects.create(
            company=self.company,
            group_code=f"{code}-GROUP",
            group_name=f"{name} Group",
            group_type=group_type,
        )
        return Ledger.objects.create(
            company=self.company,
            account_group=group,
            ledger_code=code,
            ledger_name=name,
        )

    def _create_credit_purchase(self, invoice_number="INV-001", total="100.0000"):
        return Purchase.objects.create(
            company=self.company,
            supplier=self.supplier,
            invoice_number=invoice_number,
            purchase_date=date(2026, 12, 1),
            payment_method=Purchase.PaymentMethod.CREDIT,
            purchase_ledger=self.expense_ledger,
            subtotal=Decimal(total),
            total=Decimal(total),
        )

    def _assert_balanced(self, entry):
        self.assertEqual(entry.debit_total, entry.credit_total)
        for line in entry.lines.all():
            self.assertNotEqual(bool(line.debit), bool(line.credit))

    def test_credit_purchase_and_allocated_payment_post_balanced_entries_and_balance(self):
        purchase = self._create_credit_purchase()
        posted_purchase, purchase_entry = post_purchase(
            purchase_id=purchase.pk, company=self.company, user=self.user
        )
        self.assertEqual(posted_purchase.status, Purchase.Status.POSTED)
        self._assert_balanced(purchase_entry)
        self.assertEqual(purchase_entry.lines.get(debit__gt=0).ledger, self.expense_ledger)
        self.assertEqual(purchase_entry.lines.get(credit__gt=0).ledger, self.liability_ledger)

        payment = Payment.objects.create(
            company=self.company,
            supplier=self.supplier,
            payment_date=date(2026, 12, 2),
            payment_method=Payment.PaymentMethod.BANK,
            payment_ledger=self.bank_ledger,
            reference_number="PAY-001",
            amount=Decimal("60.0000"),
        )
        PaymentAllocation.objects.create(
            payment=payment, purchase=purchase, amount=Decimal("60.0000")
        )
        posted_payment, payment_entry = post_payment(
            payment_id=payment.pk, company=self.company, user=self.user
        )
        self.assertEqual(posted_payment.status, Payment.Status.POSTED)
        self._assert_balanced(payment_entry)
        self.assertEqual(payment_entry.lines.get(debit__gt=0).ledger, self.liability_ledger)
        self.assertEqual(payment_entry.lines.get(credit__gt=0).ledger, self.bank_ledger)
        self.assertEqual(
            get_supplier_outstanding(company=self.company)[0]["outstanding"],
            Decimal("50.0000"),
        )

    def test_reversal_writes_opposite_entries_and_restores_supplier_balance(self):
        purchase = self._create_credit_purchase()
        _, purchase_entry = post_purchase(
            purchase_id=purchase.pk, company=self.company, user=self.user
        )
        payment = Payment.objects.create(
            company=self.company,
            supplier=self.supplier,
            payment_date=date(2026, 12, 2),
            payment_method=Payment.PaymentMethod.CASH,
            payment_ledger=self.bank_ledger,
            reference_number="PAY-002",
            amount=Decimal("100.0000"),
        )
        PaymentAllocation.objects.create(
            payment=payment, purchase=purchase, amount=Decimal("100.0000")
        )
        _, payment_entry = post_payment(
            payment_id=payment.pk, company=self.company, user=self.user
        )
        with self.assertRaises(ValidationError):
            reverse_purchase(purchase_id=purchase.pk, company=self.company, user=self.user)

        reversed_payment, payment_reversal = reverse_payment(
            payment_id=payment.pk, company=self.company, user=self.user
        )
        reversed_purchase, purchase_reversal = reverse_purchase(
            purchase_id=purchase.pk, company=self.company, user=self.user
        )
        self.assertEqual(reversed_payment.status, Payment.Status.REVERSED)
        self.assertEqual(reversed_purchase.status, Purchase.Status.REVERSED)
        self.assertEqual(payment_reversal.entry_type, JournalEntry.EntryType.REVERSAL)
        self.assertEqual(purchase_reversal.entry_type, JournalEntry.EntryType.REVERSAL)
        self._assert_balanced(payment_reversal)
        self._assert_balanced(purchase_reversal)
        original_purchase_line = purchase_entry.lines.get(debit__gt=0)
        reversed_purchase_line = purchase_reversal.lines.get(credit__gt=0)
        self.assertEqual(original_purchase_line.ledger_id, reversed_purchase_line.ledger_id)
        self.assertEqual(original_purchase_line.debit, reversed_purchase_line.credit)
        self.assertEqual(payment_entry.lines.get(debit__gt=0).debit,
                         payment_reversal.lines.get(credit__gt=0).credit)
        self.assertEqual(
            get_supplier_outstanding(company=self.company)[0]["outstanding"],
            Decimal("10.0000"),
        )

    def test_cash_purchase_posts_against_asset_and_unallocated_payment_is_an_advance(self):
        purchase = Purchase.objects.create(
            company=self.company,
            supplier=self.supplier,
            invoice_number="CASH-001",
            purchase_date=date(2026, 12, 3),
            payment_method=Purchase.PaymentMethod.BANK,
            payment_ledger=self.bank_ledger,
            purchase_ledger=self.expense_ledger,
            subtotal=Decimal("25.0000"),
            total=Decimal("25.0000"),
        )
        _, entry = post_purchase(purchase_id=purchase.pk, company=self.company, user=self.user)
        self._assert_balanced(entry)
        self.assertEqual(entry.lines.get(credit__gt=0).ledger, self.bank_ledger)
        self.assertEqual(
            get_supplier_outstanding(company=self.company)[0]["outstanding"],
            Decimal("10.0000"),
        )

        advance = Payment.objects.create(
            company=self.company,
            supplier=self.supplier,
            payment_date=date(2026, 12, 4),
            payment_method=Payment.PaymentMethod.BANK,
            payment_ledger=self.bank_ledger,
            reference_number="ADV-001",
            amount=Decimal("15.0000"),
        )
        post_payment(payment_id=advance.pk, company=self.company, user=self.user)
        self.assertEqual(
            get_supplier_outstanding(company=self.company)[0]["outstanding"],
            Decimal("-5.0000"),
        )

    def test_journal_entry_rejects_unbalanced_debits_and_credits(self):
        purchase = self._create_credit_purchase("INV-BAD")
        with self.assertRaises(ValidationError):
            create_journal_entry(
                company=self.company,
                entry_date=date(2026, 12, 5),
                description="Unbalanced attempt",
                lines=[
                    {"ledger": self.expense_ledger, "debit": Decimal("10.0000"), "credit": 0},
                    {"ledger": self.liability_ledger, "debit": 0, "credit": Decimal("9.0000")},
                ],
                user=self.user,
                source_purchase=purchase,
            )
        self.assertFalse(JournalEntry.objects.exists())
