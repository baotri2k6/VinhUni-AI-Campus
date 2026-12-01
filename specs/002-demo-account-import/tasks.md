# Tasks — CSV Import and Demo Account Activation

## Foundation

- [X] T001 Add Account.pending_activation, Account.student_id_display, ActivationToken and ImportAudit as specified in data-model.md, using apps/api/campus_api/models.py and database/migrations/versions/0002_demo_import.py.

## US1 — Import

- [X] T002 [US1] Test malformed files, conflicts, authorization and concurrent confirmation in apps/api/tests/test_demo_import.py.
- [X] T003 [US1] Implement validation and transactional confirmation in apps/api/campus_api/student_import.py.

## US2 — Activation

- [X] T004 [US2] Test token and account lifecycle in apps/api/tests/test_demo_import.py.
- [X] T005 [US2] Implement issuance, expiry, rate limit and atomic activation in apps/api/campus_api/activation.py.

## Integration and verification

- [X] T006 Add backend routes, forwarder paths, configuration and bilingual views in apps/api/campus_api/main.py, compose.yaml and apps/web/app/.
- [X] T007 Test full browser journey in tests/demo-import.spec.ts.
- [X] T008 Document sample, migration recovery and verified checks in specs/002-demo-account-import/quickstart.md.
