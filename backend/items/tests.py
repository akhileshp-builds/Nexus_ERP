from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase

from companies.models import Company

from .models import Item, Unit
from .serializers import ItemSerializer, UnitSerializer


class UnitAndItemModelTests(TestCase):
    def setUp(self):
        self.company_a = Company.objects.create(name="Company A")
        self.company_b = Company.objects.create(name="Company B")
        self.unit_a = Unit.objects.create(
            company=self.company_a,
            unit_name="Piece",
            symbol="pcs",
        )
        self.unit_b = Unit.objects.create(
            company=self.company_b,
            unit_name="Piece",
            symbol="pcs",
        )

    def test_unit_creation_and_duplicate_symbol_constraint(self):
        self.assertEqual(str(self.unit_a), "Piece (pcs)")
        with self.assertRaises(IntegrityError):
            Unit.objects.create(
                company=self.company_a,
                unit_name="Pieces",
                symbol="pcs",
            )

    def test_unit_clean_requires_name_and_symbol(self):
        unit = Unit(company=self.company_a, unit_name="  ", symbol="")
        with self.assertRaises(ValidationError) as ctx:
            unit.full_clean()
        self.assertIn("unit_name", ctx.exception.message_dict)
        self.assertIn("symbol", ctx.exception.message_dict)

    def test_item_creation_and_decimal_price(self):
        item = Item.objects.create(
            company=self.company_a,
            unit=self.unit_a,
            item_code="ITM-001",
            item_name="Wireless Mouse",
            base_price=Decimal("499.9500"),
        )
        self.assertEqual(item.base_price, Decimal("499.9500"))
        self.assertTrue(item.is_active)
        self.assertEqual(str(item), "ITM-001 - Wireless Mouse")

    def test_item_code_unique_per_company_and_allowed_across_companies(self):
        Item.objects.create(
            company=self.company_a,
            unit=self.unit_a,
            item_code="ITM-001",
            item_name="Mouse A",
        )
        item_b = Item.objects.create(
            company=self.company_b,
            unit=self.unit_b,
            item_code="ITM-001",
            item_name="Mouse B",
        )
        self.assertEqual(item_b.item_code, "ITM-001")

        with self.assertRaises(IntegrityError):
            Item.objects.create(
                company=self.company_a,
                unit=self.unit_a,
                item_code="ITM-001",
                item_name="Duplicate Mouse",
            )

    def test_item_clean_validates_cross_company_unit_and_negative_price(self):
        cross_item = Item(
            company=self.company_a,
            unit=self.unit_b,
            item_code="ITM-BAD",
            item_name="Cross Company Item",
            base_price=Decimal("10.0000"),
        )
        with self.assertRaises(ValidationError) as ctx:
            cross_item.full_clean()
        self.assertIn("unit", ctx.exception.message_dict)

        neg_item = Item(
            company=self.company_a,
            unit=self.unit_a,
            item_code="ITM-NEG",
            item_name="Negative Price Item",
            base_price=Decimal("-10.0000"),
        )
        with self.assertRaises(ValidationError) as ctx:
            neg_item.full_clean()
        self.assertIn("base_price", ctx.exception.message_dict)

    def test_serializers_validate_case_insensitive_codes_and_company_unit(self):
        Item.objects.create(
            company=self.company_a,
            unit=self.unit_a,
            item_code="ITM-001",
            item_name="Mouse",
        )
        unit_ser = UnitSerializer(
            data={"unit_name": "Pieces", "symbol": "PCS"},
            context={"company": self.company_a},
        )
        self.assertFalse(unit_ser.is_valid())
        self.assertIn("symbol", unit_ser.errors)

        item_ser = ItemSerializer(
            data={
                "item_code": "itm-001",
                "item_name": "Dup Item",
                "unit": str(self.unit_b.id),
                "base_price": "10.0000",
            },
            context={"company": self.company_a},
        )
        self.assertFalse(item_ser.is_valid())
        self.assertIn("item_code", item_ser.errors)
        self.assertIn("unit", item_ser.errors)
