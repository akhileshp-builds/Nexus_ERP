import decimal
import django.core.validators
import django.db.models.deletion
import uuid
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        ("accounts", "0002_ledger_ledger_uq_ledgers_company_code"),
        ("companies", "0002_initial"),
        ("partners", "0001_initial"),
        ("purchases", "0001_initial"),
    ]
    operations = [
        migrations.CreateModel(
            name="Payment",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("payment_date", models.DateField()),
                ("payment_method", models.CharField(choices=[("CASH", "Cash"), ("BANK", "Bank")], max_length=10)),
                ("reference_number", models.CharField(max_length=100)),
                ("amount", models.DecimalField(decimal_places=4, max_digits=18, validators=[django.core.validators.MinValueValidator(decimal.Decimal("0.0001"))])),
                ("notes", models.TextField(blank=True, default="")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("company", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="payments", to="companies.company")),
                ("payment_ledger", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="supplier_payments", to="accounts.ledger")),
                ("supplier", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="supplier_payments", to="partners.businesspartner")),
            ],
            options={"db_table": "payments", "ordering": ["-payment_date", "-created_at"]},
        ),
        migrations.CreateModel(
            name="PaymentAllocation",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("amount", models.DecimalField(decimal_places=4, max_digits=18, validators=[django.core.validators.MinValueValidator(decimal.Decimal("0.0001"))])),
                ("payment", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="allocations", to="payments.payment")),
                ("purchase", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="payment_allocations", to="purchases.purchase")),
            ],
            options={"db_table": "payment_allocations"},
        ),
        migrations.AddConstraint(
            model_name="payment",
            constraint=models.UniqueConstraint(fields=("company", "reference_number"), name="uq_payments_company_reference"),
        ),
        migrations.AddIndex(
            model_name="payment",
            index=models.Index(fields=["company", "payment_date"], name="idx_payments_company_date"),
        ),
        migrations.AddConstraint(
            model_name="paymentallocation",
            constraint=models.UniqueConstraint(fields=("payment", "purchase"), name="uq_payment_allocations_payment_purchase"),
        ),
        migrations.AddIndex(
            model_name="paymentallocation",
            index=models.Index(fields=["purchase"], name="idx_pay_alloc_purchase"),
        ),
    ]
