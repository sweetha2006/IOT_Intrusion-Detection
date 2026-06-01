import os
import sqlite3

from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "users.db")


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        existing_columns = {
            row[1] for row in conn.execute("PRAGMA table_info(users)").fetchall()
        }

        if existing_columns and "password_hash" not in existing_columns:
            conn.execute("ALTER TABLE users RENAME TO users_old")

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'user',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        user_columns = {row[1] for row in conn.execute("PRAGMA table_info(users)").fetchall()}
        if "role" not in user_columns:
            conn.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'user'")

        admin_count = conn.execute(
            "SELECT COUNT(*) FROM users WHERE role = 'admin'"
        ).fetchone()[0]
        if admin_count == 0:
            conn.execute(
                """
                UPDATE users
                SET role = 'admin'
                WHERE id = (
                    SELECT id FROM users
                    ORDER BY id
                    LIMIT 1
                )
                """
            )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS trusted_devices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                device_id TEXT NOT NULL UNIQUE,
                device_name TEXT NOT NULL,
                device_type TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
            """
        )
        trusted_columns = {
            row[1] for row in conn.execute("PRAGMA table_info(trusted_devices)").fetchall()
        }
        if "user_id" not in trusted_columns:
            conn.execute("DROP TABLE trusted_devices")
            conn.execute(
                """
                CREATE TABLE trusted_devices (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    device_id TEXT NOT NULL UNIQUE,
                    device_name TEXT NOT NULL,
                    device_type TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
                """
            )


def get_user_by_email(email):
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        return conn.execute(
            "SELECT id, name, email, password_hash, role FROM users WHERE email = ?",
            (email.lower().strip(),),
        ).fetchone()


def create_user(name, email, password):
    with sqlite3.connect(DB_PATH) as conn:
        user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        role = "admin" if user_count == 0 else "user"
        conn.execute(
            "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
            (name.strip(), email.lower().strip(), generate_password_hash(password), role),
        )


def get_all_users():
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        return conn.execute(
            """
            SELECT id, name, email, role, created_at
            FROM users
            ORDER BY created_at DESC
            """
        ).fetchall()


def get_trusted_devices(user_id=None):
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        if user_id is None:
            return conn.execute(
                """
                SELECT trusted_devices.device_id, trusted_devices.device_name, trusted_devices.device_type,
                       trusted_devices.user_id, users.name AS owner_name, users.email AS owner_email
                FROM trusted_devices
                JOIN users ON users.id = trusted_devices.user_id
                ORDER BY trusted_devices.device_id
                """
            ).fetchall()

        return conn.execute(
            """
            SELECT device_id, device_name, device_type, user_id
            FROM trusted_devices
            WHERE user_id = ?
            ORDER BY device_id
            """,
            (user_id,),
        ).fetchall()


def get_device_owner(device_id):
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        return conn.execute(
            """
            SELECT trusted_devices.user_id, users.name AS owner_name, users.email AS owner_email
            FROM trusted_devices
            JOIN users ON users.id = trusted_devices.user_id
            WHERE trusted_devices.device_id = ?
            """,
            (device_id,),
        ).fetchone()


def add_trusted_device(user_id, device_id, device_name, device_type):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO trusted_devices (user_id, device_id, device_name, device_type)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, device_id.strip(), device_name.strip(), device_type.strip()),
        )


init_db()

devices = {}
alerts = []
request_count = {}


def add_alert(user_id, device_id, message):
    alerts.append(
        {
            "user_id": user_id,
            "device_id": device_id,
            "message": message,
        }
    )


def get_user_live_devices(user_id):
    trusted_ids = {device["device_id"] for device in get_trusted_devices(user_id)}
    return {
        device_id: info
        for device_id, info in devices.items()
        if device_id in trusted_ids or info.get("user_id") == user_id
    }


def get_user_alerts(user_id):
    return [alert for alert in alerts if alert["user_id"] == user_id]


def login_required():
    return "user_id" in session


def admin_required():
    return session.get("user_role") == "admin"


@app.route("/")
def home():
    if login_required():
        return redirect(url_for("dashboard"))

    return redirect(url_for("login_page"))


@app.route("/login", methods=["GET"])
def login_page():
    if login_required():
        return redirect(url_for("dashboard"))

    return render_template("login.html")


@app.route("/login", methods=["POST"])
def login():
    email = request.form.get("email", "")
    password = request.form.get("password", "")
    user = get_user_by_email(email)

    if user and check_password_hash(user["password_hash"], password):
        session["user_id"] = user["id"]
        session["user_name"] = user["name"]
        session["user_role"] = user["role"]
        flash("Login successful.", "success")
        return redirect(url_for("dashboard"))

    flash("Invalid email or password.", "error")
    return redirect(url_for("login_page"))


@app.route("/register", methods=["GET"])
def register_page():
    if login_required():
        return redirect(url_for("dashboard"))

    return render_template("register.html")


@app.route("/register", methods=["POST"])
def register():
    name = request.form.get("name", "")
    email = request.form.get("email", "")
    password = request.form.get("password", "")
    confirm_password = request.form.get("confirm_password", "")

    if not name.strip() or not email.strip() or not password:
        flash("Please fill in all fields.", "error")
        return redirect(url_for("register_page"))

    if password != confirm_password:
        flash("Passwords do not match.", "error")
        return redirect(url_for("register_page"))

    if len(password) < 6:
        flash("Password must be at least 6 characters.", "error")
        return redirect(url_for("register_page"))

    try:
        create_user(name, email, password)
    except sqlite3.IntegrityError:
        flash("An account with this email already exists.", "error")
        return redirect(url_for("register_page"))

    flash("Account created. Please log in.", "success")
    return redirect(url_for("login_page"))


@app.route("/dashboard")
def dashboard():
    if not login_required():
        flash("Please log in first.", "error")
        return redirect(url_for("login_page"))

    return render_template(
        "dashboard.html",
        user_name=session.get("user_name", "User"),
        user_role=session.get("user_role", "user"),
        devices=get_user_live_devices(session["user_id"]),
        alerts=get_user_alerts(session["user_id"]),
        trusted_devices=get_trusted_devices(session["user_id"]),
    )


@app.route("/admin")
def admin_dashboard():
    if not login_required():
        flash("Please log in first.", "error")
        return redirect(url_for("login_page"))

    if not admin_required():
        flash("Admin access only.", "error")
        return redirect(url_for("dashboard"))

    suspicious_devices = {
        device_id: info
        for device_id, info in devices.items()
        if info.get("status") == "Suspicious"
    }

    return render_template(
        "admin_dashboard.html",
        user_name=session.get("user_name", "Admin"),
        users=get_all_users(),
        trusted_devices=get_trusted_devices(),
        devices=devices,
        suspicious_devices=suspicious_devices,
        alerts=alerts,
    )


@app.route("/trusted-devices/add", methods=["POST"])
def add_device():
    if not login_required():
        flash("Please log in first.", "error")
        return redirect(url_for("login_page"))

    device_id = request.form.get("device_id", "").strip()
    device_name = request.form.get("device_name", "").strip()
    device_type = request.form.get("device_type", "").strip()

    if not device_id or not device_name or not device_type:
        flash("Please fill in all device fields.", "error")
        return redirect(url_for("dashboard"))

    try:
        add_trusted_device(session["user_id"], device_id, device_name, device_type)
        flash(f"{device_id} added successfully.", "success")
    except sqlite3.IntegrityError:
        flash("This device ID already exists.", "error")

    return redirect(url_for("dashboard"))


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login_page"))


# Receive data
@app.route('/data', methods=['POST'])
def receive_data():
    data = request.json
    device_id = data.get("device_id")
    device_owner = get_device_owner(device_id)

    devices[device_id] = {
        "data": data,
        "status": "Safe",
        "user_id": device_owner["user_id"] if device_owner else None,
        "owner_name": device_owner["owner_name"] if device_owner else "Unknown",
    }

    if not device_owner:
        devices[device_id]["status"] = "Suspicious"
        add_alert(0, device_id, f"Unknown device: {device_id}")

    request_count[device_id] = request_count.get(device_id, 0) + 1

    if request_count[device_id] > 5:
        devices[device_id]["status"] = "Suspicious"
        add_alert(
            device_owner["user_id"] if device_owner else 0,
            device_id,
            f"Too many requests from {device_id}",
        )

    return {"status": "received"}

# APIs
@app.route('/devices')
def get_devices():
    if not login_required():
        return jsonify({"error": "Unauthorized"}), 401
    return jsonify(get_user_live_devices(session["user_id"]))

@app.route('/alerts')
def get_alerts():
    if not login_required():
        return jsonify({"error": "Unauthorized"}), 401
    return jsonify(get_user_alerts(session["user_id"]))

if __name__ == '__main__':
    app.run(debug=True, use_reloader=False)
