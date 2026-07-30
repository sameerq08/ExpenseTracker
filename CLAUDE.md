# Spendly — Expense Tracker

A step-by-step Flask + SQLite expense tracker built as a learning project. Each roadmap step
is specced in `.claude/specs/` before implementation.

## Roadmap

| Step | Feature | Status |
|------|---------|--------|
| 01 | Database setup (schema, `get_db`/`init_db`/`seed_db`) | Complete |
| 02 | Registration | Not started |
| 03 | Login / Logout | Not started |
| 04 | Profile | Not started |
| 07 | Add expense | Not started |
| 08 | Edit expense | Not started |
| 09 | Delete expense | Not started |

Placeholder routes for steps 3, 4, 7, 8, 9 already exist in `app.py` as stubs returning
plain strings ("coming in Step N") — replace the stub, don't remove the route.

## Stack

- Flask (no blueprints yet — all routes live in `app.py`)
- SQLite via the standard library `sqlite3` module — no ORM
- Jinja2 templates in `templates/`, all extending `templates/base.html`
- Plain CSS in `static/css/style.css` using CSS custom properties (no framework)
- werkzeug for password hashing

## Database conventions

- Schema and helpers live in `database/db.py`: `get_db()`, `init_db()`, `seed_db()`
- `get_db()` opens `expense_tracker.db` in the project root, sets `row_factory = sqlite3.Row`,
  and enables `PRAGMA foreign_keys = ON`
- Tables: `users` (id, name, email UNIQUE, password_hash, created_at) and
  `expenses` (id, user_id FK, amount REAL, category, date TEXT `YYYY-MM-DD`, description, created_at)
- Fixed category list: Food, Transport, Bills, Health, Entertainment, Shopping, Other

## Rules for implementation

- No SQLAlchemy or other ORMs — raw `sqlite3` only
- Parameterized queries only — never string-format values into SQL
- Passwords hashed with `werkzeug.security.generate_password_hash` /
  `check_password_hash` — never store plaintext
- Use CSS variables from `style.css`; avoid hardcoding hex colors
- All templates extend `base.html`
