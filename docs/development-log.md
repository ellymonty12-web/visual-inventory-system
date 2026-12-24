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