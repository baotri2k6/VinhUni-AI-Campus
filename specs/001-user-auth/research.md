# Phase 0 Research

## Browser session transport

**Decision** — FastAPI sets host-only HttpOnly access and refresh cookies through a same-origin
Next.js forwarding layer. Use SameSite=Lax, Secure under HTTPS and a documented exception for
local loopback HTTP. Require a matching configured browser Origin on auth POST requests and JSON
for login. Use no-store on auth and protected responses, clear private UI state on logout, and
revalidate on protected navigation and browser history restoration before showing records.

**Rationale** — Same-origin requests simplify cookie handling and keep JWTs out of browser
storage readable by scripts. Browser origin checks cover cross-site auth mutations.

**Alternatives considered** — Browser-stored bearer tokens and cross-origin cookie requests.

## JWTs and Redis

**Decision** — Use PyJWT with a fixed HS256 algorithm and a high-entropy environment key. Require
issuer, audience, subject, expiration, issue time, token ID, session ID and token purpose. Start
with a 10-minute access JWT and a seven-day absolute session lifetime. Redis holds active session
state and revocation markers. Refresh atomically rotates the current refresh ID and replaces the
browser pair. Reject a stale refresh ID without clearing the winning cookies during concurrent
refresh. A subsequent confirmed reuse outside a short concurrency window revokes the session.
Use one in-flight refresh per tab and retry the original request once.

**Rationale** — The Redis state makes sign-out and token rotation effective immediately. Fixed
token purpose prevents a refresh JWT from authorizing access. PostgreSQL account status, role
and authorization version are checked on protected requests and refresh. Redis or database
unavailability blocks protected access.

**Alternatives considered** — Stateless JWTs, sticky web sessions, and persistent token storage in PostgreSQL.

## Credentials and persistence

**Decision** — Hash passwords with Argon2id via argon2-cffi. Use one canonical identifier
namespace, verify a dummy hash for unknown identifiers, return a uniform credential error, and
throttle by trusted client source and canonical identifier in Redis. Use existing SQLAlchemy,
Psycopg and Alembic dependencies. Apply migrations as a one-shot Compose job, and provision
synthetic fixtures separately and explicitly.

**Rationale** — Centralized identifiers reject ambiguous login names. Reviewing a schema
revision and separating fixture provisioning lets the same migration run against existing
volumes and new installations.

**Alternatives considered** — Per-field identifier lookup, app-start schema creation, data seeded
inside schema migrations, and automatic container start against an unverified schema.

## Academic summary

**Decision** — Query student data by authenticated account ID. Keep a single summary endpoint
with explicit section states. Preserve shared notices, dashboard layout, and local theme and
language preferences.

**Rationale** — The dashboard needs one ownership boundary and its existing presentation can be
reused with typed account data.

**Alternatives considered** — Client-supplied student IDs and separate requests per card.

## References

- [RFC 9700 refresh token protection](https://www.rfc-editor.org/rfc/rfc9700.html#section-4.14.2)
  informs the rotation and replay pattern for this first-party session design.
- [OWASP CSRF prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)
  describes origin verification and SameSite cookies.
- [Redis transactions](https://redis.io/docs/latest/develop/using-commands/transactions/)
  describes atomic compare-and-set.
- [Alembic tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html)
  describes revision management and upgrades.
