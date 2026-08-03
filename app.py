import math
import re
from datetime import date, datetime
from functools import wraps

from flask import Flask, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from database.db import CATEGORIES, get_db, get_expenses, init_db, insert_expense, seed_db

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

app = Flask(__name__)
app.secret_key = "dev-secret-key-change-in-production"  # dev-only; replace with env var before real deployment

with app.app_context():
    init_db()
    seed_db()


# ------------------------------------------------------------------ #
# Frontend-design placeholder data                                    #
# ------------------------------------------------------------------ #
# Step 06 (add expense) is now DB-backed — list_expenses no longer reads
# from here. edit_expense/delete_expense (Steps 08/09) still use this mock
# list until those steps are implemented; swap them to real DB reads/writes
# then.

MOCK_EXPENSES = [
    {"id": 1, "date": "2026-07-28", "description": "Groceries", "category": "Food", "amount": 54.20},
    {"id": 2, "date": "2026-07-26", "description": "Gas fill-up", "category": "Transport", "amount": 45.00},
    {"id": 3, "date": "2026-07-21", "description": "Electricity bill", "category": "Bills", "amount": 89.99},
    {"id": 4, "date": "2026-07-15", "description": "Movie tickets", "category": "Entertainment", "amount": 15.75},
    {"id": 5, "date": "2026-07-09", "description": "New shoes", "category": "Shopping", "amount": 60.20},
    {"id": 6, "date": "2026-07-05", "description": "Pharmacy", "category": "Health", "amount": 25.00},
    {"id": 7, "date": "2026-07-02", "description": "Miscellaneous", "category": "Other", "amount": 8.40},
]


# ------------------------------------------------------------------ #
# Profile page helpers                                                #
# ------------------------------------------------------------------ #

def get_recent_transactions(conn, user_id, limit=5):
    return conn.execute(
        """
        SELECT date, description, category, amount
        FROM expenses
        WHERE user_id = ?
        ORDER BY date DESC, id DESC
        LIMIT ?
        """,
        (user_id, limit),
    ).fetchall()


def get_summary_stats(conn, user_id):
    row = conn.execute(
        "SELECT COUNT(*), COALESCE(SUM(amount), 0) FROM expenses WHERE user_id = ?",
        (user_id,),
    ).fetchone()
    return {"expense_count": row[0], "total_spent": row[1]}


def get_category_breakdown(conn, user_id):
    return conn.execute(
        """
        SELECT category, SUM(amount) AS total
        FROM expenses
        WHERE user_id = ?
        GROUP BY category
        ORDER BY total DESC
        """,
        (user_id,),
    ).fetchall()


def validate_expense_form(amount_raw, date_raw, category):
    try:
        amount = float(amount_raw)
    except ValueError:
        amount = None

    if amount is None or not math.isfinite(amount) or amount <= 0:
        return None, "Amount must be a positive number."
    if category not in CATEGORIES:
        return None, "Please select a valid category."
    if not DATE_RE.match(date_raw):
        return None, "Please enter a valid date."
    try:
        datetime.strptime(date_raw, "%Y-%m-%d")
    except ValueError:
        return None, "Please enter a valid date."
    return amount, None


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped_view


# ------------------------------------------------------------------ #
# Routes                                                              #
# ------------------------------------------------------------------ #

