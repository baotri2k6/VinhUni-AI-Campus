# Phase 3 Quickstart and Validation

Use Docker and Compose v2, Node.js 24, Python 3.11 or 3.12,
and Playwright Chromium. Use a local `.env` copied from the example and fill the documented
auth key and browser origin. Keep existing local settings if already configured.

```powershell
docker compose config --quiet
docker compose up --build --wait
# Set these four environment variables in the calling shell before seeding.
docker compose run --rm -e DEMO_STUDENT_A_PASSWORD -e DEMO_STUDENT_B_PASSWORD `
  -e DEMO_LECTURER_PASSWORD -e DEMO_ADMIN_PASSWORD api python -m campus_api.seed_demo
```

Use locally supplied fixture passwords of at least 12 characters. The seeded accounts are
`student-a@campus.example` (`SV001`), `student-b@campus.example` (`SV002`),
`lecturer@campus.example` and `admin@campus.example`. The migration service should finish successfully
before API readiness. Open the dashboard on the configured loopback origin and verify:

| Scenario | Expected outcome |
| --- | --- |
| Sign in with either student identifier | Both identifiers open the same account's records. A second Student sees distinct assigned values. |
| Missing or unavailable data | Empty and retryable states appear without generic sample values. |
| Role destinations | All nine role/destination checks match the specification. Anonymous requests expose no private data. |
| Login failures | Unknown identifiers, incorrect passwords and inactive accounts receive the same message. Repeated failures return a retry time. |
| Token lifecycle | Refresh renews an expired access token during an active session. Rotated tokens and revoked sessions lose access. |
| Logout and browser history | Sign out, revisit using Back and direct navigation, and verify private data stays hidden. |
| Account changes and outages | Disabled or changed-role sessions lose access. Redis and database outages deny protected data. |
| EN/VI and accessibility | Complete sign-in and sign-out using only the keyboard in both languages. Verify focus, contrast, responsive layout and reduced motion. |

Run the repository checks from the root. Use an activated Python environment with the API
development dependencies. Stop the Compose web service first if Playwright needs its port.

```powershell
npm run lint
npm run typecheck
npm test
npm run build
npx playwright install chromium
npm run test:e2e
Push-Location apps/api
ruff check .
python -m pytest
Pop-Location
docker compose config --quiet
```

Validate the existing-volume upgrade and recovery on disposable databases as described in the
[data model](data-model.md). See the [HTTP contract](contracts/auth-api.md) for expected
status codes and token rotation behavior.

## Validate against real Compose services

Use a disposable Compose project with free loopback ports. Run the setup and seed commands
above with the same project name for every Compose command. Open the configured browser
origin and use browser developer tools to inspect the same-origin requests without copying
cookie values into logs.

1. Use private browser contexts for the two students. Sign in twice per student, once by
   email and once by student ID. Confirm their GPA values differ (3.42 and 2.85) and each
   dashboard lists only the assigned course (CS204 or MA210).
2. Sign in separately as Student, Lecturer and Admin. For each account, open each of the
   three destinations. Confirm one allowed destination and two denied destinations per
   account. Confirm the protected response has no private payload on denial.
3. Confirm both cookies are HttpOnly and use the paths in the HTTP contract. In the
   disposable browser profile, remove only the access cookie to simulate its absence
   after expiration. Reload a protected page and confirm that refresh returns 204, sets
   both cookies and restores the expected destination. Verify actual expiry by waiting
   for the configured 10-minute access lifetime while keeping the refresh cookie.
4. Open the same protected page in two tabs. Sign out in one and verify both leave
   the private view. Navigate Back and reload directly. Verify private data stays hidden.
5. Stop Redis with the disposable project's Compose command, reload the dashboard, and
   verify protected requests return 503 without records. Start Redis again and sign in
   again if the session was lost. Repeat with PostgreSQL. Restore both services after
   the check.
6. Record browser version, observed results, and any failed or skipped scenarios. Keep
   the separate accessibility review and 10-user first-attempt timing trial in T020.

On 2026-12-01, Chrome 158 on the disposable Compose stack passed both identifiers for
both students, distinct course and GPA checks, and all nine role and destination outcomes.
Wrong-role responses exposed only the denial code. Both cookies were HttpOnly and had
the expected paths. Removing the access cookie produced a 204 refresh and a rotated refresh
cookie. Signing out cleared the private view in both tabs, including after Back and direct
navigation. Stopping Redis and PostgreSQL separately produced 503 responses with no
student records. Both services returned to healthy after restart.
After the 10-minute access cookie expired naturally, the browser received a 204 refresh,
rotated the refresh cookie, and displayed the original student's records again.

## Accessibility verification

On 2026-12-01, Chrome 158 completed keyboard-only sign-in, dashboard access, and sign-out
in Vietnamese and English using mocked API responses. Both languages had visible focus,
fit at 320, 390, and 1440 CSS pixels, and disabled transitions under reduced motion. The
sign-in fields initially had no visible border. After the fix, the field boundary measured
at least 6.56:1 and the focus outline at least 6.95:1 against the sign-in panel in light and
dark themes. Visual inspection confirmed both indicators at 320 CSS pixels. The dashboard
viewport suite also passed at 320, 390, 768, 1024, and 1440 CSS pixels.

## First-attempt timing trial

Give ten participants valid synthetic credentials and the sign-in page. Start timing when
each participant begins their first attempt and stop when their assigned destination is visible.
Record elapsed seconds, destination, and whether the participant needed help. SC-003 passes
when at least nine participants reach the assigned destination within 60 seconds unassisted.
This trial is pending.

## Migration verification

Use separate disposable volumes for fresh and v0.1 installations. For the existing-volume
case, start with the v0.1 initialization and a sentinel table and row, then start the updated
stack against that volume. Check the Alembic head, pgvector and sentinel before and after a
second upgrade. Back up the disposable database and verify downgrade and re-upgrade or restore
with the corresponding application version. Record results before marking T019 and T023 done.

On 2026-12-01, the migration service exited successfully against a fresh PostgreSQL 17
volume before API readiness. A second upgrade preserved all four synthetic accounts and
pgvector. A separate disposable volume initialized with the v0.1
pgvector schema and a sentinel row upgraded to `0001_phase3_auth`. A second upgrade
succeeded. After `pg_dump`, downgrade to base and re-upgrade both succeeded. The final
revision was `0001_phase3_auth`, the pgvector cast returned `[1,2]`, and the sentinel
row still had ID `42`.
