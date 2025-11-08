# create_users.py
import sqlite3

DB = "retina_data.db"

def ensure_users_table():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT
        )
    """)
    # create default user if not exists
    cur.execute("SELECT * FROM users WHERE username = ?", ("doctor",))
    if cur.fetchone() is None:
        cur.execute("INSERT INTO users (username, password) VALUES (?, ?)", ("doctor", "1234"))
        print("✅ Default user created: username='doctor' password='1234'")
    else:
        print("ℹ️ Default user already exists.")
    conn.commit()
    conn.close()

if __name__ == "__main__":
    ensure_users_table()
