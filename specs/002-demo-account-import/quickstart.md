# Demo account import quickstart

Set `DEMO_ACTIVATION_LINKS=true` in the local `.env`, then run `docker compose up --build --wait`. Seed synthetic admin credentials as documented in [the authentication quickstart](../001-user-auth/quickstart.md). Use the exact configured browser origin.

Download the template under Admin → Import student accounts, or save this as UTF-8 CSV:

```csv
student_id,email
SV-DEMO-201,student201@campus.example
SV-DEMO-202,student202@campus.example
```

Preview, confirm, and issue a link for one pending student. Copy the link before issuing another or navigating away. Open it in a private browser context, choose a password of at least 12 characters, then sign in using the supplied student ID. A demo link is shown at issuance and no email is sent.

Alembic applies `0002_demo_import` after `0001_phase3_auth`. Back up before upgrade. To roll back, use the previous API image and downgrade to `0001_phase3_auth` only after deciding how to retain the new audit and token data. Downgrade drops them and leaves pending accounts inactive. Restore a compatible backup if that state is needed.

## Run the browser test with real services

Start a disposable PostgreSQL, Redis and API stack with demo links enabled and a synthetic
administrator seeded. Leave the Playwright web port free. Set `CAMPUS_E2E_ORIGIN` to a free
loopback origin that matches the API's configured browser origin. Set `CAMPUS_API_ORIGIN` to
the API's host address and supply the synthetic password in `CAMPUS_E2E_ADMIN_PASSWORD`.
Run `npm run build` and `npm run test:e2e -- tests/demo-import.spec.ts`. This also checks
two simultaneous import confirmations and two simultaneous activation attempts against
PostgreSQL. Without the opt-in password the same browser journey uses mocked API responses.

## Verification on 2026-12-01

- Web lint, typecheck, production build and all 11 Vitest and 11 Playwright tests passed.
  Chrome exercised the real import and activation journey with the fixed-origin proxy,
  including concurrent confirmations, concurrent activation, focus, reduced motion,
  language switching, dark theme and 320–390 CSS pixel layouts. The Glass UI palette
  yielded at least 6:1 for the new form's field boundaries and focus indicators.
- API Ruff and all 24 Pytest tests passed. Pytest reported the existing Starlette
  TestClient deprecation warning.
- `docker compose config --quiet` passed. A disposable PostgreSQL volume upgraded from
  `0001_phase3_auth` to `0002_demo_import`, downgraded, then upgraded again. The prior
  account remained active and its password field was preserved. The disposable stack was
  removed after verification.
