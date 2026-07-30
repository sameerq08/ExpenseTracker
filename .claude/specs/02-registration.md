# Spec: Registration

## Overview

Implements account creation so a visitor can become a Spendly user. Right now `/register`
only renders a static form (`GET`) with no `POST` handler — submitting it does nothing.
This step wires that form up to the `users` table: validating input, hashing the password,
inserting the row, and starting a logged-in session. It is the first feature that turns
Spendly from a static template shell into a working app, and every later step (login,
profile, expenses) depends on real users existing in the database.

## Depends on

- Step 01 — Database setup (`users` table, `get_db()`, `init_db()`, `seed_db()`) — complete.

## Routes

- `GET /register` — renders the registration form (already exists, unchanged) — public
- `POST /register` — validates input, creates the user, starts the session, redirects to profile — public

If no new routes: N/A — one new route (`POST /register`) is added; `GET /register` is reused.

## Database changes

No database changes. The existing `users` table (`id`, `name`, `email` UNIQUE, `password_hash`,
`created_at`) already supports registration as-is. Verified against `database/db.py`.

## Templates

- Create: none
- Modify: `templates/register.html` — render `{{ error }}` messages already supported via the
  existing `.auth-error` block; repopulate `name`/`email` field values on validation failure
  (e.g. `value="{{ name or '' }}"`) so the user doesn't have to retype them

## Files to change

- `app.py` — add `POST` handling to the `/register` route (validate, hash, insert, set session,
  redirect); import `session` from `flask`; configure `app.secret_key`
- `templates/register.html` — re-populate submitted values on error, per above

## Files to create

None.

## New dependencies

No new dependencies.

## Rules for implementation

- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug (`generate_password_hash` on write; this step only writes)
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- Validate server-side even though the form has HTML5 `required`/`type` attributes:
  - `name`: required, non-empty after `.strip()`
  - `email`: required, non-empty after `.strip()`, lowercased before storing/checking
  - `password`: required, minimum 8 characters (matches the form's placeholder copy)
  - Duplicate email (`UNIQUE` constraint or a pre-check `SELECT`) must show
    `"An account with this email already exists."` via the existing `{{ error }}` block,
    not raise an unhandled `sqlite3.IntegrityError`
- On success: hash the password, insert the user, store `session["user_id"]`, redirect to
  `/profile` (the Step 04 stub is fine as a redirect target for now)
- Keep the route a single function — no new blueprints/files for one route

## Definition of done

- Visiting `/register` still renders the existing form unchanged
- Submitting the form with a new name/email/password (≥8 chars) creates a row in `users`
  with a hashed (not plaintext) password, and redirects away from `/register`
- After successful registration, the session contains a `user_id` matching the new row
- Submitting with an email already in `users` re-renders `/register` with the error
  "An account with this email already exists." and does not create a duplicate row
- Submitting with a missing name, missing/invalid email, or password under 8 characters
  re-renders `/register` with an appropriate error and does not touch the database
- Restarting the app (`init_db()`/`seed_db()` on startup) does not affect or duplicate
  newly registered users
- All inserts use parameterised queries (`?` placeholders), verified by inspection of `app.py`
