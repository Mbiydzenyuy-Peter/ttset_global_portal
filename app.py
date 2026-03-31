import os
import sqlite3
from functools import wraps
from pathlib import Path

from dotenv import load_dotenv
from flask import (
    Flask,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "instance" / "datasecure.db"

load_dotenv(BASE_DIR / ".env")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-me-in-production")
app.config["DATABASE"] = str(DB_PATH)


def get_db():
    if "db" not in g:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            full_name TEXT NOT NULL,
            department TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin', 'worker')),
            password_hash TEXT NOT NULL
        )
        """
    )
    db.commit()
    seed_demo_users()


def seed_demo_users():
    db = get_db()
    users = db.execute("SELECT COUNT(*) AS total FROM users").fetchone()["total"]
    if users == 0:
        demo_users = [
            {
                "username": "admin",
                "email": "admin@ttsetglobal.local",
                "full_name": "TTSET System Administrator",
                "department": "Administration",
                "role": "admin",
                "password": "Admin@12345",
            },
            {
                "username": "worker",
                "email": "worker@ttsetglobal.local",
                "full_name": "TTSET Staff Member",
                "department": "ICT Support",
                "role": "worker",
                "password": "Worker@12345",
            },
        ]
        for user in demo_users:
            db.execute(
                """
                INSERT INTO users (username, email, full_name, department, role, password_hash)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    user["username"],
                    user["email"],
                    user["full_name"],
                    user["department"],
                    user["role"],
                    generate_password_hash(user["password"]),
                ),
            )
        db.commit()


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped_view


def role_required(*allowed_roles):
    def decorator(view):
        @wraps(view)
        def wrapped_view(*args, **kwargs):
            if "user_id" not in session:
                flash("Please log in to continue.", "warning")
                return redirect(url_for("login"))
            if session.get("role") not in allowed_roles:
                flash("You do not have permission to access that page.", "danger")
                return redirect(url_for("dashboard"))
            return view(*args, **kwargs)

        return wrapped_view

    return decorator


@app.before_request
def load_logged_in_user():
    g.user = None
    user_id = session.get("user_id")
    if user_id:
        g.user = (
            get_db()
            .execute("SELECT * FROM users WHERE id = ?", (user_id,))
            .fetchone()
        )


@app.route("/")
def index():
    if g.user:
        return redirect(url_for("dashboard"))
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    """
    For TTSET GLOBAL LTD demo purposes, registration creates worker accounts only.
    Admin accounts should be created by the system owner.
    """
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        username = request.form.get("username", "").strip().lower()
        email = request.form.get("email", "").strip().lower()
        department = request.form.get("department", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        error = None
        if not all([full_name, username, email, department, password, confirm_password]):
            error = "All fields are required."
        elif len(password) < 8:
            error = "Password must be at least 8 characters long."
        elif password != confirm_password:
            error = "Passwords do not match."

        db = get_db()
        existing_user = db.execute(
            "SELECT id FROM users WHERE username = ? OR email = ?",
            (username, email),
        ).fetchone()
        if not error and existing_user:
            error = "Username or email already exists."

        if error:
            flash(error, "danger")
            return render_template("register.html")

        db.execute(
            """
            INSERT INTO users (username, email, full_name, department, role, password_hash)
            VALUES (?, ?, ?, ?, 'worker', ?)
            """,
            (username, email, full_name, department, generate_password_hash(password)),
        )
        db.commit()
        flash("Staff account created successfully. You can now log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")

        user = get_db().execute(
            "SELECT * FROM users WHERE username = ?",
            (username,),
        ).fetchone()

        if not user or not check_password_hash(user["password_hash"], password):
            flash("Invalid username or password.", "danger")
            return render_template("login.html")

        session.clear()
        session["user_id"] = user["id"]
        session["role"] = user["role"]
        session["username"] = user["username"]

        flash(f"Welcome back, {user['full_name']}!", "success")
        return redirect(url_for("dashboard"))

    return render_template("login.html")


@app.route("/dashboard")
@login_required
def dashboard():
    if session.get("role") == "admin":
        return redirect(url_for("admin_dashboard"))
    return redirect(url_for("worker_dashboard"))


@app.route("/admin/dashboard")
@role_required("admin")
def admin_dashboard():
    db = get_db()

    users = db.execute(
        """
        SELECT id, username, email, full_name, department, role
        FROM users
        ORDER BY role ASC, username ASC
        """
    ).fetchall()

    total_users = db.execute(
        "SELECT COUNT(*) AS total FROM users"
    ).fetchone()["total"]

    total_workers = db.execute(
        "SELECT COUNT(*) AS total FROM users WHERE role = 'worker'"
    ).fetchone()["total"]

    total_admins = db.execute(
        "SELECT COUNT(*) AS total FROM users WHERE role = 'admin'"
    ).fetchone()["total"]

    latest_user = db.execute(
        """
        SELECT id, username, full_name, department, role
        FROM users
        ORDER BY id DESC
        LIMIT 1
        """
    ).fetchone()

    return render_template(
        "admin_dashboard.html",
        users=users,
        total_users=total_users,
        total_workers=total_workers,
        total_admins=total_admins,
        latest_user=latest_user,
    )


@app.route("/worker/dashboard")
@role_required("worker")
def worker_dashboard():
    announcements = [
        "Upcoming staff training",
        "System maintenance notice",
        "New internal policy",
    ]
    return render_template(
        "worker_dashboard.html",
        user=g.user,
        announcements=announcements,
    )


@app.route("/worker/profile")
@role_required("worker")
def worker_profile():
    return render_template("worker_profile.html", user=g.user)


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out successfully.", "info")
    return redirect(url_for("login"))


@app.errorhandler(404)
def page_not_found(error):
    return render_template("404.html"), 404


if __name__ == "__main__":
    with app.app_context():
        init_db()
    app.run(debug=True)
