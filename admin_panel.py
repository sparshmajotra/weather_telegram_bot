from flask import Flask, render_template_string, redirect, url_for, request, session
import sqlite3
import json
from functools import wraps
import os

app = Flask(__name__)
DB_PATH = "users.db"
CONFIG_PATH = "config.json"
app.secret_key = "a1b2c3d4e5f67890abcdef1234567890"

# --- Setup DB on first run ---
def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            status TEXT CHECK(status IN ('subscribed', 'blocked')) NOT NULL
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS admins (
            username TEXT PRIMARY KEY,
            password TEXT NOT NULL
        )''')
        c.execute("SELECT COUNT(*) FROM admins")
        if c.fetchone()[0] == 0:
            c.execute("INSERT INTO admins (username, password) VALUES (?, ?)", ("admin", "admin123"))
        conn.commit()

# --- Helpers ---
def get_users():
    with sqlite3.connect(DB_PATH) as conn:
        return conn.execute("SELECT * FROM users").fetchall()

def update_user_status(user_id, status):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("UPDATE users SET status = ? WHERE id = ?", (status, user_id))
        conn.commit()

def load_config():
    if not os.path.exists(CONFIG_PATH):
        return {"api_key": "", "default_city": ""}
    with open(CONFIG_PATH, "r") as f:
        return json.load(f)

def save_config(api_key, default_city):
    config = {"api_key": api_key, "default_city": default_city}
    with open(CONFIG_PATH, "w") as f:
        json.dump(config, f, indent=4)

# --- Login required decorator ---
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function

# --- Routes ---
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        with sqlite3.connect(DB_PATH) as conn:
            row = conn.execute("SELECT password FROM admins WHERE username = ?", (username,)).fetchone()
            if row and row[0] == password:
                session["admin_logged_in"] = True
                return redirect(url_for("admin_panel"))

        return render_template_string(LOGIN_TEMPLATE, error="Invalid username or password")

    return render_template_string(LOGIN_TEMPLATE, error=None)

@app.route("/logout")
@login_required
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/admin")
@login_required
def admin_panel():
    users = get_users()
    return render_template_string(ADMIN_TEMPLATE, users=users)

@app.route("/block/<int:user_id>")
@login_required
def block_user(user_id):
    update_user_status(user_id, "blocked")
    return redirect(url_for("admin_panel"))

@app.route("/unblock/<int:user_id>")
@login_required
def unblock_user(user_id):
    update_user_status(user_id, "subscribed")
    return redirect(url_for("admin_panel"))

@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if request.method == "POST":
        api_key = request.form.get("api_key")
        default_city = request.form.get("default_city")
        save_config(api_key, default_city)
        return redirect(url_for("settings"))

    config = load_config()
    return render_template_string(SETTINGS_TEMPLATE, config=config)

# --- HTML Templates ---
LOGIN_TEMPLATE = '''
<!doctype html><html><head><title>Login</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet"></head>
<body class="bg-light"><div class="container mt-5" style="max-width:400px;">
    <h2 class="mb-4 text-center">Admin Login</h2>
    {% if error %}<div class="alert alert-danger">{{ error }}</div>{% endif %}
    <form method="post">
        <input class="form-control mb-3" name="username" placeholder="Username" required>
        <input class="form-control mb-3" name="password" type="password" placeholder="Password" required>
        <button class="btn btn-primary w-100">Login</button>
    </form>
</div></body></html>
'''

ADMIN_TEMPLATE = '''
<!doctype html><html><head><title>Admin Panel</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet"></head>
<body class="bg-light"><div class="container mt-5">
    <div class="d-flex justify-content-between mb-4">
        <h1>Admin Panel</h1>
        <div>
            <a href="{{ url_for('settings') }}" class="btn btn-warning me-2">Settings</a>
            <a href="{{ url_for('logout') }}" class="btn btn-outline-secondary">Logout</a>
        </div>
    </div>
    <table class="table table-bordered table-striped">
        <thead class="table-dark"><tr><th>User ID</th><th>Status</th><th>Actions</th></tr></thead>
        <tbody>
            {% for user in users %}
                <tr>
                    <td>{{ user[0] }}</td>
                    <td>{{ user[1].capitalize() }}</td>
                    <td>
                        {% if user[1] == 'subscribed' %}
                            <a href="{{ url_for('block_user', user_id=user[0]) }}" class="btn btn-sm btn-danger">Block</a>
                        {% else %}
                            <a href="{{ url_for('unblock_user', user_id=user[0]) }}" class="btn btn-sm btn-success">Unblock</a>
                        {% endif %}
                    </td>
                </tr>
            {% endfor %}
        </tbody>
    </table>
</div></body></html>
'''

SETTINGS_TEMPLATE = '''
<!doctype html><html><head><title>Bot Settings</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet"></head>
<body class="bg-light"><div class="container mt-5" style="max-width:600px;">
    <div class="d-flex justify-content-between mb-4">
        <h2>Bot Settings</h2>
        <a href="{{ url_for('admin_panel') }}" class="btn btn-secondary">Back</a>
    </div>
    <form method="post">
        <div class="mb-3">
            <label>API Key</label>
            <input type="text" name="api_key" value="{{ config.api_key }}" class="form-control" required>
        </div>
        <div class="mb-3">
            <label>Default City</label>
            <input type="text" name="default_city" value="{{ config.default_city }}" class="form-control" required>
        </div>
        <button class="btn btn-primary">Update Settings</button>
    </form>
</div></body></html>
'''

# --- Run ---
if __name__ == "__main__":
    init_db()
    app.run(debug=True)
