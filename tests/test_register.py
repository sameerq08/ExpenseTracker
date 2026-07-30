import pytest
from werkzeug.security import generate_password_hash

import app as app_module
import database.db as db_module


@pytest.fixture
def client(tmp_path, monkeypatch):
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


def _user_count(test_client):
    conn = db_module.get_db()
    count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    conn.close()
    return count


def test_register_get_renders_form(client):
    response = client.get("/register")
    assert response.status_code == 200
    assert b'name="name"' in response.data
    assert b'name="email"' in response.data
    assert b'name="password"' in response.data


def test_register_success_creates_user_and_redirects(client):
    before = _user_count(client)

    response = client.post(
        "/register",
        data={"name": "New User", "email": "new.user@example.com", "password": "password123"},
    )

    assert response.status_code == 302
    assert response.headers["Location"] == "/profile"

    conn = db_module.get_db()
    row = conn.execute(
        "SELECT name, email, password_hash FROM users WHERE email = ?",
        ("new.user@example.com",),
    ).fetchone()
    conn.close()

    assert row is not None
    assert row["name"] == "New User"
    assert row["password_hash"] != "password123"
    assert _user_count(client) == before + 1

    with client.session_transaction() as sess:
        assert "user_id" in sess


def test_register_duplicate_email_shows_error(client):
    before = _user_count(client)

    response = client.post(
        "/register",
        data={"name": "Someone Else", "email": "demo@spendly.com", "password": "password123"},
    )

    assert response.status_code == 200
    assert b"An account with this email already exists." in response.data
    assert _user_count(client) == before


def test_register_missing_name_rejected(client):
    before = _user_count(client)

    response = client.post(
        "/register",
        data={"name": "", "email": "someone@example.com", "password": "password123"},
    )

    assert response.status_code == 200
    assert b"Name is required." in response.data
    assert _user_count(client) == before


def test_register_short_password_rejected(client):
    before = _user_count(client)

    response = client.post(
        "/register",
        data={"name": "Someone", "email": "someone2@example.com", "password": "short"},
    )

    assert response.status_code == 200
    assert b"Password must be at least 8 characters." in response.data
    assert _user_count(client) == before
