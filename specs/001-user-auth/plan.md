# Implementation Plan: Phase 3 User Authentication and Authorization

**Branch** — `001-user-auth` (planned). Current checkout is `main`.
**Date** — 2026-11-30
**Spec** — [Phase 3 specification](spec.md)

## Summary

Replace the student dashboard's generic academic values with account-owned records while
retaining the Glass UI layout. FastAPI authenticates the three roles and issues and validates
access and refresh JWTs. PostgreSQL holds accounts and academic records. Redis holds sessions
and token revocation state. The browser uses same-origin requests and HttpOnly cookies.

## Technical Context

| Area | Choice |
| --- | --- |
| Languages | TypeScript strict and Python 3.11 or 3.12. Compose retains Python 3.12. |
| Dependencies | Next.js, Glass UI, FastAPI, SQLAlchemy, Psycopg, Alembic, redis-py, PyJWT and argon2-cffi |
| Storage | Existing Compose PostgreSQL and Redis services |
| Platform | Browser and Docker Compose development stack |
| Verification | Lint, typecheck, Vitest, production build, Playwright, Ruff, Pytest and Compose validation |
| Performance | Preserve the spec's first-attempt sign-in target of 9 in 10 users within 60 seconds |
| Scope | Three role destinations, student-only academic summary, synthetic provisioning |

## Constitution Check

| Gate | Before research and after design |
| --- | --- |
| Phase and module boundaries | Pass. Auth and academic read access stay within Phase 3 and existing applications. |
| Typed, maintainable implementation | Pass. Retain strict TypeScript and supported Python versions. Reuse existing database and Redis clients where applicable. |
| Database changes | Pass. The model defines reviewed Alembic upgrades and recovery for new and existing volumes. |
| Glass UI and accessibility | Pass. Preserve the existing dashboard layout and theme. Add bilingual auth and data states using shared primitives and verify keyboard, focus, contrast, responsive layout, and reduced motion. |
| Security and research constraints | Pass. Use synthetic account-linked records, environment secrets, and server-side identity, role, and ownership checks. |
| Verification | Pass at design review. Execution remains an implementation completion gate. |

## Project Structure

### Documentation (this feature)

- [Research decisions](research.md)
- [Data model and migration](data-model.md)
- [API contract](contracts/auth-api.md)
- [Quickstart and verification](quickstart.md)

### Source Code (repository root)

| Path | Responsibility |
| --- | --- |
| `apps/api/campus_api/` | Auth routes and services, account and session checks, owned summary queries |
| `apps/api/tests/` | Auth, role, token lifecycle, persistence and ownership tests |
| `apps/web/app/` | Same-origin API forwarding, role destinations and Glass UI data binding |
| `packages/glass-ui/` | Shared primitives when a reusable primitive is needed |
| `database/` | Alembic configuration and reviewed revisions alongside existing initialization |
| `compose.yaml`, `infrastructure/` | API connectivity from the web container and one-shot migration before app readiness |
| `tests/` | Frontend and browser flows, including navigation and browser history |

**Structure Decision** — Keep authorization in FastAPI. The Next.js forwarding layer forwards
only the contract routes, status, cookie headers and required request headers. It uses a fixed
internal upstream address. The browser retains only transient account status and locale/theme
preferences. Role redirects improve navigation while the API enforces access.

## Complexity Tracking

No constitution exceptions are required.
