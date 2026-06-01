from werkzeug.security import generate_password_hash
import sqlite3

email = "admin@example.com"
password = generate_password_hash("1234")

conn = sqlite3.connect('users.db')
cursor = conn.cursor()

cursor.execute("INSERT INTO users (email, password) VALUES (?, ?)", (email, password))

conn.commit()
conn.close()

print("User created")