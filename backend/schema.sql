-- VIMS normalized schema, version 1.
-- The Python initializer controls the transaction and schema version.

CREATE TABLE categories (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL COLLATE NOCASE UNIQUE CHECK (length(trim(name)) > 0)
);

CREATE TABLE variants (
    id INTEGER PRIMARY KEY,
    category_id INTEGER NOT NULL REFERENCES categories(id),
    label TEXT NOT NULL COLLATE NOCASE CHECK (length(trim(label)) > 0),
    sort_order INTEGER NOT NULL DEFAULT 0
        CHECK (typeof(sort_order) = 'integer' AND sort_order >= 0),
    UNIQUE (category_id, label),
    UNIQUE (id, category_id)
);

CREATE TABLE pricing_groups (
    id INTEGER PRIMARY KEY,
    category_id INTEGER NOT NULL REFERENCES categories(id),
    name TEXT NOT NULL COLLATE NOCASE CHECK (length(trim(name)) > 0),
    UNIQUE (category_id, name),
    UNIQUE (id, category_id)
);

-- The category_id in this table ensures both parents belong to the same category.
-- A missing price row means the price has not been configured, not that it is free.
CREATE TABLE variant_prices (
    pricing_group_id INTEGER NOT NULL,
    variant_id INTEGER NOT NULL,
    category_id INTEGER NOT NULL,
    price_cents INTEGER NOT NULL
        CHECK (typeof(price_cents) = 'integer' AND price_cents >= 0),
    PRIMARY KEY (pricing_group_id, variant_id),
    FOREIGN KEY (pricing_group_id, category_id)
        REFERENCES pricing_groups(id, category_id),
    FOREIGN KEY (variant_id, category_id)
        REFERENCES variants(id, category_id)
);

-- Names are intentionally not unique: similar artwork may be distinct.
CREATE TABLE designs (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

-- Store a filename, not the image bytes. Use unique generated filenames later.
CREATE TABLE design_images (
    id INTEGER PRIMARY KEY,
    design_id INTEGER NOT NULL REFERENCES designs(id) ON DELETE CASCADE,
    filename TEXT NOT NULL UNIQUE CHECK (length(trim(filename)) > 0)
);

-- A product has one category, one pricing group, and an optional color.
-- Clothing color will be required by the application; accessories may not need it.
CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    category_id INTEGER NOT NULL REFERENCES categories(id),
    pricing_group_id INTEGER NOT NULL,
    display_name TEXT NOT NULL CHECK (length(trim(display_name)) > 0),
    color TEXT COLLATE NOCASE CHECK (color IS NULL OR length(trim(color)) > 0),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (id, category_id),
    FOREIGN KEY (pricing_group_id, category_id)
        REFERENCES pricing_groups(id, category_id)
);

-- One design per placement for now; the same design can be reused on many products.
CREATE TABLE product_designs (
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    design_id INTEGER NOT NULL REFERENCES designs(id),
    placement TEXT NOT NULL DEFAULT 'front' COLLATE NOCASE
        CHECK (length(trim(placement)) > 0),
    PRIMARY KEY (product_id, placement)
);

-- An absent row means the variant is not offered; NULL means unknown quantity.
-- category_id is intentionally repeated to enforce compatible product and variant IDs.
CREATE TABLE inventory (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL,
    variant_id INTEGER NOT NULL,
    category_id INTEGER NOT NULL,
    quantity INTEGER DEFAULT NULL
        CHECK (quantity IS NULL OR (typeof(quantity) = 'integer' AND quantity >= 0)),
    last_updated TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    out_of_stock_since TEXT,
    UNIQUE (product_id, variant_id),
    FOREIGN KEY (product_id, category_id)
        REFERENCES products(id, category_id) ON DELETE CASCADE,
    FOREIGN KEY (variant_id, category_id)
        REFERENCES variants(id, category_id)
);

-- Keep timestamps in UTC. These triggers manage stock transitions automatically.
CREATE TRIGGER inventory_insert_stock_timestamp
AFTER INSERT ON inventory
BEGIN
    UPDATE inventory
    SET out_of_stock_since = CASE WHEN NEW.quantity = 0 THEN NEW.last_updated ELSE NULL END
    WHERE id = NEW.id;
END;

CREATE TRIGGER inventory_update_stock_timestamp
AFTER UPDATE OF quantity ON inventory
WHEN OLD.quantity IS NOT NEW.quantity
BEGIN
    UPDATE inventory
    SET last_updated = strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
        out_of_stock_since = CASE WHEN NEW.quantity = 0
            THEN strftime('%Y-%m-%dT%H:%M:%fZ', 'now') ELSE NULL END
    WHERE id = NEW.id;
END;

CREATE INDEX idx_design_images_design ON design_images(design_id);
CREATE INDEX idx_product_designs_design ON product_designs(design_id);
CREATE INDEX idx_products_pricing_group ON products(pricing_group_id, category_id);
CREATE INDEX idx_inventory_variant ON inventory(variant_id, category_id);
CREATE INDEX idx_variant_prices_variant ON variant_prices(variant_id, category_id);
CREATE INDEX idx_inventory_missing ON inventory(out_of_stock_since DESC) WHERE quantity = 0;
