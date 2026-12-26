"""Initialize and connect to the normalized VIMS database (issue #92).

The legacy database.py and inventory.db are deliberately left untouched until
Flask is refactored. Only this module should open inventory_v2.db for now.
"""

import sqlite3
from contextlib import closing
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR.parent / "database" / "inventory_v2.db"
SCHEMA_PATH = BASE_DIR / "schema.sql"
SCHEMA_VERSION = 1

# All prices are integer cents. Size order follows the original UI.
ADULT_SIZES = ("S", "M", "L", "XL", "XXL", "XXXL")
CHILD_SIZES = ("6M", "12M", "24M", "S", "M", "L", "XL")

# category, variants, and pricing groups (group name -> prices in size order)
INITIAL_CATALOG = (
    ("Adult shirt", ADULT_SIZES, {
        "Standard": (1000, 1000, 1000, 1000, 1500, 2000),
        "Premium": (1500, 1500, 1500, 1500, 1800, 2000),
    }),
    ("Hoodie", ADULT_SIZES, {
        "Standard": (3000, 3000, 3000, 3000, 3000, 3500),
    }),
    ("Embroidered shirt", ADULT_SIZES, {
        "Standard": (2500,) * len(ADULT_SIZES),
    }),
    ("Child shirt", CHILD_SIZES, {
        "Standard": (1000,) * len(CHILD_SIZES),
    }),
)


def connect(db_path=DB_PATH):
    """Open a connection; callers must close it after use."""
    conn = sqlite3.connect(db_path, timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def seed_catalog(conn):
    """Insert initial categories, variants and prices into a new database."""
    for category, sizes, groups in INITIAL_CATALOG:
        category_id = conn.execute(
            "INSERT INTO categories(name) VALUES (?)", (category,)
        ).lastrowid

        variant_ids = []
        for order, size in enumerate(sizes):
            variant_id = conn.execute(
                "INSERT INTO variants(category_id, label, sort_order) VALUES (?, ?, ?)",
                (category_id, size, order),
            ).lastrowid
            variant_ids.append(variant_id)

        for group_name, prices in groups.items():
            if len(prices) != len(variant_ids):
                raise ValueError(f"Incomplete seed prices: {category}/{group_name}")
            group_id = conn.execute(
                "INSERT INTO pricing_groups(category_id, name) VALUES (?, ?)",
                (category_id, group_name),
            ).lastrowid
            conn.executemany(
                """INSERT INTO variant_prices
                   (pricing_group_id, variant_id, category_id, price_cents)
                   VALUES (?, ?, ?, ?)""",
                [(group_id, vid, category_id, price)
                 for vid, price in zip(variant_ids, prices)],
            )


def init_db(db_path=DB_PATH):
    """Create schema version 1 once, without resetting existing data or prices."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with closing(connect(path)) as conn:
        # Hold a write lock while checking and initializing the schema.
        # Execute complete SQL statements individually: executescript() would
        # implicitly commit an existing transaction in legacy transaction mode.
        conn.execute("BEGIN IMMEDIATE")
        try:
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            if version == SCHEMA_VERSION:
                conn.commit()
                return path
            if version != 0:
                raise RuntimeError(f"Unsupported database schema version: {version}")

            existing = conn.execute(
                "SELECT name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' LIMIT 1"
            ).fetchone()
            if existing is not None:
                raise RuntimeError("Refusing to initialize a nonempty unversioned database.")

            statement = ""
            for line in SCHEMA_PATH.read_text(encoding="utf-8").splitlines(keepends=True):
                # Ignore standalone comments and blank lines between statements.
                if not statement and (not line.strip() or line.lstrip().startswith("--")):
                    continue
                statement += line
                if sqlite3.complete_statement(statement):
                    conn.execute(statement)
                    statement = ""
            if statement.strip():
                raise RuntimeError("Incomplete SQL statement in schema.sql")

            seed_catalog(conn)
            conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    return path


if __name__ == "__main__":
    path = init_db()
    print(f"Database ready: {path}")
    with closing(connect(path)) as conn:
        print("Schema version:", conn.execute("PRAGMA user_version").fetchone()[0])
        for table in ("categories", "variants", "pricing_groups", "variant_prices", "products", "inventory"):
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            print(f"{table}: {count}")
