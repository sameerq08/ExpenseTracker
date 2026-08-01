# Spec: Profile Page Backend Route

## Overview

Wires real data into `/profile`. Step 04 built the `/profile` route and template as a
frontend-design pass: the route already queries an expense count/total aggregate but
discards the result, and `templates/profile.html` renders hardcoded stats (`$1,284.50`,
`42` transactions, `Food` as top category), a hardcoded recent-transactions table, and a
hardcoded category breakdown. This step replaces every hardcoded value on the profile page
with data read from the `expenses` table for the logged-in user, so the page reflects what
that user has actually logged.

## Depends on

- Step 01 — Database setup (`users` and `expenses` tables, `get_db()`) — complete.
- Step 02 — Registration (`users` rows exist; `session["user_id"]` convention established) —
  complete.
- Step 03 — Login / Logout (`session["user_id"]` set on login, cleared on logout) — complete.
- Step 04 — Profile page (`/profile` route, `login_required` decorator, `profile.html`
  template) — complete; this step extends it, it does not replace it.

## Routes

- `GET /profile` — existing route, no new route. Behavior changes: the aggregate query
  result is now captured and passed to the template, and two new read-only queries are
  added (recent transactions, category breakdown) — logged-in only, same as today.

No other new routes.

## Database changes

No database changes. `expenses` (`id`, `user_id`, `amount`, `category`, `date`,
`description`, `created_at`) already supports everything this page needs. Verified against
`database/db.py`. Three read-only queries against existing tables/columns:

1. Aggregate (already present in `app.py`, currently discarded):
   `SELECT COUNT(*), COALESCE(SUM(amount), 0) FROM expenses WHERE user_id = ?`
2. Recent transactions (new): most recent 5 expenses for the user, ordered by `date`
   descending, e.g.
   `SELECT date, description, category, amount FROM expenses WHERE user_id = ? ORDER BY date DESC, id DESC LIMIT 5`
3. Category breakdown (new): per-category totals for the user, e.g.
   `SELECT category, SUM(amount) AS total FROM expenses WHERE user_id = ? GROUP BY category ORDER BY total DESC`
   — "top category" for the stats row is the first row of this result (or `None` if the
   user has no expenses).

## Templates

Modify: `templates/profile.html`
- Stats row: replace hardcoded `$1,284.50` / `42` / `Food` with the real total spent,
  transaction count, and top category passed from the route. If the user has no expenses,
  show `$0.00`, `0`, and `—` (em dash) respectively.
- Recent transactions table: replace the 5 hardcoded `<tr>` rows with a Jinja `{% for %}`
  loop over the recent-transactions query result. If there are no expenses, show a single
  row (or empty-state message) instead of an empty table body.
- Category breakdown: replace the 4 hardcoded `mock-bar-row` divs with a Jinja loop over
  the category-breakdown query result. Bar width is each category's total as a percentage
  of the overall total spent (round to nearest whole percent). If the user has no expenses,
  show an empty-state message instead of the bars.

No new templates.

## Files to change

- `app.py`:
  - `/profile` route: capture the existing aggregate query into named variables
    (`expense_count`, `total_spent`) instead of discarding the `fetchone()` result
  - add the recent-transactions query (limit 5, newest first)
  - add the category-breakdown query (grouped, ordered by total descending); derive
    `top_category` as the first row's category, or `None` if the list is empty
  - pass `expense_count`, `total_spent`, `top_category`, `recent_expenses`, and
    `category_breakdown` into the `render_template("profile.html", ...)` call
- `templates/profile.html`:
  - stats row, recent-transactions table, and category-breakdown block updated per
    "Templates" above to render the passed-in data instead of hardcoded markup

## Files to create

None.

## New dependencies

No new dependencies.

## Rules for implementation

- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug (unaffected by this step — no password handling here)
- Use CSS variables from `style.css`; never hardcode hex values
- All templates extend `base.html`
- Keep the three queries (aggregate, recent transactions, category breakdown) as separate
  simple parameterised queries, not a hand-rolled join
- Format currency in Python before passing to the template (e.g. `f"{total_spent:.2f}"` or
  equivalent) rather than doing float formatting in Jinja
- Preserve existing CSS classes (`stat-tile`, `tx-table`, `cat-badge cat-<category>`,
  `mock-bar-row`, etc.) so no CSS changes are needed — only the values inside them change
- Handle the zero-expenses case explicitly for every section (stats, table, breakdown) —
  no section should render blank, throw, or divide by zero
- No editing functionality (name/email/password changes) in this step — still display only;
  that remains out of scope per Step 04's original scoping

## Definition of done

- Visiting `/profile` as the seeded demo user (`demo@spendly.com` / `demo123`) shows total
  spent, transaction count, and top category computed from that user's actual `expenses`
  rows, not the old hardcoded `$1,284.50` / `42` / `Food`
- The recent-transactions table on `/profile` shows up to 5 real rows from the `expenses`
  table for the logged-in user, most recent first, matching what's in the database
- The category breakdown on `/profile` shows one row per category the user has actually
  spent in, with correct totals and bar widths proportional to total spent
- A newly registered user with zero expenses sees `$0.00` total spent, `0` transactions,
  `—` top category, an empty-state message in place of the transactions table, and an
  empty-state message in place of the category breakdown — no errors, no blank page
- `category` values shown always come from the fixed category list (Food, Transport, Bills,
  Health, Entertainment, Shopping, Other) since that's enforced at expense-creation time
- All new/changed queries use parameterised queries (`?` placeholders), verified by
  inspection of `app.py`
- `templates/profile.html` still extends `base.html` and uses only existing CSS
  classes/variables, no hardcoded hex colors or new CSS added
