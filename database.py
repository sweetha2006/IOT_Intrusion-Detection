import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("users.db")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    existing_columns = {
        row[1] for row in cursor.execute("PRAGMA table_info(users)").fetchall()
    }

    if existing_columns and "password_hash" not in existing_columns:
        cursor.execute("ALTER TABLE users RENAME TO users_old")

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'user',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')

    user_columns = {row[1] for row in cursor.execute("PRAGMA table_info(users)").fetchall()}
    if "role" not in user_columns:
        cursor.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'user'")

    admin_count = cursor.execute(
        "SELECT COUNT(*) FROM users WHERE role = 'admin'"
    ).fetchone()[0]
    if admin_count == 0:
        cursor.execute(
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

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS trusted_devices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        device_id TEXT NOT NULL UNIQUE,
        device_name TEXT NOT NULL,
        device_type TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id)
    )
    ''')
    trusted_columns = {row[1] for row in cursor.execute("PRAGMA table_info(trusted_devices)").fetchall()}
    if "user_id" not in trusted_columns:
        cursor.execute("DROP TABLE trusted_devices")
        cursor.execute('''
        CREATE TABLE trusted_devices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            device_id TEXT NOT NULL UNIQUE,
            device_name TEXT NOT NULL,
            device_type TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
        ''')

    conn.commit()
    conn.close()
    print("DB ready")

# Run only when this file is executed directly
if __name__ == "__main__":
    init_db()
