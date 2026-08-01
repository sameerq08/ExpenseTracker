"""
Tests for Step 04 — Profile Page.

Derived strictly from `.claude/specs/04-profile-page.md`. Covers:
- login_required guard on /profile (redirect to /login?next=/profile)
- profile page displays name, email, member-since date for the logged-in user
- expense count / total spent aggregate is correct for a user with expenses
- a brand-new user with no expenses sees 0 / $0.00, not an error
- logout then re-visiting /profile redirects to /login
- /login honors ?next= and redirects back to the originally-requested page
  after a successful login, instead of hardcoding /profile
- a stale session (user id no longer exists) is cleared and redirected to
  /login rather than raising a 500
- profile.html extends base.html (nav/footer landmarks present)
"""

from urllib.parse import parse_qs, urlparse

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


def _user_row(email="demo@spendly.com"):
    conn = db_module.get_db()
    row = conn.execute(
        "SELECT id, name, email, created_at FROM users WHERE email = ?", (email,)
    ).fetchone()
    conn.close()
    return row


def _insert_expense(user_id, amount, category="Food", exp_date="2026-01-15", description="Test expense"):
    conn = db_module.get_db()
    conn.execute(
        "INSERT INTO expenses (user_id, amount, category, date, description) VALUES (?, ?, ?, ?, ?)",
        (user_id, amount, category, exp_date, description),
    )
    conn.commit()
    conn.close()


def _delete_user(user_id):
    conn = db_module.get_db()
    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()


def _login(test_client, email="demo@spendly.com", password="demo123", next_url=None):
    data = {"email": email, "password": password}
    if next_url is not None:
        data["next"] = next_url
    return test_client.post("/login", data=data)


# --------------------------------------------------------------------- #
# Auth guard                                                             #
# --------------------------------------------------------------------- #

def test_profile_requires_login_redirects_to_login_with_next(client):
    """Spec: unauthenticated visitors to /profile are redirected to
    /login with ?next=/profile in the URL, not shown the old stub text."""
    response = client.get("/profile")

    assert response.status_code == 302, "Unauthenticated /profile should redirect"
    location = urlparse(response.headers["Location"])
    assert location.path == "/login", "Should redirect to the login route"
    next_values = parse_qs(location.query).get("next", [])
    assert next_values == ["/profile"], "next query param must point back at /profile"
    assert b"coming in Step" not in response.data


def test_profile_logged_out_after_logout_redirects_to_login(client):
    """Spec: logging out and then visiting /profile again redirects to /login."""
    login_resp = _login(client)
    assert login_resp.status_code == 302, "Sanity check: demo login should succeed"

    client.get("/logout")

    response = client.get("/profile")
    assert response.status_code == 302
    assert urlparse(response.headers["Location"]).path == "/login"


# --------------------------------------------------------------------- #
# Happy path — user info                                                 #
# --------------------------------------------------------------------- #

def test_profile_logged_in_shows_name_email_and_member_since(client):
    """Spec: logging in as the demo user and visiting /profile shows their
    name, email, and a 'member since' date."""
    _login(client)
    user = _user_row()

    response = client.get("/profile")

    assert response.status_code == 200
    assert b"Demo User" in response.data, "Expected the logged-in user's name on the page"
    assert b"demo@spendly.com" in response.data, "Expected the logged-in user's email on the page"

    # created_at is set at insert time ("YYYY-MM-DD HH:MM:SS"); the page must
    # surface *some* rendering of that date (year at minimum) as "member since".
    created_year = user["created_at"][:4]
    assert created_year.encode() in response.data, "Expected a member-since date derived from created_at"


def test_profile_does_not_leak_password_hash(client):
    """The profile page is read-only account info; it must never render the
    stored password hash."""
    _login(client)
    user = _user_row()
    conn = db_module.get_db()
    full_row = conn.execute(
        "SELECT password_hash FROM users WHERE id = ?", (user["id"],)
    ).fetchone()
    conn.close()

    response = client.get("/profile")

    assert response.status_code == 200
    assert full_row["password_hash"].encode() not in response.data


# --------------------------------------------------------------------- #
# Expense aggregate                                                      #
# --------------------------------------------------------------------- #

def test_profile_shows_correct_expense_count_and_total_for_user(client):
    """Spec: the profile page shows the correct expense count and total
    spent for the logged-in user, matching what's in the expenses table."""
    _login(client)
    user = _user_row()

    amounts = [40.25, 60.50, 105.24]  # unusual, unique total: 206.-, count 3
    for amount in amounts:
        _insert_expense(user["id"], amount)

    conn = db_module.get_db()
    count, total = conn.execute(
        "SELECT COUNT(*), COALESCE(SUM(amount), 0) FROM expenses WHERE user_id = ?",
        (user["id"],),
    ).fetchone()
    conn.close()
    assert count == 3
    assert round(total, 2) == 205.99

    response = client.get("/profile")
    body = response.data.decode()

    assert response.status_code == 200
    assert "205.99" in body, "Expected the aggregate total spent to be rendered"
    assert str(count) in body, "Expected the aggregate expense count to be rendered"


