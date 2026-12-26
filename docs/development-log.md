# VIMS Development Log

## Project Resumption - December 22, 2026

### Background

Development of VIMS is being resumes after a period of inactivity. The original Github repository and project board are being retained.

Sprints 1 through 5 were marked complete. Sprint 6 requires final verification and closeout.

### Current State

The application uses Python, Flask, SQLite, HTML, JavaScript, and Bootstrap.

Core inventory functionality was previously implemented, this includes image uploads, inventory browsing, editing, deleting, category selection, pricing, and mobile-oriented navigation.

Remote access through ngrok was tested using a laptop-hosted server and a phone connected through cell data.

Raspberry Pi deployment has not been completed yet.

The original local database was lost. It mainly contained test data. Development will continue with a redesigned database.

### Confirmed Requirements

- Maintain near-zero operating costs.
- Support mobile-first inventory management.
- Support shirts and expandable merchandise categories.
- Allow categories and applicable variants to be managed through the frontend.
- Distinguish unknown quantities (NULL) from confirmed out-of-stock quantities (0).
- Support future quick quantity adjustments.
- Provide a missing-items view prioritized by recent stock shortages.
- Support future full and partial artwork recognition.
- Support a small number of authorized users.
- Maintain stable application versions for weekend field testing.

### Development Decisions

- Retain the existing technology stack.
- Continue using GitHub Issues and Projects.
- Preserve previous sprint history.
- Introduce a normalized SQLite database.
- Use incremental, independently testable development tasks.
- Maintain lightweight development records for future LaTeX documentation.

### Next Steps

- Restore the local development environment.
- Establish baseline application behavior.
- Reconcile existing GitHub issues.
- Finalize the database design.
- Implement and test the redesigned application.

## Sprint 7 — Development Environment Recovery

**Date:** December 23, 2026

**Related issues:** #89, #90, #97

### Objectives

Restore the development environment and establish the current application baseline.

### Project Management

- Introduced a separate Sprint field in GitHub Projects.
- Added Ready and Testing workflow statuses.
- Created a Current Sprint view.
- Created nine Sprint 7 issues (#89–#97).
- Preserved previous sprint history and completed issues.

### Implementation and Testing

- Restored the project from the GitHub repository.
- Activated the Python virtual environment.
- Started the Flask application locally on port 3000.
- Verified that the frontend and upload navigation load successfully.
- Tested the inventory retrieval endpoint.

### Problems Identified

The inventory retrieval endpoint returns HTTP 500 because the initialized shirts table does not contain the last_updated column expected by the backend.

The database schema evolved through separate update scripts, but the original initialization logic was not updated to reflect the complete schema.

### Technical Decisions

- Proceed with a normalized SQLite database redesign.
- Do not migrate the unavailable original test database.
- Use GitHub Desktop for version control operations.
- Retain VS Code for application development.
- Preserve stable, testable versions for weekend field testing.
- Defer remote access until appropriate security controls are established.

### Remaining Work

- Finalize the normalized database design.
- Implement and test database initialization.
- Refactor backend inventory operations.
- Integrate the frontend with the redesigned database.

### Result

The development environment has been restored, and the database initialization problem has been reproduced. Full inventory functionality remains unverified.

## Sprint 7 — Database Requirements and Architecture

**Date:** December 24, 2026

**Related issues:** #91, #92

### Requirements Refinement

Additional inventory requirements were established concerning shared artwork, front and back designs, merchandise colors, variable pricing by size, expandable categories, and duplicate artwork handling.

Storage location tracking was deferred because merchandise is frequently moved between size-based boxes, unboxed stacks, and display areas.

### Architecture Decisions

The proposed normalized SQLite database was expanded to include separate pricing groups, variant prices, and product–design associations.

Prices will be stored as integer cents. Inventory quantities will preserve the distinction between unknown values (NULL) and confirmed zero quantities.

The database will support multiple artwork placements per product while the initial interface may remain limited to a single artwork upload.

### Scope Management

Sprint 7 will prioritize restoring core inventory functionality. Advanced management interfaces and image recognition will be developed incrementally in later sprints.

Stable, independently testable application versions will be prioritized for weekend field testing.

### Result

Database requirements have been refined and a preliminary nine-table architecture has been established. SQL implementation and testing remain pending.

## Sprint 7 — Normalized Database Implementation

**Related issue:** #92

### Objective

Implement a normalized SQLite database supporting expandable merchandise categories, shared artwork, independent product colors, and size-dependent pricing.

### Files Added

- backend/schema.sql
- backend/inventory_database.py
- tests/test_database.py

### Implementation

Implemented nine relational tables, initial merchandise configuration, schema versioning, reusable database connections, automatic stock timestamps, and database integrity constraints.

The normalized database was isolated from the original database to allow independent testing before backend integration.

### Testing

Testing was performed locally on Windows using Python 3.14.4 and SQLite 3.50.4.

- Database initialization: Passed.
- Reinitialization and data preservation: Passed through automated testing.
- Initial catalog: Verified against expected record counts.
- Automated database tests: 10 of 10 passed.
- Test execution time: 0.182 seconds.
- Test failures: 0.
- Test errors: 0.

Initial database record counts:

| Table | Expected | Actual |
|---|---:|---:|
| categories | 4 | 4 |
| variants | 25 | 25 |
| pricing_groups | 5 | 5 |
| variant_prices | 31 | 31 |
| products | 0 | 0 |
| inventory | 0 | 0 |

All automated tests completed successfully. The tests verified database initialization, pricing, referential integrity, category consistency, inventory validation, shared artwork, independent product colors, stock timestamps, schema version protection, and transaction rollback.

The normalized database is ready for backend integration. Full application functionality remains pending.
### Technical Decisions

- Use integer cents for monetary values.
- Use composite foreign keys to enforce category consistency.
- Preserve NULL and zero as distinct inventory states.
- Store artwork independently of merchandise products.
- Use SQL triggers to maintain stock shortage timestamps.
- Use temporary databases for automated tests.

### Remaining Work

Integrate the normalized database with the Flask backend and adapt the existing frontend.

The original application remains unchanged during this implementation stage.