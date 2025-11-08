import sqlite3
import tkinter as tk
from tkinter import messagebox
import subprocess

# ---------------- Database Setup ----------------
conn = sqlite3.connect("retina_data.db")
cur = conn.cursor()

# Create users table if it doesn't exist
cur.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE,
    password TEXT
)
""")
conn.commit()

# Add default admin if not exists
cur.execute("SELECT * FROM users WHERE username=?", ("admin",))
if not cur.fetchone():
    cur.execute("INSERT INTO users (username, password) VALUES (?, ?)", ("admin", "admin123"))
    conn.commit()

# ---------------- Functions ----------------
def attempt_login():
    username = username_entry.get().strip()
    password = password_entry.get().strip()

    if username == "" or password == "":
        messagebox.showwarning("Input Error", "Please fill in all fields.")
        return

    cur.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
    user = cur.fetchone()

    if user:
        messagebox.showinfo("Login Success", f"Welcome, Dr. {username}!")
        root.destroy()
        subprocess.run(["python", "db_viewer.py"])  # open results viewer
    else:
        messagebox.showerror("Login Failed", "Incorrect username or password")

def register_user():
    username = reg_user_entry.get().strip()
    password = reg_pass_entry.get().strip()

    if username == "" or password == "":
        messagebox.showwarning("Input Error", "Please fill in all fields.")
        return

    try:
        cur.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
        conn.commit()
        messagebox.showinfo("Success", "Doctor registered successfully!")
        register_window.destroy()
    except sqlite3.IntegrityError:
        messagebox.showerror("Error", "Username already exists!")

def open_register_window():
    global reg_user_entry, reg_pass_entry, register_window
    register_window = tk.Toplevel(root)
    register_window.title("Register Doctor")
    register_window.geometry("350x250")
    register_window.configure(bg="#E9F7EF")

    tk.Label(register_window, text="👩‍⚕️ Doctor Registration", font=("Arial", 14, "bold"), bg="#E9F7EF", fg="#117A65").pack(pady=10)
    tk.Label(register_window, text="Username:", bg="#E9F7EF").pack(pady=5)
    reg_user_entry = tk.Entry(register_window)
    reg_user_entry.pack(pady=5)

    tk.Label(register_window, text="Password:", bg="#E9F7EF").pack(pady=5)
    reg_pass_entry = tk.Entry(register_window, show="*")
    reg_pass_entry.pack(pady=5)

    tk.Button(register_window, text="Register", command=register_user, bg="#2ECC71", fg="white", width=12).pack(pady=15)

# ---------------- UI Setup ----------------
root = tk.Tk()
root.title("Doctor Login")
root.geometry("400x320")
root.configure(bg="#EBF5FB")

tk.Label(root, text="🩺 Doctor Login", font=("Arial", 16, "bold"), bg="#EBF5FB", fg="#1F618D").pack(pady=15)

frame = tk.Frame(root, bg="#EBF5FB")
frame.pack(pady=10)

tk.Label(frame, text="Username:", bg="#EBF5FB", font=("Arial", 11)).grid(row=0, column=0, padx=10, pady=10, sticky="e")
username_entry = tk.Entry(frame, width=25)
username_entry.grid(row=0, column=1, padx=10, pady=10)

tk.Label(frame, text="Password:", bg="#EBF5FB", font=("Arial", 11)).grid(row=1, column=0, padx=10, pady=10, sticky="e")
password_entry = tk.Entry(frame, width=25, show="*")
password_entry.grid(row=1, column=1, padx=10, pady=10)

# Show/Hide password toggle
def toggle_password():
    if password_entry.cget("show") == "":
        password_entry.config(show="*")
        show_btn.config(text="👁️ Show")
    else:
        password_entry.config(show="")
        show_btn.config(text="🙈 Hide")

show_btn = tk.Button(frame, text="👁️ Show", command=toggle_password, bg="#AED6F1", width=10)
show_btn.grid(row=2, column=1, pady=5)

login_btn = tk.Button(root, text="Login", command=attempt_login, bg="#5DADE2", fg="white", width=15)
login_btn.pack(pady=10)

register_btn = tk.Button(root, text="Register New Doctor", command=open_register_window, bg="#58D68D", fg="white", width=20)
register_btn.pack(pady=5)

exit_btn = tk.Button(root, text="Exit", command=root.destroy, bg="#E74C3C", fg="white", width=10)
exit_btn.pack(pady=10)

tk.Label(root, text="Default login → admin / admin123", bg="#EBF5FB", fg="gray").pack(pady=5)

root.mainloop()
conn.close()
