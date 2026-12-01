# Feature Specification: CSV Import and Demo Account Activation

**Feature Branch** — `002-demo-account-import`

**Created** — 2026-12-01

## User Scenarios & Testing

### US1 — Import student accounts (P1)

An administrator downloads a template, chooses a UTF-8 CSV, and previews each row before confirming. Preview never writes. Confirmation revalidates the same file and creates only eligible students in a pending state. Existing exact student pairs are reported separately from errors and are preserved. The result includes each row, counts and a batch ID. Audits identify the administrator and time without storing the file contents.

### US2 — Activate an imported account (P1)

An administrator explicitly issues or reissues a link for a pending student. The raw link appears once in the explicitly enabled demo environment. With delivery disabled, the interface explains that there is no delivery channel. A student opens the link, chooses a password and can then sign in with either identifier. A prior link becomes invalid on reissue. Expired, invalid and used links have distinct feedback.

### Edge Cases

- Accept an optional UTF-8 BOM and trailing blank lines. Reject invalid UTF-8, invalid CSV syntax, extra columns, oversized requests and excessive rows.
- Mark all rows sharing a normalized identifier as duplicate. A student ID and email must match their original identifier kinds on the same student to count as existing. Other matches are conflicts.
- Repeated or concurrent import cannot create duplicate accounts. Concurrent activation has one winner.

## Requirements

- **FR-001** Require the exact `student_id,email` header. Trim and casefold both identifiers for lookup, preserve the supplied student ID spelling after trimming and never generate an ID.
- **FR-002** Enforce administrator role and browser origin on all administrative operations. Creation always assigns the student role and leaves existing accounts untouched.
- **FR-003** Record administrator, time, batch ID and outcome counts for each successful confirmation. Keep tokens, passwords and raw CSV out of audit logs.
- **FR-004** Pending accounts cannot sign in. Activation requires an expiring, one-time secret stored as a digest. Setting a password and consuming the secret are atomic and rate limited.
- **FR-005** All views support Vietnamese and English, light and dark, keyboard focus, narrow screens and reduced motion.
- **FR-006** Preserve existing account sign-in through migration. Use synthetic data and local services only.

### Key Entities

- Account and login identifiers from Phase 3, with a pending-activation flag and supplied student ID spelling.
- Import audit with actor, timestamp, batch ID and aggregate outcomes.
- Activation token with account reference, digest, expiry and consumption or revocation state.

## Success Criteria

- **SC-001** A mixed file returns the correct outcome for every row and produces zero new accounts before confirmation.
- **SC-002** Retrying or confirming the same file concurrently produces exactly one account per eligible identifier pair.
- **SC-003** Two concurrent uses of a valid link produce one activation and one used response. Pending and revoked tokens grant zero sign-ins.
- **SC-004** Both language flows support keyboard-only import and activation at mobile and desktop widths.

## Assumptions

- Data is synthetic. Admins issue links individually after review. Delivery and external university integrations are outside this release.
- A student ID uses ASCII letters, digits, underscores or hyphens and starts with a letter or digit. Email must be a conventional ASCII address with a dotted domain. Original ID case is retained for display.
