# Phase 3 HTTP Contract

Browser requests use same-origin `/api/v1` paths and send cookies. FastAPI owns validation.
JSON field names below are camelCase. Auth and protected responses are `Cache-Control: no-store`.
Error objects use `{code}` with a stable code for EN/VI translation. No response body returns
JWTs, password material or account identifiers supplied in a failed login.

| Method and path | Request | Success |
| --- | --- | --- |
| POST /api/v1/auth/login | JSON `{identifier, password}` | 200 with `{role}`, sets both JWT cookies |
| POST /api/v1/auth/refresh | Refresh cookie | 204 with rotated cookies |
| POST /api/v1/auth/logout | Access or refresh cookie when present | 204 after invalidation, clears both cookies |
| GET /api/v1/auth/me | Access cookie | 200 with `{role}` |
| GET /api/v1/student/summary | Student access cookie | 200 with the current student's section states |
| GET /api/v1/lecturer/home | Lecturer access cookie | 204 authorizes the lecturer landing |
| GET /api/v1/admin/home | Admin access cookie | 204 authorizes the admin landing |

Role values are `student`, `lecturer`, `admin`. The web destinations are `/` for Student,
`/lecturer` and `/admin`; `/sign-in` is public. Student summary accepts no owner selector.
The summary returns `timetable`, `gpa`, `credits` and `graduationProgress`. Each section
has status `ready`, `empty` or `unavailable`. Ready sections contain `data`: timetable
entries with `weekday, start, end, course, location`; GPA number; credits with
`{earned, required}`; graduation progress percentage. Other states carry no data. An entirely
unavailable summary returns 503. Retry may reload the summary.

| Status | Code and meaning |
| --- | --- |
| 401 | `invalid_credentials` for unknown, wrong-password or inactive login; `unauthenticated` for an invalid or expired session |
| 403 | `forbidden` for a wrong role or an untrusted auth POST origin |
| 409 | `refresh_conflict` for a concurrent refresh. Retry the original request once after the winning rotation. |
| 422 | `invalid_request` for malformed inputs |
| 429 | `try_again_later` with Retry-After for throttled sign-in |
| 503 | `service_unavailable` for required dependency failures. Logout failure clears private UI without confirming server-side revocation. |

Access cookie path is `/api/v1`; refresh cookie path is `/api/v1/auth` so logout can revoke
after access JWT expiry. The forwarder preserves separate Set-Cookie headers. Logout clears
both cookies using their original paths. Protected pages expose no private content before the
role check succeeds and the student data is fetched.