@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html")

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not name:
        error = "Name is required."
    elif not email:
        error = "Email is required."
    elif not password or len(password) < 8:
        error = "Password must be at least 8 characters."
    else:
        error = None

    if error:
        return render_template("register.html", error=error, name=name, email=email)

    conn = get_db()
    existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    if existing:
        conn.close()
        return render_template(
            "register.html",
            error="An account with this email already exists.",
            name=name,
            email=email,
        )

    password_hash = generate_password_hash(password, method="pbkdf2:sha256")
    cursor = conn.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        (name, email, password_hash),
    )
    conn.commit()
    user_id = cursor.lastrowid
    conn.close()

    session["user_id"] = user_id
    return redirect(url_for("profile"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html", next=request.args.get("next"))

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    next_url = request.form.get("next")

    if not email:
        error = "Email is required."
    elif not password:
        error = "Password is required."
    else:
        error = None

    if error:
        return render_template("login.html", error=error, email=email, next=next_url)

    conn = get_db()
    row = conn.execute(
        "SELECT id, password_hash FROM users WHERE email = ?", (email,)
    ).fetchone()
    conn.close()

    if row is None or not check_password_hash(row["password_hash"], password):
        return render_template(
            "login.html", error="Invalid email or password.", email=email, next=next_url
        )

    session["user_id"] = row["id"]
    return redirect(next_url) if next_url else redirect(url_for("profile"))


@app.route("/terms")
def terms():
    return render_template("terms.html")


@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


# ------------------------------------------------------------------ #
# Placeholder routes — students will implement these                  #
# ------------------------------------------------------------------ #

@app.route("/logout")
def logout():
    session.pop("user_id", None)
    return redirect(url_for("landing"))


@app.route("/profile")
@login_required
def profile():
    conn = get_db()
    user = conn.execute(
        "SELECT id, name, email, created_at FROM users WHERE id = ?",
        (session["user_id"],),
    ).fetchone()

    if user is None:
        conn.close()
        session.pop("user_id", None)
        return redirect(url_for("login"))

    stats = get_summary_stats(conn, session["user_id"])
    recent_expenses = get_recent_transactions(conn, session["user_id"])
    category_breakdown = get_category_breakdown(conn, session["user_id"])
    conn.close()

    total_spent = stats["total_spent"]
    top_category = category_breakdown[0]["category"] if category_breakdown else None

    category_rows = [
        {
            "category": row["category"],
            "total": row["total"],
            "percent": round((row["total"] / total_spent) * 100) if total_spent else 0,
        }
        for row in category_breakdown
    ]

    initials = "".join(part[0].upper() for part in user["name"].split()[:2])
    member_since = datetime.strptime(user["created_at"], "%Y-%m-%d %H:%M:%S").strftime("%B %Y")

    return render_template(
        "profile.html",
        user=user,
        initials=initials,
        member_since=member_since,
        expense_count=stats["expense_count"],
        total_spent=total_spent,
        top_category=top_category,
        recent_expenses=recent_expenses,
        category_breakdown=category_rows,
    )


@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db()
    user = conn.execute(
        "SELECT name FROM users WHERE id = ?", (session["user_id"],)
    ).fetchone()
    conn.close()

    return render_template(
        "dashboard.html",
        user_name=user["name"] if user else None,
        current_month=date.today().strftime("%B %Y"),
    )


@app.route("/expenses")
@login_required
def list_expenses():
    category = request.args.get("category")
    valid_category = category if category in CATEGORIES else None

    conn = get_db()
    expenses = get_expenses(conn, session["user_id"], valid_category)
    conn.close()

    return render_template(
        "expenses.html",
        expenses=expenses,
        categories=CATEGORIES,
        active_category=valid_category,
    )


@app.route("/categories")
@login_required
def categories():
    return render_template("categories.html", current_month=date.today().strftime("%B %Y"))


@app.route("/expenses/add", methods=["GET", "POST"])
@login_required
def add_expense():
    today = date.today().isoformat()

    if request.method == "GET":
        return render_template("add_expense.html", categories=CATEGORIES, today=today)

    amount_raw = request.form.get("amount", "").strip()
    date_raw = request.form.get("date", "").strip()
    category = request.form.get("category", "").strip()
    description = request.form.get("description", "").strip()

    amount, error = validate_expense_form(amount_raw, date_raw, category)

    if error:
        return render_template(
            "add_expense.html",
            error=error,
            amount=amount_raw,
            date=date_raw,
            category=category,
            description=description,
            categories=CATEGORIES,
            today=today,
        )

    conn = get_db()
    insert_expense(conn, session["user_id"], amount, category, date_raw, description)
    conn.close()

    return redirect(url_for("list_expenses"))


@app.route("/expenses/<int:id>/edit", methods=["GET", "POST"])
@login_required
def edit_expense(id):
    expense = next((e for e in MOCK_EXPENSES if e["id"] == id), MOCK_EXPENSES[0])

    if request.method == "GET":
        return render_template("edit_expense.html", expense=expense, categories=CATEGORIES)

    # Frontend-design pass only — no persistence yet. Real UPDATE logic
    # lands with Step 08 in the roadmap.
    return redirect(url_for("list_expenses"))


@app.route("/expenses/<int:id>/delete", methods=["POST"])
@login_required
def delete_expense(id):
    # Frontend-design pass only — no persistence yet. Real DELETE logic
    # lands with Step 09 in the roadmap.
    return redirect(url_for("list_expenses"))


if __name__ == "__main__":
    app.run(debug=True, port=5001)
