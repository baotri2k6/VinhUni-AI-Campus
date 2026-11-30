<!--
Sync Impact Report
Version change: 1.0.0 to 1.1.0
Modified principles: Typed and Maintainable Code, Verification
Added sections: none
Removed sections: none
Follow-up TODOs: none
-->

# VinhUni AI Campus Constitution

## Core Principles

### I. Monorepo Boundaries

Changes MUST stay within the current roadmap phase and follow the existing layout.
The frontend belongs in `apps/web`, the API in `apps/api`, reusable Glass UI primitives in
`packages/glass-ui`, database initialization and migrations in `database/`, and AI workflows
and provider integrations in `ai/` when their roadmap phase begins.

### II. Typed and Maintainable Code

The frontend MUST use TypeScript with `strict` enabled. The backend MUST use FastAPI with
Python 3.11 or 3.12. Changes MUST reuse existing module interfaces where applicable, keep business
rules in their owning module, and justify new dependencies or abstractions in review.
Performance optimizations MUST cite a measurement that identifies the bottleneck and
include a comparable result after the change.

### III. Database Migrations

Every feature plan MUST document its database migration impact. Features that change the
database schema or require persistent data transformations MUST include reviewed Alembic
migrations in `database/`. The feature plan MUST describe migration order and rollback
or recovery, and review MUST verify the upgrade from the prior schema. Features without
database changes MUST record that finding in the plan. Database queries MUST be parameterized.

### IV. Bilingual and Accessible Glass UI

Every user-facing feature MUST use the Glass UI design system and ship matching English and
Vietnamese copy for all user-visible states. Review MUST check keyboard navigation, visible
focus, contrast, responsive layouts, and reduced motion. Dense records MUST use surfaces
without blur.

### V. Verification

Before any new feature is complete, all commands below MUST pass. Run the npm commands from
the repository root and the Python checks from `apps/api` under Python 3.11 or 3.12.

| Scope | Required commands |
| --- | --- |
| Web | `npm run lint`, `npm run typecheck`, `npm test` (Vitest), `npm run build`, `npm run test:e2e` (Playwright) |
| API | `ruff check .`, `python -m pytest` |

Changes affecting Compose MUST also pass `docker compose config --quiet`. A skipped or failed
required check MUST be reported and keeps the feature incomplete.

## Security and Research Constraints

- The project MUST be presented as an independent student research prototype. Use synthetic
  fixtures and a clearly labeled logo placeholder until an official asset is verified and
  authorized. Connections to university services require explicit authorization.
- Secrets MUST be supplied through the environment. Templates MUST contain only sample values.
- The API MUST validate account identity, role, and record ownership for protected operations.
- Agent actions MUST use typed, allowlisted tools, server-side authorization, and audit records.
  Consequential actions MUST require human confirmation. Agent tools MUST never expose arbitrary
  SQL or allow changes to grades, credentials, roles, or permissions.

## Development Workflow

Use focused development branches. Feature plans MUST identify affected modules, database
migration impact, and bilingual UI coverage. Pull requests MUST summarize behavior, link
verification results, and report failed or skipped checks. Reviewers MUST check the migration
and UI requirements where applicable and verify that every required check passed.

## Governance

This constitution governs specifications, plans, implementation, and review. Use `AGENTS.md`
for repository working instructions and `README.md` for setup and verification commands.
Every pull request review MUST verify compliance with the applicable principles.

Amendments MUST be proposed in a pull request that describes the rationale, affected
principles, and any transition steps. The project maintainers MUST approve the amendment.
Use a MAJOR version for incompatible removals or redefinitions, a MINOR version for new
principles or materially expanded requirements, and a PATCH version for wording changes
that preserve existing obligations. Preserve the original ratification date and update the
amendment date when the constitution changes.

**Version**: 1.1.0 | **Ratified**: 2026-11-30 | **Last Amended**: 2026-11-30
