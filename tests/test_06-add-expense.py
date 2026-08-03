"""
Tests for Step 06 — Add Expense.

Derived strictly from `.claude/specs/06-add-expense.md`. Covers:
- GET /expenses/add renders the form (unchanged behavior) for a logged-in user
- GET/POST /expenses/add while logged out redirects to /login
- POST with valid data inserts a real row into `expenses` with the correct
  user_id, amount, category, date, and description, then redirects to /expenses
- The newly-added expense appears in the /expenses list (no MOCK_EXPENSES
  reliance for that entry)
- Validation: missing/blank amount, zero amount, negative amount, and
  non-numeric amount are all rejected, form is re-rendered, no row inserted
- Validation: category outside the fixed CATEGORIES list is rejected
- Validation: malformed date is rejected
- user_id on the inserted row always comes from the session, never from
  client-supplied form data (an attempt to spoof user_id is ignored)
- Existing pages (/expenses, /dashboard, /profile) still function for a
  logged-in user after this feature lands
"""

import pytest
from werkzeug.security import generate_password_hash

import app as app_module
import database.db as db_module


# --------------------------------------------------------------------- #
# Fixtures                                                               #
# --------------------------------------------------------------------- #

@pytest.fixture
def client(tmp_path, monkeypatch):
    """Isolated on-disk sqlite DB per test, matching tests/test_register.py."""
    monkeypatch.setattr(db_module, "DB_PATH", str(tmp_path / "test.db"))
    db_module.init_db()

    conn = db_module.get_db()
    conn.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        ("Demo User", "demo@spendly.com", generate_password_hash("demo123")),
    )
    conn.commit()
    conn.close()

    app_module.app.testing = True
    with app_module.app.test_client() as test_client:
        yield test_client


@pytest.fixture
def auth_client(client):
    """A test client logged in as the seeded Demo User."""
    client.post("/login", data={"email": "demo@spendly.com", "password": "demo123"})
    return client


def _user_id(email="demo@spendly.com"):
    conn = db_module.get_db()
    row = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    conn.close()
    return row["id"]


def _expense_count():
    conn = db_module.get_db()
    count = conn.execute("SELECT COUNT(*) FROM expenses").fetchone()[0]
    conn.close()
    return count


def _valid_payload(**overrides):
    payload = {
        "amount": "42.50",
        "category": "Food",
        "date": "2026-08-01",
        "description": "Weekly groceries",
    }
    payload.update(overrides)
    return payload


# --------------------------------------------------------------------- #
# Auth guard                                                             #
# --------------------------------------------------------------------- #

class TestAddExpenseAuthGuard:
    def test_get_add_expense_logged_out_redirects_to_login(self, client):
        response = client.get("/expenses/add")
        assert response.status_code == 302
        assert "/login" in response.headers["Location"]

    def test_post_add_expense_logged_out_redirects_to_login_and_does_not_insert(self, client):
        before = _expense_count()

        response = client.post("/expenses/add", data=_valid_payload())

        assert response.status_code == 302
        assert "/login" in response.headers["Location"]
        assert _expense_count() == before, "Logged-out POST must not insert an expense row"


# --------------------------------------------------------------------- #
# GET renders the form                                                   #
# --------------------------------------------------------------------- #

class TestAddExpenseFormRendering:
    def test_get_add_expense_logged_in_renders_form(self, auth_client):
        response = auth_client.get("/expenses/add")
        assert response.status_code == 200
        assert b'name="amount"' in response.data
        assert b'name="category"' in response.data
        assert b'name="date"' in response.data

    def test_get_add_expense_lists_all_fixed_categories(self, auth_client):
        response = auth_client.get("/expenses/add")
        assert response.status_code == 200
        for category in db_module.CATEGORIES:
            assert category.encode() in response.data, (
                f"Expected category '{category}' option in add-expense form"
            )


# --------------------------------------------------------------------- #
# Happy path — valid submission creates a row and redirects               #
# --------------------------------------------------------------------- #

class TestAddExpenseHappyPath:
    def test_valid_submission_inserts_row_and_redirects(self, auth_client):
        before = _expense_count()
        user_id = _user_id()

        response = auth_client.post(
            "/expenses/add",
            data=_valid_payload(
                amount="42.50", category="Food", date="2026-08-01", description="Weekly groceries"
            ),
        )

        assert response.status_code == 302
        assert response.headers["Location"] in ("/expenses", "http://localhost/expenses"), (
            "Successful add should redirect to /expenses"
        )
        assert _expense_count() == before + 1

        conn = db_module.get_db()
        row = conn.execute(
            "SELECT user_id, amount, category, date, description FROM expenses "
            "WHERE description = ?",
            ("Weekly groceries",),
        ).fetchone()
        conn.close()

        assert row is not None, "Expected the newly submitted expense to exist in the DB"
        assert row["user_id"] == user_id
        assert row["amount"] == pytest.approx(42.50)
        assert row["category"] == "Food"
        assert row["date"] == "2026-08-01"
        assert row["description"] == "Weekly groceries"

    def test_valid_submission_appears_in_expenses_list(self, auth_client):
        auth_client.post(
            "/expenses/add",
            data=_valid_payload(
                amount="17.00", category="Entertainment", date="2026-07-30", description="Concert ticket"
            ),
        )

        response = auth_client.get("/expenses")
        assert response.status_code == 200
        assert b"Concert ticket" in response.data, (
            "Newly added expense should appear in the /expenses list, "
            "not rely on MOCK_EXPENSES"
        )

    def test_valid_submission_allows_empty_description(self, auth_client):
        before = _expense_count()

        response = auth_client.post(
            "/expenses/add",
            data=_valid_payload(description=""),
        )

        # Spec does not list description as a required/validated field;
        # only amount/category/date validation is specified.
        assert response.status_code == 302
        assert _expense_count() == before + 1


