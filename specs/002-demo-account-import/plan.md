# Implementation Plan — CSV Import and Demo Account Activation

Use the existing FastAPI, SQLAlchemy, PostgreSQL, Redis, Next.js and Glass UI. Limit raw UTF-8 CSV to 128 KiB and 200 data rows so parsing and database work stay bounded in a synchronous request. Use standard CSV parsing and an exact header. Preserve supplied student ID spelling separately from canonical lookup. Activation links use fragments and expire after 24 hours. Apply existing Argon2 settings and the demo provisioner's password length of 12–1024 characters.

Confirmation revalidates the CSV and checks the administrator and Origin. Serialize PostgreSQL confirmations with a transaction-scoped advisory lock and rely on the unique identifier constraint as the final safeguard. Per-row savepoints keep an identifier collision from aborting unrelated rows. Record the audit in the same transaction. Issue and activation serialize on the account row. Store only SHA-256 token digests. Rate limit using existing Redis counters. Issue raw links only when the demo flag is explicitly enabled, and report unavailable delivery otherwise.

## Data and migration

Revision 0002 adds Account.pending_activation (boolean default false) and Account.student_id_display (nullable, 64 characters). Keep the required password_hash column with an unusable empty value for pending accounts, and use the dummy verifier for any empty value. Pending accounts are inactive. ActivationToken stores digest, account_id, expires_at, used_at and revoked_at with times as UTC epoch seconds. ImportAudit stores batch UUID, admin account ID, time and created/existing/rejected counts. Downgrade removes auxiliary state and leaves imported pending accounts inactive. Use a database backup and matching app version for full recovery.

## Interfaces and verification

Use POST admin/student-import/preview and /confirm with text/csv. Return line number, identifiers, outcome and reason, plus counts. Confirmation also returns batch ID and pending account IDs eligible for issuing links. POST admin/activation accepts an account UUID. POST auth/activate accepts a token and password. Use the existing no-store forwarder and fixed paths. Verify upgrade from 0001, concurrency in PostgreSQL, bilingual accessibility and the complete browser flow.

## Future roadmap

1. Adviser assignments depend on student/class and semester scope, with staff identity, role and active assignment checked by the API.
2. Deputy enrolment depends on registration, prerequisite, schedule and capacity rules. Record the subject student, created_by_user_id and audit.
3. Larger imports depend on Celery and Redis, durable batch status and idempotent retry.
4. OIDC and Workspace or Entra synchronization require official integration authorization.
