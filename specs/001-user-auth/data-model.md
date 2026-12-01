# Phase 1 Data Model

## PostgreSQL

| Entity | Fields and constraints |
| --- | --- |
| Account | UUID primary key, email display value, password hash, active flag, role constrained to student/lecturer/admin, authorization version, timestamps |
| Login identifier | Canonical value as unique key, account foreign key, kind email/student ID, unique account and kind |
| Student summary | Account primary key and foreign key, nullable GPA, earned credits, required graduation credits, nullable progress fields as required by current cards |
| Timetable entry | Entry ID, owning account foreign key, weekday, start/end, course label and location. Index by owner and day. End follows start. |

Provision an email identifier for every account and a student ID identifier for Students.
Trim and normalize email case and student ID case consistently on write and read. All identifiers
share one uniqueness namespace. Replace credentials, disable accounts and change roles through
provisioning or future controlled administration with an atomic authorization-version increment.
No Phase 3 web endpoint edits accounts. Academic numbers are validated against the dashboard's
existing GPA scale and nonnegative credit ranges. Missing summary or timetable rows produce
explicit empty states. Query all records with the authenticated owner ID.

## Redis

- Active session keyed by random session ID. Fields include account ID, authorization version,
  role at issuance, current refresh ID, current access ID and absolute expiry.
- Revocation keys store token IDs until the corresponding expiration. An inactive or missing
  session always invalidates its tokens. Keep Redis session state disposable so a restart
  requires sign-in when state is lost.
- Refresh transitions atomically from the current IDs to a new pair and marks the old pair
  replaced. Retain a short marker to distinguish a concurrent refresh from later replay.
- Logout atomically invalidates the session and marks its current IDs revoked before confirming
  sign-out. Rate limits use separate expiring counters without storing raw credentials.

## Migration and recovery

Keep `database/init.sql` for pgvector. Place Alembic configuration and versions under
`database/`. Run the one-shot migration after PostgreSQL is healthy and before API readiness.
Include the database migration assets in the migration container at build time. The current
API image copies only the Python application. Create account and identifier tables first,
then academic tables and indexes. Run the upgrade
on both a fresh database and an existing v0.1 volume with pgvector; confirm unrelated data and
extension state survive. Re-running against the same revision must be safe. Test downgrades
only on disposable databases because dropping Phase 3 tables deletes their data. For live data,
back up before upgrade and use a reviewed forward repair or a tested restore with compatible
application images. Provision synthetic fixtures separately with an idempotent command.
