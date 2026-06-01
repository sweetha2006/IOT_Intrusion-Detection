import os
import sqlite3
import bcrypt

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

app = FastAPI()

# =======================
# PATH SETUP
# =======================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

TEMPLATE_PATH = os.path.abspath(os.path.join(BASE_DIR, "..", "templates"))
STATIC_PATH = os.path.abspath(os.path.join(BASE_DIR, "..", "static"))

templates = Jinja2Templates(directory=TEMPLATE_PATH)
app.mount("/static", StaticFiles(directory=STATIC_PATH), name="static")

DB_PATH = os.path.join(BASE_DIR, "users.db")


# =======================
# DB INIT
# =======================
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE,
        password BLOB
    )
    """)

    conn.commit()
    conn.close()

init_db()


# =======================
# DB HELPER
# =======================
def get_db():
    conn = sqlite3.connect(DB_PATH)
    return conn, conn.cursor()


# =======================
# PAGES
# =======================
@app.get("/", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})


@app.get("/register", response_class=HTMLResponse)
def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request})


# =======================
# REGISTER
# =======================
@app.post("/register")
def register(email: str = Form(...), password: str = Form(...)):
    conn, cursor = get_db()

    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())

    try:
        cursor.execute(
            "INSERT INTO users (email, password) VALUES (?, ?)",
            (email, hashed)
        )
        conn.commit()
        return RedirectResponse("/", status_code=303)

    except:
        return "User already exists"

    finally:
        conn.close()


# =======================
# LOGIN
# =======================
@app.post("/login")
def login(email: str = Form(...), password: str = Form(...)):
    conn, cursor = get_db()

    cursor.execute("SELECT * FROM users WHERE email=?", (email,))
    user = cursor.fetchone()

    conn.close()

    if user and bcrypt.checkpw(password.encode(), user[2]):
        return RedirectResponse("/dashboard", status_code=303)

    return "Invalid email or password"
@app.get("/test")
def test():
    return {"status": "working"}