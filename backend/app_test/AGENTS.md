# Shared test support

Tests are organized by the boundary they exercise:

- `tests/unit/` isolates functions and classes. Injected dependency doubles are
  appropriate here; these tests do not request database setup or role seeding.
- `tests/integration/` composes real components, including database-backed
  repositories, access gates, services, and dependency wiring.
- `tests/end2end/` sends HTTP requests through real application workflows and
  checks client-visible responses. Route registration checks live in integration.

The root `conftest.py` registers shared fixtures and assigns the `unit`,
`integration`, and `end2end` markers according to each test's directory.
Database fixtures are opt-in. `database.py` creates a fresh SQLite engine for
each requesting test


Run from `backend/`:

```bash
APP_ENV=testing ENV=testing .venv/bin/pytest -q tests/unit
APP_ENV=testing ENV=testing .venv/bin/pytest -q -m 'not firebase'
APP_ENV=testing ENV=testing .venv/bin/pytest -q tests/integration/processing
APP_ENV=testing ENV=testing .venv/bin/pytest -q tests/end2end
.venv/bin/ruff check tests
```

Tests marked `firebase` integrate with Firebase emulators. Run them with
`-m firebase` after configuring and starting the emulators. Their existing
fixtures require a test environment, an allowed test project, local emulator
hosts, and `RUN_FIREBASE_STORAGE_TESTS=1`.
