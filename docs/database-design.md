## Database Design — Requirements and Decisions

### Objective

Design a normalized SQLite database that supports current shirt inventory requirements and future merchandise categories without requiring schema changes for each new category or size.

### Confirmed Requirements

- Artwork may be shared across multiple merchandise categories.
- Products may contain multiple designs, including front and back artwork.
- Merchandise colors must be tracked separately.
- Pricing must support multiple pricing groups within a category.
- Prices may vary by size.
- Categories must support configurable variants, including merchandise without clothing sizes.
- Unknown quantities must be represented by NULL.
- Confirmed out-of-stock quantities must be represented by zero.
- Inventory will initially be tracked as total quantities rather than by storage location.
- Similar or duplicate designs must not be automatically merged.
- Future category and pricing management should be accessible through the frontend.

### Proposed Tables

- designs
- design_images
- categories
- variants
- pricing_groups
- variant_prices
- products
- product_designs
- inventory

### Data Integrity Requirements

- Primary and foreign key constraints.
- Unique product–variant inventory records.
- Valid category, variant, and pricing group relationships.
- Nonnegative integer inventory quantities.
- Prices stored as integer cents.
- Transactions for related database operations.
- Separate timestamps for inventory updates and confirmed stock shortages.

### Scope

The initial implementation will preserve core inventory functionality. Advanced category management, transaction history, automatic duplicate detection, storage location tracking, and image recognition will be implemented in later iterations.

### Acceptance Criteria

- Database relationships and table responsibilities are documented.
- Shared artwork and separate product colors are supported.
- Multiple pricing groups and size-dependent pricing are supported.
- New merchandise categories can be represented without modifying the schema.
- Unknown, out-of-stock, and unavailable variants can be distinguished.
- The proposed design is ready for implementation in issue #92.

## Schema Version 1 — Implementation

### Database Files

The normalized database is stored in `database/inventory_v2.db`. The original database remains isolated during the transition to the new architecture.

The database schema is defined in `backend/schema.sql`, while database connections, initialization, version checking, and initial catalog population are handled by `backend/inventory_database.py`.

### Initial Configuration

| Category | Pricing group | S–XL | XXL | XXXL |
|---|---|---:|---:|---:|
| Adult shirt | Standard | $10 | $15 | $20 |
| Adult shirt | Premium | $15 | $18 | $20 |
| Hoodie | Standard | $30 | $30 | $35 |
| Embroidered shirt | Standard | $25 | $25 | $25 |

Child shirts are initially priced at $10 for all configured sizes.

The initial database contains four categories, 25 category variants, five pricing groups, and 31 variant prices.

### Integrity Controls

- Primary keys uniquely identify records.
- Foreign keys enforce valid relationships.
- Composite foreign keys enforce category consistency.
- Unique constraints prevent conflicting inventory records.
- Check constraints reject invalid quantities and prices.
- Transactions prevent partial database initialization.
- Schema version checking prevents accidental initialization of incompatible databases.
- SQL triggers automatically maintain stock update and out-of-stock timestamps.

### Inventory States

- Positive integer: known available quantity.
- Zero: confirmed out of stock.
- NULL: unknown quantity.
- No inventory record for a variant: variant not offered.

### Testing

Automated database tests are implemented in `tests/test_database.py` using Python's built-in unittest module.

The tests cover initialization, pricing, data integrity, shared artwork, stock timestamps, category expansion, and transaction rollback.

### Local Verification Results

The schema version 1 implementation was verified using Python 3.14.4 and SQLite 3.50.4 on Windows.

All 10 automated database tests passed in 0.182 seconds, with no failures or errors.

The initial merchandise configuration matched all expected record counts. The database supports category expansion, shared artwork, separate product colors, size-dependent pricing, and distinct inventory states without requiring changes to the existing table structure.

The database implementation is considered verified independently of the Flask application. API integration and application-level regression testing remain pending.

### Deferred Work

Backend API integration, frontend integration, image file management, category management, duplicate detection, and image recognition remain separate development tasks.