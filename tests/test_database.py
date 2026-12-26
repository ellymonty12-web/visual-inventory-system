"""Database tests for VIMS. All tests use disposable SQLite files."""

import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend import inventory_database as db


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "test.db"
        db.init_db(self.path)
        self.conn = db.connect(self.path)
        self.addCleanup(self.conn.close)
        self.adult = self.category("Adult shirt")
        self.child = self.category("Child shirt")
        self.standard = self.group(self.adult, "Standard")
        self.small = self.variant(self.adult, "S")
        self.medium = self.variant(self.adult, "M")

    def category(self, name):
        return self.conn.execute(
            "SELECT id FROM categories WHERE name = ?", (name,)
        ).fetchone()[0]

    def group(self, category_id, name):
        return self.conn.execute(
            "SELECT id FROM pricing_groups WHERE category_id = ? AND name = ?",
            (category_id, name),
        ).fetchone()[0]

    def variant(self, category_id, label):
        return self.conn.execute(
            "SELECT id FROM variants WHERE category_id = ? AND label = ?",
            (category_id, label),
        ).fetchone()[0]

    def product(self, color="Black"):
        return self.conn.execute(
            """INSERT INTO products(category_id, pricing_group_id, display_name, color)
               VALUES (?, ?, 'Eagle', ?)""",
            (self.adult, self.standard, color),
        ).lastrowid

    def stock(self, product_id, variant_id, quantity):
        return self.conn.execute(
            """INSERT INTO inventory(product_id, variant_id, category_id, quantity)
               VALUES (?, ?, ?, ?)""",
            (product_id, variant_id, self.adult, quantity),
        ).lastrowid

    def stock_row(self, stock_id):
        return self.conn.execute(
            "SELECT * FROM inventory WHERE id = ?", (stock_id,)
        ).fetchone()

    def test_seed_catalog_and_prices(self):
        for table, expected in {"categories": 4, "variants": 25,
                                "pricing_groups": 5, "variant_prices": 31,
                                "products": 0, "inventory": 0}.items():
            self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0], expected)
        rows = self.conn.execute("""
            SELECT c.name, g.name, v.label, p.price_cents
            FROM variant_prices p
            JOIN categories c ON c.id = p.category_id
            JOIN pricing_groups g ON g.id = p.pricing_group_id
            JOIN variants v ON v.id = p.variant_id
        """)
        actual = {(r[0], r[1], r[2]): r[3] for r in rows}
        expected = {}
        adult = ("S", "M", "L", "XL", "XXL", "XXXL")
        child = ("6M", "12M", "24M", "S", "M", "L", "XL")
        for category, group, sizes, prices in (
            ("Adult shirt", "Standard", adult, (1000, 1000, 1000, 1000, 1500, 2000)),
            ("Adult shirt", "Premium", adult, (1500, 1500, 1500, 1500, 1800, 2000)),
            ("Hoodie", "Standard", adult, (3000, 3000, 3000, 3000, 3000, 3500)),
            ("Embroidered shirt", "Standard", adult, (2500,) * 6),
            ("Child shirt", "Standard", child, (1000,) * 7),
        ):
            expected.update({(category, group, s): p for s, p in zip(sizes, prices)})
        self.assertEqual(actual, expected)
        self.assertEqual(self.conn.execute("PRAGMA user_version").fetchone()[0], 1)
        self.assertEqual(self.conn.execute("PRAGMA foreign_keys").fetchone()[0], 1)
        self.assertEqual(self.conn.execute("PRAGMA integrity_check").fetchone()[0], "ok")
        self.assertEqual(self.conn.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_reinitialization_preserves_data_and_edited_prices(self):
        product = self.product()
        self.stock(product, self.small, 7)
        self.conn.execute("UPDATE variant_prices SET price_cents = 1200 WHERE pricing_group_id = ? AND variant_id = ?",
                          (self.standard, self.small))
        self.conn.commit()
        db.init_db(self.path)
        self.assertEqual(self.conn.execute("SELECT quantity FROM inventory").fetchone()[0], 7)
        self.assertEqual(self.conn.execute("SELECT price_cents FROM variant_prices WHERE pricing_group_id = ? AND variant_id = ?",
                                           (self.standard, self.small)).fetchone()[0], 1200)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0], 4)

    def test_unknown_zero_and_not_offered(self):
        product = self.product()
        unknown = self.stock(product, self.small, None)
        zero = self.stock(product, self.medium, 0)
        self.assertIsNone(self.stock_row(unknown)["quantity"])
        self.assertIsNone(self.stock_row(unknown)["out_of_stock_since"])
        self.assertEqual(self.stock_row(zero)["quantity"], 0)
        self.assertIsNotNone(self.stock_row(zero)["out_of_stock_since"])
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM inventory WHERE quantity = 0").fetchone()[0], 1)
        self.assertIsNone(self.conn.execute("SELECT id FROM inventory WHERE product_id = ? AND variant_id = ?",
                                            (product, self.variant(self.adult, "L"))).fetchone())

    def test_stock_timestamp_transitions(self):
        stock_id = self.stock(self.product(), self.small, 3)
        self.conn.execute("UPDATE inventory SET quantity = 0 WHERE id = ?", (stock_id,))
        row = self.stock_row(stock_id)
        self.assertIsNotNone(row["out_of_stock_since"])
        self.assertEqual(row["last_updated"], row["out_of_stock_since"])
        # Use a fixed old timestamp so the test can detect unintended changes
        # without sleeping or relying on clock precision.
        old = "2020-01-01T00:00:00.000Z"
        self.conn.execute("UPDATE inventory SET last_updated = ?, out_of_stock_since = ? WHERE id = ?",
                          (old, old, stock_id))
        self.conn.execute("UPDATE inventory SET quantity = 0 WHERE id = ?", (stock_id,))
        self.assertEqual(self.stock_row(stock_id)["out_of_stock_since"], old)
        self.assertEqual(self.stock_row(stock_id)["last_updated"], old)
        self.conn.execute("UPDATE inventory SET quantity = 5 WHERE id = ?", (stock_id,))
        self.assertIsNone(self.stock_row(stock_id)["out_of_stock_since"])
        self.assertNotEqual(self.stock_row(stock_id)["last_updated"], old)
        self.conn.execute("UPDATE inventory SET quantity = NULL WHERE id = ?", (stock_id,))
        self.conn.execute("UPDATE inventory SET quantity = 0 WHERE id = ?", (stock_id,))
        self.assertIsNotNone(self.stock_row(stock_id)["out_of_stock_since"])
        self.conn.execute("UPDATE inventory SET quantity = NULL WHERE id = ?", (stock_id,))
        self.assertIsNone(self.stock_row(stock_id)["out_of_stock_since"])

    def test_invalid_quantities_and_duplicate_stock(self):
        product = self.product()
        for invalid in (-1, 2.5, "unknown"):
            with self.subTest(invalid=invalid), self.assertRaises(sqlite3.IntegrityError):
                self.stock(product, self.small, invalid)
        self.stock(product, self.small, 1)
        with self.assertRaises(sqlite3.IntegrityError):
            self.stock(product, self.small, 2)
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("UPDATE inventory SET quantity = -2")

    def test_category_consistency_and_foreign_keys(self):
        product = self.product()
        child_variant = self.variant(self.child, "6M")
        child_group = self.group(self.child, "Standard")
        with self.assertRaises(sqlite3.IntegrityError):
            self.stock(product, child_variant, 1)
        with self.assertRaises(sqlite3.IntegrityError):
            self.stock(999999, self.small, 1)
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("INSERT INTO products(category_id, pricing_group_id, display_name) VALUES (?, ?, 'Invalid')",
                              (self.adult, child_group))
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("INSERT INTO variant_prices(pricing_group_id, variant_id, category_id, price_cents) VALUES (?, ?, ?, 100)",
                              (self.standard, child_variant, self.adult))
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("UPDATE variant_prices SET price_cents = -1")
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("UPDATE variant_prices SET price_cents = 1.5")
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("INSERT INTO variants(category_id, label) VALUES (?, 's')", (self.adult,))

    def test_shared_artwork_and_separate_colors(self):
        front = self.conn.execute("INSERT INTO designs(name) VALUES ('Eagle')").lastrowid
        back = self.conn.execute("INSERT INTO designs(name) VALUES ('Mountain')").lastrowid
        black, white = self.product(), self.product("White")
        for product, design, placement in ((black, front, "front"), (white, front, "front"), (black, back, "back")):
            self.conn.execute("INSERT INTO product_designs(product_id, design_id, placement) VALUES (?, ?, ?)",
                              (product, design, placement))
        for filename in ("ref1.jpg", "ref2.jpg"):
            self.conn.execute("INSERT INTO design_images(design_id, filename) VALUES (?, ?)", (front, filename))
        self.stock(black, self.small, 4)
        self.stock(white, self.small, 2)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM product_designs WHERE design_id = ?", (front,)).fetchone()[0], 2)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM product_designs WHERE product_id = ?", (black,)).fetchone()[0], 2)
        self.assertEqual([r[0] for r in self.conn.execute("SELECT quantity FROM inventory ORDER BY product_id")], [4, 2])
        self.conn.execute("DELETE FROM products WHERE id = ?", (black,))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM inventory").fetchone()[0], 1)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM product_designs").fetchone()[0], 1)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM design_images").fetchone()[0], 2)
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("DELETE FROM designs WHERE id = ?", (front,))

    def test_new_category_without_schema_change(self):
        category = self.conn.execute("INSERT INTO categories(name) VALUES ('Pin')").lastrowid
        variant = self.conn.execute("INSERT INTO variants(category_id, label) VALUES (?, 'Standard')", (category,)).lastrowid
        group = self.conn.execute("INSERT INTO pricing_groups(category_id, name) VALUES (?, 'Standard')", (category,)).lastrowid
        # Fictional price for test purposes only; not a production seed.
        self.conn.execute("INSERT INTO variant_prices VALUES (?, ?, ?, 500)", (group, variant, category))
        product = self.conn.execute("INSERT INTO products(category_id, pricing_group_id, display_name) VALUES (?, ?, 'Test pin')",
                                    (category, group)).lastrowid
        self.conn.execute("INSERT INTO inventory(product_id, variant_id, category_id, quantity) VALUES (?, ?, ?, 12)",
                          (product, variant, category))
        self.assertEqual(self.conn.execute("SELECT quantity FROM inventory WHERE product_id = ?", (product,)).fetchone()[0], 12)
        self.assertEqual(self.conn.execute("PRAGMA user_version").fetchone()[0], 1)

    def test_refuses_legacy_and_unknown_version(self):
        path = Path(self.temp.name) / "legacy.db"
        with sqlite3.connect(path) as conn:
            conn.execute("CREATE TABLE shirts(id INTEGER PRIMARY KEY)")
        conn.close()
        with self.assertRaises(RuntimeError):
            db.init_db(path)
        with sqlite3.connect(path) as conn:
            self.assertEqual(conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchone()[0], "shirts")
            conn.execute("PRAGMA user_version = 99")
        conn.close()
        with self.assertRaises(RuntimeError):
            db.init_db(path)

    def test_initialization_rolls_back_on_failure(self):
        path = Path(self.temp.name) / "failed.db"
        with patch.object(db, "seed_catalog", side_effect=RuntimeError("simulated seed failure")):
            with self.assertRaises(RuntimeError):
                db.init_db(path)
        with sqlite3.connect(path) as conn:
            self.assertEqual(conn.execute("PRAGMA user_version").fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE type = 'table'").fetchone()[0], 0)
        conn.close()
        db.init_db(path)


if __name__ == "__main__":
    unittest.main()
