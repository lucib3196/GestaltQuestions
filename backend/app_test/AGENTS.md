# Backend tests

Tests live under `backend/app_test/` and follow the boundary they exercise:

- `unit/` isolates functions and class behavior. Dependency doubles are appropriate.
  These tests require no database setup, role seeding, network, or application startup.
- `integration/` exercises interactions between real components, including
  repositories, services, persistence, access gates, and dependency wiring.
- `e2e/` contains all API tests, including HTTP workflows, route registration,
  and existing direct route calls, as requested for this repository.

Within each category, mirror paths relative to `backend/src/backend/`.
Keep shared fixture implementations in `support/`, object factories in
`factories/`, and dependency doubles in `fakes/`.

Root `conftest.py` assigns the `unit`, `integration`, and `e2e` markers without
importing application fixtures. Category conftests explicitly import their
fixtures; database setup and role/institution seeding are opt-in.
`support/db.py` provides a fresh SQLite engine for each requesting test.
Do not import helper types from a conftest module.

Run from `backend/`:

```bash
ENV=testing uv run pytest app_test/unit
ENV=testing uv run pytest app_test/integration -m "not firebase"
ENV=testing uv run pytest app_test/e2e -m "not firebase"
ENV=testing uv run pytest app_test/integration app_test/e2e -m firebase
uv run ruff check app_test
```

Existing API fixtures still disable application startup and override dependencies,
including Firebase user creation and authenticated identities. Their placement in
`e2e/` does not imply that those overrides have been removed. Test the real
startup/authentication boundary in a separately reviewed change.

Firebase cases require `ENV=testing`, `RUN_FIREBASE_STORAGE_TESTS=1`, an allowed
`FIREBASE_PROJECT_ID`, matching test credentials/bucket settings, and local Auth
and Storage emulators. Cloud parameters carry the `firebase` marker and skip
without explicit opt-in. Existing cloud cleanup clears the configured test
bucket: use a dedicated emulator bucket and do not run cloud cases in parallel
until namespace isolation is implemented and reviewed.

Some historical tests still reference removed services or conflicting behavior.
Keep their assertions visible; do not silently skip them, remove them, or change
expectations to make the reorganization pass. Dormant sources and unused legacy
support remain unactivated pending a separate coverage review.
