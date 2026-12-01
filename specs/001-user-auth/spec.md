# Feature Specification: Phase 3 User Authentication and Authorization

**Feature Branch**: Pending

**Created**: 2026-11-30

**Status**: Draft

**Input**: Phase 3 authentication and authorization for Students, Lecturers, and Admins.
Students sign in with a student ID or email and password to view their own academic data.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open my student dashboard (Priority: P1)

As a student, I want to sign in with either of my identifiers and see the academic
information associated with my account.

**Why this priority**: Students need an account-specific view of their academic progress.

**Independent Test**: Use two provisioned student accounts with distinct academic records.
Sign in as each student and compare their dashboards with their assigned records.

**Acceptance Scenarios**:

1. **Given** an active student account, **When** the student signs in with either their student ID
   or email and valid password, **Then** the dashboard shows their own timetable, GPA, earned
   credits, and graduation progress where available.
2. **Given** an active student with missing academic records, **When** they open the dashboard,
   **Then** each missing section displays its empty state and available sections remain visible.
3. **Given** a temporary loading failure, **When** the student opens the dashboard, **Then** the
   affected section displays an error and offers retry.

### User Story 2 - Keep my session and records private (Priority: P1)

As a student, I want my records to stay private, including when I sign out on a shared device.

**Why this priority**: The dashboard contains private academic information.

**Independent Test**: Sign in as one student, verify that another student's records are denied,
then sign out and revisit the protected view.

**Acceptance Scenarios**:

1. **Given** two student accounts, **When** one student requests a record belonging to the other,
   **Then** access is denied without exposing record contents or confirming its existence.
2. **Given** a visitor without a valid session, **When** they open a protected page,
   **Then** they reach sign-in and receive no private records.
3. **Given** a signed-in user, **When** they sign out or their session expires,
   **Then** reopening a protected page, including through browser history, requires sign-in.
4. **Given** an unknown identifier, incorrect password, or inactive account, **When** sign-in
   is attempted, **Then** the same neutral failure message appears and no session is opened.
5. **Given** repeated failed attempts, **When** the configured limit is reached,
   **Then** further sign-in attempts are temporarily throttled and the interface explains when to retry.

### User Story 3 - Enter the area assigned to my role (Priority: P2)

As a lecturer or administrator, I want the system to recognize my provisioned role and open
the area assigned to it.

**Why this priority**: Phase 3 establishes distinct access boundaries for later modules.

**Independent Test**: Sign in with provisioned accounts for each role and check the access
matrix against every protected destination.

**Acceptance Scenarios**:

1. **Given** active lecturer and admin accounts, **When** each signs in with their email and
   password, **Then** each reaches their own role landing page.
2. **Given** any signed-in user, **When** they open a protected destination assigned to a
   different role, **Then** access is denied and the destination exposes no protected content.

### Edge Cases

- Leading and trailing whitespace around the identifier is ignored. Password input is preserved exactly.
- Ambiguous login identifiers are rejected during account provisioning.
- If the active account is disabled or its role changes, its previous session loses access
  on the next protected request.
- Unavailable sign-in services show a retryable error without exposing credentials or private data.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Active Students MUST be able to sign in with student ID or email plus password.
  Active Lecturers and Admins MUST be able to sign in with email plus password. Each accepted login
  identifier MUST resolve to exactly one account.
- **FR-002** — Each account MUST have exactly one provisioned role. The system MUST authorize
  every protected request using the current account identity, role, and record ownership where
  applicable. An account disabled or assigned a different role MUST lose its former session access.
- **FR-003** — The system MUST route successful sign-ins according to this access matrix and
  deny access to destinations outside the assigned role.

  | Role | Default destination | Phase 3 access |
  | --- | --- | --- |
  | Student | Student dashboard | Own academic summary |
  | Lecturer | Lecturer landing page | Lecturer landing page |
  | Admin | Admin landing page | Admin landing page |

- **FR-004** — The student dashboard MUST show the signed-in student's own timetable, GPA,
  earned credits, and graduation progress where available, with a distinct empty state for
  missing data and a retryable error state for failed loads. Protected sections MUST never
  fall back to generic sample records.
- **FR-005** — The system MUST give a uniform credential-failure response for unknown accounts,
  incorrect passwords, and inactive accounts. It MUST temporarily throttle repeated failed attempts.
  Passwords MUST be stored in a non-recoverable form and excluded from messages and logs.
- **FR-006** — All three roles MUST be able to sign out. Signed-out, expired, and unauthenticated
  sessions MUST receive no private data, including when revisiting protected views via browser history.
- **FR-007** — Every sign-in, sign-out, role landing, access denial, and dashboard state introduced
  in this phase MUST provide equivalent Vietnamese and English copy in Glass UI. Review MUST
  verify keyboard navigation, visible focus, contrast, responsive layout, and reduced motion.
- **FR-008** — Cross-account requests MUST be denied without confirming whether the requested
  record exists. Attempts to access role-restricted destinations MUST expose no protected content.

### Key Entities *(include if feature involves data)*

- **User account** — Unique email, student ID where applicable, protected password verifier,
  account status, and one assigned role.
- **Role** — Student, Lecturer, or Admin. Determines the protected destinations an account can open.
- **Student academic summary** — A student's timetable, GPA, earned credits, and graduation
  progress linked to their account.
- **Session** — Represents signed-in access until sign-out, expiration, or revocation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In acceptance testing, both login methods succeed for each of two provisioned
  student accounts. Every displayed academic value matches the signed-in student's assigned record.
- **SC-002** — All nine signed-in role and destination combinations match the access matrix.
  Every tested anonymous, signed-out, expired, disabled, and cross-account request exposes zero
  protected records.
- **SC-003** — At least 9 of 10 trial users reach their role's destination within 60 seconds on
  their first attempt with valid credentials and without assistance.
- **SC-004** — All newly introduced user-visible states pass the Vietnamese and English copy
  review. A keyboard-only user can complete sign-in, open their destination, and sign out in both
  languages.

## Assumptions

- Accounts and account-linked records are provisioned for the independent prototype from
  synthetic data. No university integration or real academic data is needed for Phase 3.
- Phase 3 covers sign-in, session handling, role enforcement, and the student academic summary.
  Lecturer and Admin destinations establish access boundaries. Teaching workflows, academic or
  account administration, self-registration, password recovery, and university single sign-on are
  outside this phase.
- The existing academic notice remains shared content and is outside the private academic summary.
- The feature introduces persisted accounts and student records. The implementation plan will
  document the database migration, upgrade verification, and rollback or recovery.
