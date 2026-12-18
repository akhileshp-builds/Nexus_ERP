# Generated for purchase invoices and their line items.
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
        ("items", "0001_initial"),
        ("partners", "0001_initial"),
    ]
    operations = [
        migrations.CreateModel(
            name="Purchase",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("invoice_number", models.CharField(max_length=100)),
                ("purchase_date", models.DateField()),
                ("payment_method", models.CharField(choices=[("CASH", "Cash"), ("BANK", "Bank"), ("CREDIT", "Credit")], max_length=10)),
                ("subtotal", models.DecimalField(decimal_places=4, default=decimal.Decimal("0.0000"), max_digits=18)),
                ("total", models.DecimalField(decimal_places=4, default=decimal.Decimal("0.0000"), max_digits=18)),
                ("notes", models.TextField(blank=True, default="")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("company", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="purchases", to="companies.company")),
                ("payment_ledger", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="purchases", to="accounts.ledger")),
                ("supplier", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="purchases", to="partners.businesspartner")),
            ],
            options={"db_table": "purchases", "ordering": ["-purchase_date", "-created_at"]},
        ),
        migrations.CreateModel(
            name="PurchaseItem",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("quantity", models.DecimalField(decimal_places=4, max_digits=18, validators=[django.core.validators.MinValueValidator(decimal.Decimal("0.0001"))])),
                ("unit_price", models.DecimalField(decimal_places=4, max_digits=18, validators=[django.core.validators.MinValueValidator(decimal.Decimal("0.0000"))])),
                ("line_total", models.DecimalField(decimal_places=4, default=decimal.Decimal("0.0000"), max_digits=18)),
                ("item", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="purchase_lines", to="items.item")),
                ("purchase", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="lines", to="purchases.purchase")),
            ],
            options={"db_table": "purchase_items", "ordering": ["id"]},
        ),
        migrations.AddConstraint(
            model_name="purchase",
            constraint=models.UniqueConstraint(fields=("company", "invoice_number"), name="uq_purchases_company_invoice"),
        ),
        migrations.AddIndex(
            model_name="purchase",
            index=models.Index(fields=["company", "purchase_date"], name="idx_purchases_company_date"),
        ),
    ]
