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