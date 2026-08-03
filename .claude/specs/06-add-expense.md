# Spec: Add Expense

## Overview
Implements real persistence for adding an expense. The `/expenses/add` route and its
`add_expense.html` template already exist as a frontend-design pass (Step 04-era work) that
renders the form but does not write to the database — submitting it just redirects to
`/expenses` with no row created. This step replaces that placeholder with a real `INSERT`
against the `expenses` table, wires up validation, and stops the expense list from relying on
`MOCK_EXPENSES` for the newly-added row's category so the roadmap can move on to Edit (08) and
Delete (09), which depend on rows actually existing in SQLite.

## Depends on
- Step 01 (Database setup) — `expenses` table and `get_db()` must exist.
- Step 02 (Registration) / Step 03 (Login) — a logged-in `user_id` in the session is required
  to attribute the expense to a user.

## Routes
No new routes. Modifies the existing placeholder:
- `GET/POST /expenses/add` — logged-in — GET renders the form (unchanged); POST validates
  input and inserts a new row into `expenses` for the current session user, then redirects to
  `/expenses`.

## Database changes
No database changes. `expenses` table (id, user_id FK, amount REAL, category, date TEXT
`YYYY-MM-DD`, description, created_at) already supports everything this feature needs —
verified against `database/db.py`.

## Templates
- Create: none.
- Modify: `templates/add_expense.html` — add inline error display (amount/category/date
  validation messages), matching the pattern already used in `register.html`/`login.html`
  (re-render the form with `error` and the submitted values on failure).

## Files to change
- `app.py` — replace the `add_expense` POST branch with real validation + `INSERT INTO
  expenses`; remove the corresponding row's dependency on `MOCK_EXPENSES` where applicable.
- `templates/add_expense.html` — surface validation errors.

## Files to create
None.

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs — raw `sqlite3` only.
- Parameterized queries only — never string-format values into SQL.
- Passwords hashed with werkzeug — n/a to this feature, but do not touch auth code.
- Use CSS variables — avoid hardcoding hex values in any template changes.
- All templates extend `base.html`.
- `category` must be validated against the fixed `CATEGORIES` list from `database/db.py`
  before insert — reject anything else.
- `amount` must parse as a positive number; reject zero, negative, or non-numeric input.
- `date` must be a valid `YYYY-MM-DD` string; reject malformed dates.
- The inserted row's `user_id` must come from `session["user_id"]`, never from client input.

## Definition of done
- [ ] Submitting the add-expense form with valid data creates a new row in `expenses` with the
      correct `user_id`, `amount`, `category`, `date`, and `description`.
- [ ] After submitting, the user is redirected to `/expenses` and the new expense appears in
      the list (no more reliance on `MOCK_EXPENSES` for that entry).
- [ ] Submitting with a missing/invalid amount (blank, zero, negative, non-numeric) re-renders
      the form with an error and does not insert a row.
- [ ] Submitting with a category outside the fixed `CATEGORIES` list is rejected.
- [ ] Submitting with a malformed date is rejected.
- [ ] Visiting `/expenses/add` while logged out redirects to `/login`.
- [ ] Existing tests/pages (`/expenses`, `/dashboard`, `/profile`) still work unaffected.
