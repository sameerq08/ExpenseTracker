---
name: spendly-frontend-design
description: Build or extend frontend pages (Jinja templates, CSS, Flask routes) for the Spendly expense tracker so they match the existing design system and project conventions exactly. Use this whenever the user asks to add a new screen or page, design a UI for a feature, redesign an existing page, add a dashboard/list/form view, or otherwise touch templates/, static/css/style.css, or the frontend-facing routes in app.py for this project — even if they don't say "design" explicitly (e.g. "build the categories page", "add a settings screen", "make the expense list look better").
---

# Spendly Frontend Design

Spendly is a Flask + SQLite expense tracker built step-by-step, with each roadmap step specced
in `.claude/specs/` before implementation (see `CLAUDE.md` at the project root — read it first,
it overrides defaults). This skill captures the design system and page-building conventions
already established by `landing.html`, `login.html`, `register.html`, `profile.html`, and the
dashboard/expenses/categories/add-edit-expense pages, so new pages look like they were built by
the same person in the same sitting rather than bolted on.

## Before writing anything

Read `static/css/style.css` (the `:root` variable block especially) and one or two existing
templates similar to what you're building (an auth page if it's a form, `profile.html` or
`dashboard.html` if it's a data view). The variables and class patterns below are a summary —
the actual files are the source of truth and may have grown since this was written.

## Design tokens (never hardcode hex values — always use these)

- Ink/text: `--ink` (near-black), `--ink-soft`, `--ink-muted`, `--ink-faint`
- Surfaces: `--paper` (page background, warm off-white), `--paper-warm` (section background),
  `--paper-card` (white card background)
- Accent: `--accent` (dark green, primary brand color), `--accent-light` (pale green for
  badges/icons), `--accent-2` (warm orange, secondary), `--accent-2-light`
- Status: `--danger` / `--danger-light` for destructive actions and errors
- Borders: `--border`, `--border-soft`
- Fonts: `--font-display` (DM Serif Display — headings, big numbers, page titles) and
  `--font-body` (DM Sans — everything else)
- Radius: `--radius-sm` (buttons, inputs), `--radius-md` (cards), `--radius-lg` (hero visuals)
- `--max-width` for full-width sections, `--auth-width` for narrow single-column forms

## Page anatomy

Every page is `{% extends "base.html" %}` with a `title` block and a `content` block. Inside
`content`, wrap everything in one outer `<section class="{page}-section">` containing one
`<div class="{page}-inner">`. This outer wrapper owns the `padding` and `max-width: var(--max-width);
margin: 0 auto;` — individual blocks inside never set their own max-width. Follow this naming
pattern (it's what `dashboard-section`/`dashboard-inner`, `expenses-section`/`expenses-inner`,
`profile-section`/`profile-inner` already do) so a new page's CSS slots in the same way.
Use the company logo on all pages via `static/img/logo.avif` (already copied there from
`.claude/skills/spendly-frontend-design/comlogo.avif`) — `base.html` renders it in both the
nav (`.brand-logo`) and footer (`.brand-logo.footer-logo`), so new pages get it automatically
by extending `base.html`; no per-page logo markup needed.

Two established header patterns, pick whichever fits:
- **Data page header** (dashboard, expenses, categories): a flex row, title (`font-display`,
  ~2rem) + subtitle on the left, primary action button on the right, wraps on mobile. See
  `.dashboard-header` / `.expenses-header`.
- **Auth-style header** (forms, single-focus pages): centered `auth-header` with `auth-title` +
  `auth-subtitle` above a single `auth-card`.

## Component glossary (reuse before inventing new classes)

- **Cards**: `.profile-block` / `.dashboard-block` / `.category-card` — white card, border,
  `radius-md`, padding. Use whichever the closest existing page uses; don't invent a fourth card
  class unless the layout genuinely differs (e.g. `category-card` is a grid item, not a full-width
  block).
- **Stat tiles**: `.stats-row` (grid) + `.stat-tile` (`stat-label` uppercase muted + `stat-value`
  in display font). `.stats-row-4` exists for a 4-column variant.
- **Category bars**: `.mock-bars` / `.mock-bar-row` / `.mock-bar-track` / `.mock-bar` for any
  "spend by category" visualization. Color variants `.mock-bar-2` through `.mock-bar-7` are
  defined for up to 7 series — there are exactly 7 fixed categories (see below), so this always
  covers a full breakdown without adding new colors.
