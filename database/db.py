import calendar
import os
import sqlite3
from datetime import date

from werkzeug.security import generate_password_hash

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "expense_tracker.db")

CATEGORIES = [
    "Food",
    "Transport",
    "Bills",
    "Health",
    "Entertainment",
    "Shopping",
    "Other",
]


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def insert_expense(conn, user_id, amount, category, expense_date, description):
    conn.execute(
        """
        INSERT INTO expenses (user_id, amount, category, date, description)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, amount, category, expense_date, description),
    )
    conn.commit()


def get_expenses(conn, user_id, category=None):
    query = "SELECT id, date, description, category, amount FROM expenses WHERE user_id = ?"
    params = [user_id]
    if category:
        query += " AND category = ?"
        params.append(category)
    query += " ORDER BY date DESC, id DESC"
    return conn.execute(query, params).fetchall()


def init_db():
    conn = get_db()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now'))
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            date TEXT NOT NULL,
            description TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
        """
    )
    conn.commit()
    conn.close()


def seed_db():
    conn = get_db()

    existing = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if existing > 0:
        conn.close()
        return

    password_hash = generate_password_hash("demo123", method="pbkdf2:sha256")
    cursor = conn.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        ("Demo User", "demo@spendly.com", password_hash),
    )
    user_id = cursor.lastrowid

    today = date.today()
    last_day = calendar.monthrange(today.year, today.month)[1]

    def day_in_month(day):
        return today.replace(day=min(day, last_day)).isoformat()

    sample_expenses = [
        (12.50, "Food", 2, "Groceries"),
        (45.00, "Transport", 4, "Gas fill-up"),
        (89.99, "Bills", 5, "Electricity bill"),
        (25.00, "Health", 10, "Pharmacy"),
        (15.75, "Entertainment", 13, "Movie tickets"),
        (60.20, "Shopping", 18, "New shoes"),
        (8.40, "Other", 22, "Miscellaneous"),
        (32.10, "Food", 25, "Dinner out"),
    ]

    conn.executemany(
        """
        INSERT INTO expenses (user_id, amount, category, date, description)
        VALUES (?, ?, ?, ?, ?)
        """,
        [(user_id, amount, category, day_in_month(day), description)
         for amount, category, day, description in sample_expenses],
    )

    conn.commit()
    conn.close()
