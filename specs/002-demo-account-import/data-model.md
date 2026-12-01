# Data model

| Entity and field | Constraint |
| --- | --- |
| Account.pending_activation | Non-null bool, false for existing accounts. Imports set true and active false in the same insert. |
| Account.student_id_display | Nullable string, up to 64 characters. Store the trimmed supplied ID with original spelling. |
| Account.password_hash | Required existing column. Pending accounts have an empty unusable value and use the dummy verifier. Activation replaces it with the Argon2id hash. |
| LoginIdentifier.canonical_value | Existing unique namespace. Use trim and casefold for each of the two required kinds. |
| ActivationToken.digest | 64-character SHA-256 hex primary key for a random 32-byte token. |
| ActivationToken.account_id | Indexed account FK with delete cascade. |
| ActivationToken.expires_at | Required UTC epoch seconds, issuance plus 24 hours. |
| ActivationToken.used_at, ActivationToken.revoked_at | Optional UTC epoch seconds. A used token produces a used response. Reissue revokes unused tokens. |
| ImportAudit.id, ImportAudit.admin_id | Batch UUID primary key and required admin account FK. |
| ImportAudit.created_at | Database timestamp. |
| ImportAudit.created, ImportAudit.existing, ImportAudit.rejected | Non-null outcome counts computed from returned rows. |

Import creation and audit commit together. Issuance and activation lock the same account row. Activation commits the Argon2 hash, active flag and consumption timestamp together. Existing account records and login identifiers are retained across upgrade.
