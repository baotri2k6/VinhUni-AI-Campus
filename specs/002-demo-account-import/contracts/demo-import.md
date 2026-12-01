# Demo import and activation HTTP contract

All routes use the existing same-origin forwarder. POSTs require an exact browser Origin. Administrative endpoints require an active administrator session. Responses use no-store.

| Path under /api/v1 | Body | Success |
| --- | --- | --- |
| POST admin/student-import/preview | UTF-8 text/csv, 128 KiB maximum, up to 200 data rows | 200 with counts and rows |
| POST admin/student-import/confirm | Same original CSV | 200 with counts, rows and batchId |
| POST admin/activation | JSON with accountId | 200 with link, only when explicitly enabled |
| POST auth/activate | JSON with token and password | 204 |

Rows contain line, studentId, email, status and reason. Confirmation includes accountId only for pending accounts. Preview counts use ready, existing and rejected. Confirmation counts use created, existing and rejected. Reasons include invalid_row, duplicate_row and identifier_conflict.

Invalid CSV encoding, header, syntax, empty file or excessive rows return 422. Excessive bytes return 413. Anonymous and wrong-role admin calls return 401 and 403. Disabled delivery returns 409 with delivery_unavailable. Invalid or revoked tokens return 404, used tokens return 409, and expired tokens return 410. Rate-limited activation returns 429 with Retry-After. No audit or import result returns a raw activation secret.