- **Tables**: `.tx-table` for any list of transactions — has an optional trailing
  `.tx-actions` cell (`.tx-action-edit` link + a `.tx-delete-form` containing a
  `.tx-action-delete` submit button, wired with a `confirm()` in `onsubmit`).
- **Category badges**: `.cat-badge` base + `.cat-{category|lower}` modifier (`cat-food`,
  `cat-transport`, `cat-bills`, `cat-health`, `cat-entertainment`, `cat-shopping`, `cat-other`
  are all defined with distinct colors).
- **Forms**: `.form-group` > `label` + `.form-input` (add `.form-select` for `<select>` — it
  handles the dropdown chevron). `.form-row` puts two `.form-group`s side by side (used for
  amount + date). Submit with `.btn-submit` (full-width, dark); secondary text link out with
  `.btn-cancel`; destructive standalone action with `.btn-danger-outline`.
- **Buttons elsewhere**: `.btn-primary` (dark, filled — main CTA), `.btn-ghost` (outlined,
  secondary).
- **Filters**: `.filter-chips` + `.filter-chip` (add `.filter-chip-active` on the selected one)
  — pill-shaped links, used for category filtering on the expenses list.
- **Empty states**: `.empty-state` block with `.empty-state-icon`, `.empty-state-title`,
  `.empty-state-body`, and a CTA button. Always include one for any list/table view — don't let
  a page render blank when there's no data.
- **Nav**: `base.html` already branches on `session.user_id` — logged-in users see the app nav
  (`.nav-links-app`, with `.nav-active` applied via `request.endpoint` matching), logged-out
  users see the marketing nav. Add a link there when a new top-level page is added; don't create
  a second nav.

## The fixed category list

`Food, Transport, Bills, Health, Entertainment, Shopping, Other` — defined once as `CATEGORIES`
in `database/db.py`. Always import and pass this rather than hardcoding the list in a route or
template, so a future change to the category list doesn't require hunting through pages.

## The mock-data-first pattern

Several roadmap steps (add/edit/delete expense) are "Not started" per `CLAUDE.md`, but the pages
still need to look and feel finished for design review. The established pattern (see
`profile.html`, `dashboard.html`, `expenses.html`, `categories.html`) is:

1. Build the template as if the data were real — hardcode realistic values or accept a context
   variable with realistic shape.
2. Wire a real Flask route with `@login_required` that renders the template. If persistence
   logic doesn't exist yet, GET renders normally and POST redirects back without saving — leave
   a short comment noting which numbered roadmap step will add the real read/write, e.g.:
   ```python
   # Frontend-design pass only — no persistence yet. Real INSERT logic
   # lands with Step 07 in the roadmap.
   ```
3. Never leave a plain-text stub (`"coming in Step N"`) once a template exists for that route —
   replace it, matching the existing instruction in `CLAUDE.md` to "replace the stub, don't
   remove the route."

This keeps the app browsable end-to-end at every point in the roadmap, and means the eventual
backend step is "swap hardcoded data for a query," not "build the page."

## Verifying without running the server

`pip install` may not have network access in a sandboxed session, so `python app.py` can fail
even though the code is fine. Rendering the templates directly with `jinja2.Environment` catches
template syntax errors, bad filters, and mismatched `{% block %}` tags without needing Flask
installed:

```python
from jinja2 import Environment, FileSystemLoader

env = Environment(loader=FileSystemLoader("templates"))
env.globals["url_for"] = lambda endpoint, **kw: f"/{endpoint}"  # stub is fine for a syntax check
tpl = env.get_template("new_page.html")
tpl.render(session={"user_id": 1}, request=type("R", (), {"endpoint": "new_page"})(), **your_context)
```

Render every new template with both a populated context and an empty/edge-case context (empty
list, missing optional field) — several pages here have an empty state that's easy to forget to
exercise. If Flask *is* runnable, still prefer starting it and hitting routes with `curl` over
just eyeballing the template source.

## Rules carried over from CLAUDE.md (don't relitigate these per page)

- No SQLAlchemy or ORMs — raw `sqlite3` only, parameterized queries.
- Passwords via `werkzeug.security`, never plaintext.
- CSS variables only, no hardcoded hex.
- Every template extends `base.html`.
- Routes that require login use the shared `login_required` decorator from `app.py` — don't
  duplicate the session check inline.
