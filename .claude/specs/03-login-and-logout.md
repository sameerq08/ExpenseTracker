# Spec: Login And Logout

## Overview

Implements authentication for existing users: signing in with an email/password against the
`users` table created in Step 01 and populated by Step 02's registration flow, and signing
out by clearing the session. Right now `/login` only renders a static form (`GET`, no `POST`
handler) and `/logout` is a plain-text stub. This step makes the `session["user_id"]` pattern
introduced during registration a two-way mechanism — users can now establish a session by
logging in, not only by registering, and can end it. It unblocks Step 04 (Profile) and every
later logged-in-only route, since those need a real way for a returning user to authenticate
without re-registering.

## Depends on

- Step 01 — Database setup (`users` table, `get_db()`, `init_db()`, `seed_db()`) — complete.
- Step 02 — Registration (`users` rows with hashed passwords exist; `session["user_id"]`
  convention established in `app.py`'s `/register` route) — complete.

## Routes

- `GET /login` — renders the sign-in form (already exists, unchanged) — public
- `POST /login` — validates credentials, starts the session, redirects to profile — public
- `GET /logout` — clears the session, redirects to the landing page — logged-in
  (works even if called while logged out; it just becomes a no-op redirect)

If no new routes: N/A — one new route (`POST /login`) is added; `GET /login` is reused, and
the existing `/logout` stub is replaced with a working implementation (route path unchanged).

## Database changes

No database changes. The existing `users` table (`id`, `name`, `email` UNIQUE, `password_hash`,
`created_at`) already supports login as-is. Verified against `database/db.py`.

## Templates

- Create: none
- Modify: `templates/login.html` — render `{{ error }}` messages already supported via the
  existing `.auth-error` block; repopulate the submitted `email` value on validation failure
  (e.g. `value="{{ email or '' }}"`), matching the pattern already used in
  `templates/register.html`

## Files to change

- `app.py`:
  - add `POST` handling to the `/login` route (validate, look up user, verify password,
    set session, redirect)
  - replace the `/logout` stub with a real implementation (clear session, redirect)
  - import `check_password_hash` from `werkzeug.security` (not yet imported; `generate_password_hash`
    is already imported and used by `/register`)
- `templates/login.html` — re-populate submitted `email` value on error, per above

## Files to create

None.

## New dependencies

No new dependencies.

## Rules for implementation

- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug (`check_password_hash` to verify on login; passwords are
  never re-hashed or re-written here)
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- Validate server-side even though the form has HTML5 `required`/`type` attributes:
  - `email`: required, non-empty after `.strip()`, lowercased before lookup (matches the
    lowercase-on-write convention from Step 02's registration)
  - `password`: required, non-empty (no minimum-length check here — that belongs to
    registration, not login)
- Look up the user by email with a single parameterised `SELECT`; if no row is found, or the
  row is found but `check_password_hash(row["password_hash"], password)` is `False`, show one
  generic error — `"Invalid email or password."` — via the existing `{{ error }}` block. Do
  not reveal whether the email exists or the password was wrong; use the same message and
  code path for both cases so failed login attempts can't be used to enumerate registered
  emails
- On success: store `session["user_id"]` (same convention as `/register`), redirect to
  `/profile` (the Step 04 stub is fine as a redirect target for now)
- `/logout`: remove `user_id` from the session (`session.pop("user_id", None)` — safe to call
  whether or not the key exists) and redirect to `/` (landing page)
- Keep each route a single function — no new blueprints/files for these two routes

## Definition of done

- Visiting `/login` still renders the existing form unchanged
- Logging in with the seeded demo user's credentials (`demo@spendly.com` / `demo123`)
  redirects away from `/login` and sets `session["user_id"]` to that user's id
- Logging in with a correct email but wrong password re-renders `/login` with
  "Invalid email or password." and does not set a session
- Logging in with an email that doesn't exist in `users` re-renders `/login` with the exact
  same "Invalid email or password." message (not a different one) and does not set a session
- Logging in with a missing email or missing password re-renders `/login` with an appropriate
  error and does not query the database for a password check
- Visiting `/logout` after being logged in clears `session["user_id"]` and redirects to `/`
- Visiting `/logout` while not logged in does not raise an error and still redirects to `/`
- All queries use parameterised queries (`?` placeholders), verified by inspection of `app.py`
