# Spec: Profile Page

## Overview

Implements the logged-in user's profile page: viewing account details (name, email, member
since) and a lightweight summary of their activity (total expenses logged, total spent).
Right now `/profile` is a plain-text stub reachable by anyone, logged in or not — this step
replaces it with a real template and introduces the project's first "logged-in required"
route, since a profile page only makes sense for an authenticated user. Both `/register` and
`/login` already redirect to `/profile` on success, so this step is what makes that redirect
land somewhere real. It also establishes the `login_required` pattern that Steps 07–09 (add /
edit / delete expense) will reuse, since those are logged-in-only too.

## Depends on

- Step 01 — Database setup (`users` and `expenses` tables, `get_db()`) — complete.
- Step 02 — Registration (`users` rows exist; `session["user_id"]` convention established) —
  complete.
- Step 03 — Login / Logout (`session["user_id"]` is set on login, cleared on logout) —
  complete.

## Routes

- `GET /profile` — renders the profile page for the logged-in user (name, email, member
  since, expense count, total spent) — logged-in only; unauthenticated visitors are redirected
  to `/login`

No other new routes.

## Database changes

No database changes. `users` (`id`, `name`, `email`, `password_hash`, `created_at`) and
`expenses` (`id`, `user_id`, `amount`, `category`, `date`, `description`, `created_at`)
already support everything this page needs. Verified against `database/db.py`. The expense
count and total spent are computed with a read-only aggregate query
(`SELECT COUNT(*), COALESCE(SUM(amount), 0) FROM expenses WHERE user_id = ?`), no new columns
or tables required.

## Templates

Create: 'templates/profile.html' - full profile page extending 'base.html'; contains four sections:
1. **User info card** - avatar initials, name, email, member-since date (all hardcoded)
2. **Summary stats row** - total spent, number of transactions, top category (hardcoded)
3. **Transaction history table** - list of recent expenses with date, description, category badge, amount (hardcoded rows)
4. **Category breakdown** - per-category totals displayed as a simple list or progress-bar rows (hardcoded)

## Files to change

- `app.py`:
  - add a `login_required` decorator (checks `session.get("user_id")`; redirects to `/login`
    with a `next` query param if missing) placed near the top of the routes section, above
    `/profile`
  - replace the `/profile` stub with a real implementation: apply `@login_required`, fetch the
    user row and the expense aggregate for `session["user_id"]`, render `profile.html`
  - `/login`'s existing `GET` handler should honor `?next=` when present after this change (if
    a `next` value is present in the query string on successful login, redirect there instead
    of hardcoding `/profile`); if absent, keep redirecting to `/profile` as today

## Files to create

- `templates/profile.html`

## New dependencies

No new dependencies.

## Rules for implementation

- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug (unchanged by this step — profile page is read-only, no
  password change here)
- Use CSS variables from `style.css`; never hardcode hex values
- All templates extend `base.html`
- `login_required` must be a small decorator (`functools.wraps`) applied with `@login_required`
  above `@app.route` — do not duplicate the session check inline in `/profile` or any future
  route
- If `session.get("user_id")` is missing, redirect to `/login?next=/profile` rather than
  raising an error or showing a blank page
- Look up the user with a single parameterised `SELECT ... WHERE id = ?`; if the id in the
  session doesn't correspond to a row (e.g. stale session), pop the session key and redirect to
  `/login` rather than raising a 500
- Keep the aggregate query separate from the user lookup — two simple parameterised queries,
  not a hand-rolled join
- No editing functionality (name/email/password changes) in this step — display only; that is
  out of scope for Step 04 as scoped on the roadmap

## Definition of done

- Visiting `/profile` while logged out redirects to `/login` (with `?next=/profile` in the
  URL) instead of showing the old "coming in Step 4" text
- Logging in as the seeded demo user (`demo@spendly.com` / `demo123`) and visiting `/profile`
  shows their name, email, and a "member since" date
- The profile page shows the correct expense count and total spent for the logged-in user,
  matching what's in the `expenses` table for that `user_id`
- A newly registered user with no expenses sees an expense count of 0 and a total spent of
  $0.00 (not an error or blank page)
- Logging out and then visiting `/profile` again redirects to `/login`
- Successfully logging in from `/login?next=/profile` (e.g. by visiting `/profile` first while
  logged out) redirects back to `/profile` after authentication, not just to `/profile`
  unconditionally by hardcoding
- All queries use parameterised queries (`?` placeholders), verified by inspection of `app.py`
- `templates/profile.html` extends `base.html` and uses existing CSS variables, no hardcoded
  hex colors
