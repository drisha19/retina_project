# db_viewer.py
import sqlite3
from cryptography.fernet import Fernet
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk
import pandas as pd
from datetime import datetime
import matplotlib.pyplot as plt

# ---------- Security Key (must match capture script) ----------
key = b'F4Wj8bYcQdZrFx19Kk_1zThV6d14WZt_hsqe2nF5Bgk='
cipher = Fernet(key)

DB = "retina_data.db"

# ---------- Helper: decrypt safely ----------
def safe_decrypt(token):
    try:
        return cipher.decrypt(token.encode()).decode()
    except Exception:
        return "Error decrypting"

# ---------- The main viewer (wrapped in function) ----------
def open_db_viewer():
    conn = sqlite3.connect(DB)
    cursor = conn.cursor()

    root = tk.Tk()
    root.title("Retina Results Viewer")
    root.geometry("1150x650")

    # ---------------- Search + Date Filter Frame ----------------
    filter_frame = tk.Frame(root)
    filter_frame.pack(pady=10)

    tk.Label(filter_frame, text="Search Patient:").grid(row=0, column=0, padx=5)
    search_entry = tk.Entry(filter_frame, width=20)
    search_entry.grid(row=0, column=1, padx=5)

    tk.Label(filter_frame, text="From (YYYY-MM-DD):").grid(row=0, column=2, padx=5)
    from_entry = tk.Entry(filter_frame, width=12)
    from_entry.grid(row=0, column=3, padx=5)

    tk.Label(filter_frame, text="To (YYYY-MM-DD):").grid(row=0, column=4, padx=5)
    to_entry = tk.Entry(filter_frame, width=12)
    to_entry.grid(row=0, column=5, padx=5)

    # ---------------- Treeview Setup ----------------
    tree = ttk.Treeview(
        root,
        columns=("id", "patient_name", "result", "normal_score", "rd_score", "timestamp", "image"),
        show="headings"
    )

    tree.heading("id", text="ID")
    tree.heading("patient_name", text="Patient")
    tree.heading("result", text="AI Result")
    tree.heading("normal_score", text="Normal Score")
    tree.heading("rd_score", text="RD Score")
    tree.heading("timestamp", text="Timestamp")
    tree.heading("image", text="Image Path")

    tree.column("id", width=40)
    tree.column("patient_name", width=120)
    tree.column("result", width=220)
    tree.column("normal_score", width=120)
    tree.column("rd_score", width=120)
    tree.column("timestamp", width=160)
    tree.column("image", width=250)

    tree.pack(fill="both", expand=True)

    # ---------------- Functions ----------------
    def color_rows():
        for item in tree.get_children():
            values = tree.item(item, "values")
            result = values[2]
            if "No Retinal Disease" in result:
                tree.tag_configure("normal", foreground="green")
                tree.item(item, tags=("normal",))
            elif "Possible Retinal Detachment" in result:
                tree.tag_configure("rd", foreground="red")
                tree.item(item, tags=("rd",))

    def load_data(filter_name="", from_date="", to_date=""):
        # Clear previous rows
        for row in tree.get_children():
            tree.delete(row)

        query = "SELECT id, patient_name, image_path, encrypted_result, normal_score, rd_score, timestamp FROM results WHERE 1=1"
        params = []
        if filter_name:
            query += " AND patient_name LIKE ?"
            params.append("%" + filter_name + "%")
        if from_date:
            query += " AND date(timestamp) >= ?"
            params.append(from_date)
        if to_date:
            query += " AND date(timestamp) <= ?"
            params.append(to_date)

        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()

        for row in rows:
            try:
                decrypted_result = safe_decrypt(row[3])
            except:
                decrypted_result = "Error decrypting"
            # insert (id, patient, result, normal_score, rd_score, timestamp, image_path)
            tree.insert("", "end", values=(row[0], row[1], decrypted_result, row[4], row[5], row[6], row[2]))

        color_rows()

    def apply_filters():
        filter_name = search_entry.get().strip()
        from_date = from_entry.get().strip()
        to_date = to_entry.get().strip()
        load_data(filter_name, from_date, to_date)

    def show_image():
        selected = tree.focus()
        if not selected:
            messagebox.showerror("Error", "Please select a record")
            return
        values = tree.item(selected, "values")
        img_path = values[6]
        try:
            img = Image.open(img_path)
            img = img.resize((400, 400))
            img_tk = ImageTk.PhotoImage(img)
            top = tk.Toplevel(root)
            top.title("Captured Image")
            lbl = tk.Label(top, image=img_tk)
            lbl.image = img_tk
            lbl.pack()
        except Exception as e:
            messagebox.showerror("Error", f"Cannot open image: {e}")

    def export_data():
        cursor.execute("SELECT id, patient_name, image_path, encrypted_result, normal_score, rd_score, timestamp FROM results")
        rows = cursor.fetchall()
        data = []
        for row in rows:
            try:
                decrypted_result = safe_decrypt(row[3])
            except:
                decrypted_result = "Error decrypting"
            data.append([row[0], row[1], decrypted_result, row[4], row[5], row[6], row[2]])

        df = pd.DataFrame(data, columns=["ID", "Patient", "AI Result", "Normal Score", "RD Score", "Timestamp", "Image Path"])
        filetypes = [("Excel files", "*.xlsx"), ("CSV files", "*.csv")]
        filepath = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=filetypes)
        if filepath:
            try:
                if filepath.endswith(".csv"):
                    df.to_csv(filepath, index=False)
                else:
                    df.to_excel(filepath, index=False)
                messagebox.showinfo("Success", f"Data exported successfully to {filepath}")
            except Exception as e:
                messagebox.showerror("Error", f"Export failed: {e}")

    def show_summary():
        cursor.execute("SELECT encrypted_result FROM results")
        rows = cursor.fetchall()
        normal_count = rd_count = 0
        for row in rows:
            try:
                result = safe_decrypt(row[0])
            except:
                result = "Error"
            if "No Retinal Disease" in result:
                normal_count += 1
            elif "Possible Retinal Detachment" in result:
                rd_count += 1
        labels = ["No Retinal Disease", "Possible Retinal Detachment"]
        counts = [normal_count, rd_count]
        plt.pie(counts, labels=labels, autopct="%1.1f%%", colors=["green", "red"])
        plt.title("Patient Distribution")
        plt.show()

    # ---------------- Buttons ----------------
    search_btn = tk.Button(filter_frame, text="Apply Filters", command=apply_filters, bg="lightgreen")
    search_btn.grid(row=0, column=6, padx=5)
    reset_btn = tk.Button(filter_frame, text="Reset", command=lambda: load_data(), bg="lightblue")
    reset_btn.grid(row=0, column=7, padx=5)

    btn_preview = tk.Button(root, text="Preview Image", command=show_image, bg="lightyellow")
    btn_preview.pack(pady=5)
    btn_export = tk.Button(root, text="Export Data", command=export_data, bg="orange")
    btn_export.pack(pady=5)
    btn_summary = tk.Button(root, text="Show Summary Chart", command=show_summary, bg="pink")
    btn_summary.pack(pady=5)

    # Initial Load
    load_data()

    root.mainloop()
    conn.close()

# ---------- Login Screen ----------
def login_screen():
    login_root = tk.Tk()
    login_root.title("Doctor Login")
    login_root.geometry("320x180")

    tk.Label(login_root, text="Username:").pack(pady=(12, 2))
    username_entry = tk.Entry(login_root)
    username_entry.pack(pady=2)

    tk.Label(login_root, text="Password:").pack(pady=(8, 2))
    password_entry = tk.Entry(login_root, show="*")
    password_entry.pack(pady=2)

    def attempt_login():
        username = username_entry.get().strip()
        password = password_entry.get().strip()
        conn = sqlite3.connect(DB)
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
        if cur.fetchone():
            conn.close()
            messagebox.showinfo("Login Success", f"Welcome {username}")
            login_root.destroy()
            open_db_viewer()
        else:
            conn.close()
            messagebox.showerror("Login Failed", "Incorrect username or password")

    tk.Button(login_root, text="Login", command=attempt_login, bg="lightblue").pack(pady=12)
    login_root.mainloop()

if __name__ == "__main__":
    # start with login
    login_screen()