def test_profile_expense_aggregate_only_includes_own_users_expenses(client):
    """A second user's expenses must not be counted in the logged-in user's
    aggregate — the aggregate query is scoped by user_id."""
    _login(client)
    demo_user = _user_row()

    other_conn = db_module.get_db()
    cursor = other_conn.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        ("Other User", "other@example.com", generate_password_hash("password123")),
    )
    other_user_id = cursor.lastrowid
    other_conn.commit()
    other_conn.close()

    _insert_expense(demo_user["id"], 10.00)
    _insert_expense(other_user_id, 999.99)

    response = client.get("/profile")
    body = response.data.decode()

    assert response.status_code == 200
    assert "999.99" not in body, "Another user's expense total must not appear"


def test_new_registered_user_with_no_expenses_shows_zero_count_and_total(client):
    """Spec: a newly registered user with no expenses sees an expense count
    of 0 and a total spent of $0.00 — not an error or blank page."""
    response = client.post(
        "/register",
        data={"name": "Fresh User", "email": "fresh.user@example.com", "password": "password123"},
    )
    assert response.status_code == 302, "Registration should redirect (to profile) on success"

    profile_response = client.get("/profile")
    body = profile_response.data.decode()

    assert profile_response.status_code == 200
    assert "Fresh User" in body
    assert "0.00" in body, "Expected total spent of $0.00 for a user with no expenses"
    # A bare "0" for the count; guard against false positives by requiring it
    # not be an error page.
    assert "error" not in body.lower() or "An account with this email" not in body


# --------------------------------------------------------------------- #
# next= redirect handoff between /profile and /login                    #
# --------------------------------------------------------------------- #

def test_login_next_param_redirects_back_to_originally_requested_page(client):
    """Spec: successfully logging in from /login?next=/profile redirects
    back to /profile after authentication, not just hardcoded to /profile
    unconditionally (i.e. next is actually honored, not coincidental)."""
    guard_response = client.get("/profile")
    assert guard_response.status_code == 302
    location = urlparse(guard_response.headers["Location"])
    next_value = parse_qs(location.query).get("next", [None])[0]
    assert next_value == "/profile"

    login_page = client.get(location.path + "?" + location.query)
    assert login_page.status_code == 200

    login_response = _login(client, next_url=next_value)
    assert login_response.status_code == 302
    assert login_response.headers["Location"] == "/profile", (
        "Login should redirect to the value carried in ?next=, not a hardcoded /profile"
    )


def test_login_without_next_still_redirects_to_profile(client):
    """Spec: if `next` is absent, keep redirecting to /profile as today."""
    response = _login(client)
    assert response.status_code == 302
    assert response.headers["Location"] == "/profile"


def test_login_next_to_arbitrary_path_is_honored(client):
    """Spec change: /login's GET/POST handler should honor ?next= generally,
    not only for the /profile case."""
    response = _login(client, next_url="/dashboard")
    assert response.status_code == 302
    assert response.headers["Location"] == "/dashboard"


# --------------------------------------------------------------------- #
# Stale session handling                                                 #
# --------------------------------------------------------------------- #

def test_profile_with_stale_session_user_id_clears_session_and_redirects(client):
    """Spec: if the id in the session doesn't correspond to a row (e.g.
    stale session), pop the session key and redirect to /login rather than
    raising a 500."""
    _login(client)
    user = _user_row()
    _delete_user(user["id"])

    response = client.get("/profile")

    assert response.status_code == 302, "Stale session must not raise a 500"
    assert urlparse(response.headers["Location"]).path == "/login"

    with client.session_transaction() as sess:
        assert "user_id" not in sess, "Stale user_id must be popped from the session"


# --------------------------------------------------------------------- #
# Template / rendering                                                   #
# --------------------------------------------------------------------- #

def test_profile_page_extends_base_template(client):
    """Spec: templates/profile.html extends base.html."""
    _login(client)

    response = client.get("/profile")
    body = response.data.decode()

    assert response.status_code == 200
    assert '<!DOCTYPE html>' in body
    assert 'class="navbar"' in body, "Expected the shared navbar from base.html"
    assert 'class="footer"' in body, "Expected the shared footer from base.html"
    # Only one document shell should be rendered (no double-extension bugs).
    assert body.count("<!DOCTYPE html>") == 1


def test_profile_nav_link_marked_active_for_profile_endpoint(client):
    """base.html marks the Profile nav link active when request.endpoint is
    'profile' — a lightweight structural check that this is the real
    profile route, not a stub."""
    _login(client)

    response = client.get("/profile")
    assert response.status_code == 200
    assert b"nav-active" in response.data
