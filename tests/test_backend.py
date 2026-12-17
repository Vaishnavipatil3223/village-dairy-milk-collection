"""Simple automated checks. Run from the project root:  python -m unittest discover tests -v
Tests use a temporary folder, so your real data/ files are never touched."""
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from backend import collection, farmers, pricing, reports, storage, validators


class DairyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        config.DATA_DIR = Path(self.temp.name)
        config.FARMERS_FILE = config.DATA_DIR / "farmers.csv"
        config.COLLECTION_FILE = config.DATA_DIR / "milk_collection.csv"
        storage.ensure_data_files()
        self.farmer = farmers.add_farmer("Test Farmer", "9999900001", "Shirur", "COW")
        self.today = date.today().isoformat()

    def tearDown(self):
        self.temp.cleanup()

    def test_rate_calculation(self):
        rate, quality = pricing.calculate_rate("COW", 4.0, 8.5)   # 22 + 12.75
        self.assertEqual((rate, quality), (34.75, "OK"))

    def test_low_quality_penalty(self):
        rate, quality = pricing.calculate_rate("COW", 2.5, 8.5)   # (13.75+12.75)*0.95
        self.assertEqual(quality, "LOW")
        self.assertEqual(rate, round(26.5 * 0.95, 2))

    def test_add_entry_and_amount(self):
        e = collection.add_entry(self.farmer["farmer_id"], self.today, "MORNING", 10, 4.0, 8.5)
        self.assertEqual(e["amount"], 347.5)

    def test_duplicate_entry_rejected(self):
        collection.add_entry(1, self.today, "MORNING", 10, 4.0, 8.5)
        with self.assertRaises(ValueError):
            collection.add_entry(1, self.today, "MORNING", 5, 4.0, 8.5)

    def test_validation(self):
        with self.assertRaises(ValueError):
            validators.validate_phone("123")
        with self.assertRaises(ValueError):
            validators.validate_litres(-5)
        with self.assertRaises(ValueError):
            validators.validate_date(date.today() + timedelta(days=1))
        with self.assertRaises(ValueError):
            farmers.add_farmer("Dup", "9999900001", "X", "COW")   # duplicate phone

    def test_delete_farmer_with_entries_blocked(self):
        collection.add_entry(1, self.today, "EVENING", 8, 4.0, 8.5)
        with self.assertRaises(ValueError):
            farmers.delete_farmer(1)
        collection.delete_entry(1)
        self.assertTrue(farmers.delete_farmer(1))

    def test_update_entry_recalculates(self):
        collection.add_entry(1, self.today, "MORNING", 10, 4.0, 8.5)
        collection.update_entry(1, 20, 4.0, 8.5)
        self.assertEqual(collection.get_entries()[0]["amount"], 695.0)

    def test_fortnight_and_statement(self):
        self.assertEqual(reports.get_fortnight(date(2026, 2, 20))[:2], ("2026-02-16", "2026-02-28"))
        self.assertEqual(reports.get_fortnight(date(2026, 12, 3))[:2], ("2026-12-01", "2026-12-15"))
        collection.add_entry(1, self.today, "MORNING", 10, 4.0, 8.5)
        collection.add_entry(1, self.today, "EVENING", 10, 4.0, 8.5)
        rows = reports.period_statements(self.today, self.today)
        self.assertEqual(rows[0]["total_litres"], 20.0)
        self.assertEqual(rows[0]["gross_amount"], 695.0)
        self.assertEqual(reports.net_payable(695.0, 100), 595.0)
        self.assertIn("NET PAYABLE", reports.payment_slip_text(self.farmer, self.today, self.today, 100))


if __name__ == "__main__":
    unittest.main()
