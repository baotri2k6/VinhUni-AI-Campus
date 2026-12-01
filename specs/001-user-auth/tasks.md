# Tasks: Phase 3 User Authentication and Authorization

**Input** — [Plan](plan.md), [spec](spec.md), [research](research.md), [data model](data-model.md), [API contract](contracts/auth-api.md), and [quickstart](quickstart.md).

## Format

[P] identifies parallel work with separate files once its prerequisites are met. [US1]–[US3] identify the stories in the specification.

## Path Conventions

Implementation paths are relative to the repository root.

## Phase 1: Setup (Shared Infrastructure)

- [X] T001 [P] Add PyJWT and argon2-cffi in `apps/api/requirements.in` and regenerate `apps/api/requirements.txt` and `apps/api/requirements-dev.txt` for Python 3.11/3.12.
- [X] T002 [P] Define and validate signing key, issuer, audience, browser and upstream origins, and cookie security in `apps/api/campus_api/auth_config.py`, `.env.example` and `apps/api/.env.example`. Allow insecure cookies only on explicitly configured loopback HTTP.

## Phase 2: Foundational (Blocking Prerequisites)

- [X] T003 [P] Implement SQLAlchemy mappings in `apps/api/campus_api/models.py` and the reviewed Alembic migration in `database/alembic.ini`, `database/migrations/env.py` and `database/migrations/versions/0001_phase3_auth.py`. Apply [data-model.md](data-model.md#postgresql) to `Account.id`, `Account.email`, `Account.password_hash`, `Account.active`, `Account.role`, `Account.authorization_version`, `Account.timestamps`, `Login identifier.canonical_value`, `Login identifier.account_id`, `Login identifier.kind`, `Student summary.account_id`, `Student summary.gpa`, `Student summary.earned_credits`, `Student summary.required_graduation_credits`, `Student summary.progress`, `Timetable entry.id`, `Timetable entry.account_id`, `Timetable entry.weekday`, `Timetable entry.start`, `Timetable entry.end`, `Timetable entry.course_label` and `Timetable entry.location`.
- [X] T004 [P] Implement JWT issuance, claim validation, purpose separation and cookie helpers in `apps/api/campus_api/auth_tokens.py` using the research and API contract.
- [X] T005 [P] Implement atomic Redis rotation, replay revocation, concurrent refresh handling, logout and throttling in `apps/api/campus_api/auth_sessions.py`. Follow [data-model.md](data-model.md#redis) for `Active session.session_id`, `Active session.account_id`, `Active session.authorization_version`, `Active session.role`, `Active session.current_refresh_id`, `Active session.current_access_id`, `Active session.absolute_expiry`, `Revocation key.token_id`, `Revocation key.expiration` and `Rate limit counter.expiration`.
- [X] T006 [P] Package migration assets in `infrastructure/api.Dockerfile` and wire a one-shot migration before API readiness, auth environment, and fixed web upstream in `compose.yaml`. Retain `database/init.sql`.
- [X] T007 [P] Implement the method-and-path allowlisted same-origin forwarder in `apps/web/app/api/v1/[...path]/route.ts`. Preserve required request headers, separate Set-Cookie headers, and no-store responses.
- [X] T008 [P] Add idempotent synthetic provisioning in `apps/api/campus_api/seed_demo.py` for two distinct students, one lecturer and one admin. Use environment-supplied passwords and canonical identifiers. Increment `Account.authorization_version` per [data-model.md](data-model.md#postgresql) on credential, role or status changes.
- [X] T009 Implement login, refresh, logout and me in `apps/api/campus_api/auth_routes.py` and register them in `apps/api/campus_api/main.py`. Enforce exact Origin on auth POSTs, Argon2id with dummy verification for unknown accounts, uniform credential failures, throttling, stable no-store errors, current role and authorization-version checks, and denial during dependency outages. Expose a reusable role guard.

## Phase 3: User Story 1 - Open my student dashboard (Priority: P1)

**Goal** — See the signed-in student's academic records through the existing Glass UI.

**Independent test** — Sign in each seeded student by student ID and email. Compare the distinct records and verify empty and retry states.

- [X] T010 [P] [US1] Implement the student summary in `apps/api/campus_api/student_routes.py` and register it in `apps/api/campus_api/main.py`. Enforce Student role and query by authenticated owner using parameterized queries. Return explicit timetable, GPA, credits and progress states per the contract.
- [X] T011 [P] [US1] Implement the bilingual sign-in form in `apps/web/app/sign-in/page.tsx` and typed login and me requests in `apps/web/app/auth-client.ts`. Handle neutral failures, retry delays and role-based redirects.
- [X] T012 [US1] Bind authorized academic data and localized loading, empty and failure states to Glass UI in `apps/web/app/page.tsx` and `apps/web/app/demo.ts`. Retain shared notices, layout, theme and language preferences. Remove generic private sample values from the authenticated dashboard.

## Phase 4: User Story 2 - Keep my session and records private (Priority: P1)

**Goal** — Protect records across account boundaries and browser navigation.

**Independent test** — Check cross-account denial, anonymous denial, uniform failure and throttling, then sign out or expire the session and use Back to revisit the dashboard.

- [X] T013 [P] [US2] Implement one in-flight refresh per tab, concurrent conflict handling, and one original-request retry in `apps/web/app/auth-client.ts`. Preserve the winning cookies. Keep JWTs in HttpOnly cookies.
- [X] T014 [P] [US2] Implement shared bilingual logout and protected-view handling in `apps/web/app/protected-session.tsx`. Clear private state on sign-out and history restoration and revalidate before redisplay. Localize failed server-side revocation.
- [X] T015 [US2] Connect session protection in `apps/web/app/page.tsx` and verify owner-denial behavior in `apps/api/campus_api/student_routes.py`. Keep private records hidden after sign-out, expiry, disablement or role change.

## Phase 5: User Story 3 - Enter the area assigned to my role (Priority: P2)

**Goal** — Give Lecturer and Admin distinct destinations with explicit access checks.

**Independent test** — Verify the assigned destinations after sign-in and all nine role/destination outcomes.

- [X] T016 [P] [US3] Implement Lecturer and Admin endpoint contracts in `apps/api/campus_api/role_routes.py` and register them in `apps/api/campus_api/main.py`. Return uniform denial for a mismatched role.
- [X] T017 [P] [US3] Build the bilingual Glass UI roles and denial states in `apps/web/app/lecturer/page.tsx` and `apps/web/app/admin/page.tsx`.
- [X] T018 [US3] Connect authorization, refresh and logout in `apps/web/app/lecturer/page.tsx` and `apps/web/app/admin/page.tsx`. Render protected content only after the respective API check.

## Phase 6: Polish & Cross-Cutting Concerns

- [X] T019 Verify clean and existing-volume upgrades, idempotent reruns, pgvector and data preservation, and recovery on a disposable database using `database/migrations/versions/0001_phase3_auth.py` and `specs/001-user-auth/quickstart.md`.
- [ ] T020 Run the acceptance scenarios in `specs/001-user-auth/spec.md` and `specs/001-user-auth/quickstart.md`, including rotation, dependency outages, role and owner denial, first-attempt timing, Vietnamese and English parity, and keyboard, focus, contrast, responsive and reduced-motion checks.
- [X] T021 Run lint, typecheck, Vitest, build and Playwright via `package.json`, Ruff and Pytest in `apps/api/`, and Compose configuration checks against `compose.yaml`. Record failed or skipped checks and resolve required failures before completion.

## Dependencies & Execution Order

- Setup → foundation → story integration → final verification.
- T003–T007 can run concurrently after setup. T008 waits for T003. T009 waits for T003–T005.
- US1 starts after the foundation. T012 waits for T010 and T011.
- US2 extends the US1 dashboard. T013 waits for T011. T015 waits for T012–T014.
- US3 starts after the foundation. T018 waits for T013, T014, T016 and T017. Run the full role matrix once US1 is available.
- Serialize changes to `apps/api/campus_api/main.py`. Run T019–T021 after integration.

## Parallel Examples

- **US1** — T010 student API and T011 sign-in UI.
- **US2** — T013 client refresh and T014 protected-view lifecycle.
- **US3** — T016 role endpoints and T017 landing pages.

## Implementation Strategy

### MVP First

Deliver the foundation and US1 for a local demo of sign-in and account-owned student data. Complete US2 privacy validation before sharing the prototype.

### Incremental Delivery

Add US2 session protections and US3 role destinations. Close Phase 3 after all acceptance and repository checks pass.

## Verification Status

- Passed web lint, typecheck, Vitest (3), production build, and Playwright (7 with installed Chrome and mocked HTTP responses).
- Passed API Ruff and Pytest (14 under Python 3.11 using SQLite and fakeredis for auth tests).
- Generated PostgreSQL upgrade and downgrade SQL with Alembic.
- Fresh and v0.1 PostgreSQL volume migration verification passed on 2026-12-01. See the [quickstart](quickstart.md#migration-verification).


## Phase 7: Convergence

- [X] T022 **CRITICAL** (F1) Make the sign-in form in `apps/web/app/sign-in/page.tsx` safe before hydration and when JavaScript is unavailable. Prevent native submission from placing credentials in the URL, and verify both normal sign-in and the pre-hydration fallback with synthetic credentials per FR-005, US2/AC4 and T011 (contradicts).
- [X] T023 **CRITICAL** (F2) Complete T019 using a disposable Compose project. Exercise clean and existing v0.1 PostgreSQL volumes, an idempotent re-upgrade, pgvector and unrelated row preservation, and recovery. Record results alongside `specs/001-user-auth/quickstart.md` per Constitution III and T019 (partial).
- [X] T024 **CRITICAL** (F3) Run `docker compose config --quiet` against `compose.yaml` and finish the manual keyboard, visible focus, contrast, responsive and reduced-motion checks in both languages. Record results and rerun required gates after fixes per Constitution IV–V, FR-007, SC-004 and T020–T021 (partial).
- [X] T025 (F4) In `apps/web/app/protected-session.tsx`, synchronize logout across open tabs and revalidate when returning to an already-open protected view. Clear private state before redisplay and verify that signing out in one tab prevents another tab from continuing to display the summary per FR-006 and T014–T015 (partial).
- [X] T026 (F5) In `apps/web/app/auth-client.ts`, coordinate refresh across tabs or wait for a bounded rotation-completion signal. Preserve the winning cookies, keep one original-request retry, and verify the outcome when a concurrent winner completes after 300 ms per FR-006 and T013 (partial).
- [X] T027 (F6) Extend the validation in `specs/001-user-auth/quickstart.md` to run from the browser through the Next.js forwarder to real Compose services. Check both identifiers across two distinct synthetic student accounts, all nine role outcomes, cookie handling, expired access and refresh rotation, logout/history, and denial during dependency outages. Run after T022–T026 and record results per SC-001–002 and T020 (partial).
- [X] T028 (F7) Validate the configured upstream as a fixed HTTP(S) origin without credentials, path, query or fragment in `apps/web/app/api/v1/[...path]/route.ts`. Keep the stable no-store error for invalid configuration per T002 and the plan's forwarding structure decision (partial).

### Convergence verification

- T022, T025 and T026 passed Playwright regression checks with mocked HTTP responses.
- T028 passed Vitest checks for malformed origins and fixed-origin forwarding.
- Passed lint, typecheck, build, Vitest (10), Playwright (10), Ruff and Pytest (14).
- Web lint, typecheck, build, Vitest (10) and Playwright (10) passed on 2026-12-01 after the sign-in contrast fix. The final Playwright run used the repository configuration and installed Chrome.
- API Ruff and Pytest (15) passed under Python 3.11, including disabled-account denial and uniform credential errors. Compose configuration passed with `.env.example` and a temporary signing key.
- T024 passed in English and Vietnamese. See the [quickstart](quickstart.md#accessibility-verification) for keyboard, focus, layout, motion, and contrast results.
- T027 passed on the [real Compose stack](quickstart.md#validate-against-real-compose-services). T020 remains open for the [10-participant timing trial](quickstart.md#first-attempt-timing-trial).