# --------------------------------------------------------------------- #
# Amount validation                                                      #
# --------------------------------------------------------------------- #

class TestAddExpenseAmountValidation:
    @pytest.mark.parametrize(
        "bad_amount",
        ["", "0", "0.00", "-5", "-1.50", "abc", "12abc", "NaN", "  "],
        ids=["blank", "zero", "zero-decimal", "negative-int", "negative-decimal",
             "alpha", "mixed", "nan-literal", "whitespace"],
    )
    def test_invalid_amount_rejected_and_no_row_inserted(self, auth_client, bad_amount):
        before = _expense_count()

        response = auth_client.post(
            "/expenses/add",
            data=_valid_payload(amount=bad_amount),
        )

        assert response.status_code == 200, "Invalid amount should re-render the form, not redirect"
        assert _expense_count() == before, f"No row should be inserted for amount={bad_amount!r}"

    def test_valid_positive_decimal_amount_accepted(self, auth_client):
        before = _expense_count()

        response = auth_client.post(
            "/expenses/add",
            data=_valid_payload(amount="0.01"),
        )

        assert response.status_code == 302
        assert _expense_count() == before + 1


# --------------------------------------------------------------------- #
# Category validation                                                    #
# --------------------------------------------------------------------- #

class TestAddExpenseCategoryValidation:
    def test_category_outside_fixed_list_rejected(self, auth_client):
        before = _expense_count()

        response = auth_client.post(
            "/expenses/add",
            data=_valid_payload(category="NotARealCategory"),
        )

        assert response.status_code == 200
        assert _expense_count() == before, "Invalid category must not be inserted"

    def test_blank_category_rejected(self, auth_client):
        before = _expense_count()

        response = auth_client.post(
            "/expenses/add",
            data=_valid_payload(category=""),
        )

        assert response.status_code == 200
        assert _expense_count() == before

    @pytest.mark.parametrize("category", db_module.CATEGORIES)
    def test_each_fixed_category_accepted(self, auth_client, category):
        before = _expense_count()

        response = auth_client.post(
            "/expenses/add",
            data=_valid_payload(category=category, description=f"test-{category}"),
        )

        assert response.status_code == 302
        assert _expense_count() == before + 1

        conn = db_module.get_db()
        row = conn.execute(
            "SELECT category FROM expenses WHERE description = ?",
            (f"test-{category}",),
        ).fetchone()
        conn.close()
        assert row["category"] == category


# --------------------------------------------------------------------- #
# Date validation                                                        #
# --------------------------------------------------------------------- #

class TestAddExpenseDateValidation:
    @pytest.mark.parametrize(
        "bad_date",
        ["", "not-a-date", "2026-13-01", "2026-02-30", "08/01/2026", "2026/08/01", "2026-8-1"],
        ids=["blank", "garbage", "invalid-month", "invalid-day", "us-format",
             "slash-format", "unpadded"],
    )
    def test_malformed_date_rejected_and_no_row_inserted(self, auth_client, bad_date):
        before = _expense_count()

        response = auth_client.post(
            "/expenses/add",
            data=_valid_payload(date=bad_date),
        )

        assert response.status_code == 200
        assert _expense_count() == before, f"No row should be inserted for date={bad_date!r}"

    def test_valid_yyyy_mm_dd_date_accepted(self, auth_client):
        before = _expense_count()

        response = auth_client.post(
            "/expenses/add",
            data=_valid_payload(date="2026-01-15"),
        )

        assert response.status_code == 302
        assert _expense_count() == before + 1


# --------------------------------------------------------------------- #
# user_id must come from session, never client input                    #
# --------------------------------------------------------------------- #

class TestAddExpenseUserIdIntegrity:
    def test_client_supplied_user_id_is_ignored(self, auth_client):
        real_user_id = _user_id()
        spoofed_user_id = real_user_id + 999

        response = auth_client.post(
            "/expenses/add",
            data=_valid_payload(description="user-id-spoof-attempt", user_id=spoofed_user_id),
        )

        assert response.status_code == 302

        conn = db_module.get_db()
        row = conn.execute(
            "SELECT user_id FROM expenses WHERE description = ?",
            ("user-id-spoof-attempt",),
        ).fetchone()
        conn.close()

        assert row is not None
        assert row["user_id"] == real_user_id, (
            "user_id must always come from session, never client-supplied form data"
        )


# --------------------------------------------------------------------- #
# Regression: existing pages still work                                  #
# --------------------------------------------------------------------- #

class TestExistingPagesUnaffected:
    def test_expenses_list_still_renders(self, auth_client):
        response = auth_client.get("/expenses")
        assert response.status_code == 200

    def test_dashboard_still_renders(self, auth_client):
        response = auth_client.get("/dashboard")
        assert response.status_code == 200

    def test_profile_still_renders(self, auth_client):
        response = auth_client.get("/profile")
        assert response.status_code == 200
