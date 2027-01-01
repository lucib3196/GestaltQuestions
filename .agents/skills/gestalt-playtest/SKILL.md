---
name: gestalt-playtest
description: Use the local GestaltQuestions build in a browser to explore features, verify workflows, and document bugs during a playtest.
---

# GestaltQuestions playtest

## Prepare and verify access

Confirm the frontend and backend use the local Compose stack. The default
URLs are `http://localhost:5173` and `http://localhost:8000`. Before creating
or modifying an account, check the emulator banner in the UI and verify that
`FIREBASE_AUTH_EMULATOR_HOST` and `STORAGE_EMULATOR_HOST` in the running
Compose backend point to the local emulators.

Prefer the Playwright MCP tools when available. Use a separate browser
session when checking signed-out behavior.

### Create or reuse a developer playtest account

1. Reuse a signed-in playtest session or look for
   `/tmp/gestalt-playtest-account-*.json`. Read `email` and `password` directly
   into the login automation. Keep credentials out of command output,
   screenshots, reports, and the repository. Temporary files may disappear
   between sessions.
2. If no usable account exists, send `POST /users/` to the local backend.
   Put `first_name`, `last_name`, `username`, `email`, and `password` in the
   `user` object. Generate a unique test email, username, and password.
   Set these fields alongside `user` at the top level of the request.

   ```json
   {
     "role": "developer",
     "institution": "University of California, Riverside"
   }
   ```

3. Save the credentials to `/tmp/gestalt-playtest-account-<id>.json` with
   mode `0600` using the returned internal `id`. Verify that `roles` includes
   `developer` and the account has an institution.
4. Create or retrieve the developer profile with
   `POST /developer/profile/{user_id}` using that internal ID. Verify HTTP
   200 and confirm the returned `user_id` matches the account.
5. Sign in through `/login` or reload the existing session after profile
   setup. Open `/question_builder` and confirm that both **My Questions**
   and **New Question** are visible.

### Troubleshooting

- Workspace access requires both the developer role and a developer profile.
  Profile creation requires an institution. Check the signed-in `GET /users/`
  response for the account ID, roles, and institution. If workspace
  verification fails, inspect `GET /developer/profile/`.
- When testing signup itself, use the signup UI. Check whether the account
  was created before retrying if the browser missed the response.

## Playtest the build

- Use the browser as the main way to exercise the app. Follow the current
  session's goals. For an open-ended session, sample a variety of available
  workflows and follow promising issues far enough to reproduce them.
- Create representative test data as needed within the session's scope.
  Give new records a `Playtest` prefix so they are easy to identify. Use the
  API for account setup and diagnostics. Verify user-facing behavior in the UI.
- Check important state transitions, including whether changes survive reload
  and whether signed-out or other role-specific views behave as expected when
  relevant to the session.
- Capture screenshots of useful states and failures. Report what worked,
  what failed, and what was blocked. For bugs, include reproduction steps,
  expected and actual behavior, and relevant browser or API evidence. List
  test records left behind.

## Capture evidence for a UI change

1. Open the affected route and reproduce the relevant state in the baseline
   build. Save the screenshot as `<screen-or-state>-before.png` and note the
   route, viewport, and test data needed to recreate it.
2. Open the updated build with the same setup and capture
   `<screen-or-state>-after.png`. Capture additional pairs when distinct states
   changed, such as an empty view and a populated view.
3. For a flow or animation, use browser video or screen recording to capture
   the updated interaction from just before the triggering action through the
   final visible state. Save it as a short MP4, WebM, or GIF. Verify that the
   clip plays and shows the complete interaction.
4. Save the artifacts in the session's artifact location, or in a dedicated
   directory under `/tmp` for local runs. Use disposable test data and check
   that the captures contain no credentials. Provide links to the files with
   a brief caption identifying the change.
