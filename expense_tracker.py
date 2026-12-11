import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import csv
from datetime import date
from pathlib import Path
from decimal import Decimal, InvalidOperation

db_path = Path(__file__).with_name("expenses.db")
conn = sqlite3.connect(db_path)

conn.execute("""
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT,
    description TEXT,
    category TEXT,
    amount INTEGER
)
""")
conn.commit()


def refresh():
    for item in table.get_children():
        table.delete(item)

    rows = conn.execute(
        "SELECT * FROM expenses ORDER BY id DESC"
    ).fetchall()

    for row in rows:
        table.insert("", tk.END, values=(
            row[0], row[1], row[2],
            row[3], f"{row[4] / 100:.2f}"
        ))

    total = sum(row[4] for row in rows)

    total_label.config(
        text=f"Total Expenses: Rs. {total / 100:,.2f}"
    )

    count_label.config(
        text=f"Transactions: {len(rows)}"
    )


def add_expense():
    description = desc_entry.get().strip()
    category = category_box.get()

    try:
        amount = Decimal(amount_entry.get())

        if not amount.is_finite() or amount <= 0:
            raise ValueError

        if amount > 1000000000:
            raise ValueError

        paise = int(amount * 100)

        if paise <= 0 or amount * 100 != paise:
            raise ValueError

    except (InvalidOperation, ValueError):
        messagebox.showerror(
            "Error", "Enter a valid positive amount."
        )
        return

    if not description:
        messagebox.showerror(
            "Error", "Enter an expense description."
        )
        return

    conn.execute(
        """INSERT INTO expenses
        (date, description, category, amount)
        VALUES (?, ?, ?, ?)""",
        (date.today().isoformat(),
         description, category, paise)
    )

    conn.commit()

    desc_entry.delete(0, tk.END)
    amount_entry.delete(0, tk.END)

    refresh()


def delete_expense():
    selected = table.selection()

    if not selected:
        messagebox.showwarning(
            "Warning", "Select an expense to delete."
        )
        return

    if messagebox.askyesno(
        "Confirm", "Delete selected expenses?"
    ):
        for item in selected:
            expense_id = table.item(item)["values"][0]

            conn.execute(
                "DELETE FROM expenses WHERE id = ?",
                (expense_id,)
            )

        conn.commit()
        refresh()


def export_csv():
    path = filedialog.asksaveasfilename(
        defaultextension=".csv",
        filetypes=[("CSV Files", "*.csv")]
    )

    if not path:
        return

    rows = conn.execute(
        "SELECT * FROM expenses"
    ).fetchall()

    try:
        with open(path, "w", newline="",
                  encoding="utf-8-sig") as file:

            writer = csv.writer(file)

            writer.writerow([
                "ID", "Date", "Description",
                "Category", "Amount"
            ])

            for row in rows:
                description = row[2]

                if description.startswith(
                    ("=", "+", "-", "@", "\t", "\r", "\n")
                ):
                    description = "'" + description

                writer.writerow([
                    row[0], row[1], description,
                    row[3], f"{row[4] / 100:.2f}"
                ])

        messagebox.showinfo(
            "Success", "Expenses exported successfully!"
        )

    except OSError as error:
        messagebox.showerror("Export Error", str(error))


def show_summary():
    rows = conn.execute("""
        SELECT category, SUM(amount)
        FROM expenses
        GROUP BY category
        ORDER BY SUM(amount) DESC
    """).fetchall()

    summary = "\n".join(
        f"{category}: Rs. {amount / 100:,.2f}"
        for category, amount in rows
    )

    messagebox.showinfo(
        "Category Summary",
        summary or "No expenses recorded."
    )


def close_app():
    conn.close()
    root.destroy()


root = tk.Tk()
root.title("Personal Expense Tracker")
root.geometry("900x650")
root.minsize(760, 600)
root.configure(bg="#0f172a")

tk.Label(
    root,
    text="PERSONAL EXPENSE TRACKER",
    font=("Arial", 24, "bold"),
    bg="#0f172a",
    fg="#60a5fa"
).pack(pady=(25, 5))

tk.Label(
    root,
    text="Manage your daily expenses",
    font=("Arial", 12),
    bg="#0f172a",
    fg="#94a3b8"
).pack()

total_label = tk.Label(
    root,
    font=("Arial", 22, "bold"),
    bg="#0f172a",
    fg="#4ade80"
)
total_label.pack(pady=15)

count_label = tk.Label(
    root,
    font=("Arial", 12),
    bg="#0f172a",
    fg="white"
)
count_label.pack()

form = tk.Frame(root, bg="#1e293b")
form.pack(pady=20, padx=20, fill="x")

labels = ["Description", "Category", "Amount (Rs.)"]

for i, label in enumerate(labels):
    tk.Label(
        form,
        text=label,
        bg="#1e293b",
        fg="white",
        font=("Arial", 11)
    ).grid(row=0, column=i, padx=10, pady=10)

desc_entry = tk.Entry(form, width=25)
desc_entry.grid(row=1, column=0, padx=10, pady=10)

category_box = ttk.Combobox(
    form,
    values=[
        "Food", "Transport", "Shopping",
        "Education", "Bills", "Other"
    ],
    state="readonly",
    width=17
)
category_box.set("Food")
category_box.grid(row=1, column=1, padx=10)

amount_entry = tk.Entry(form, width=15)
amount_entry.grid(row=1, column=2, padx=10)

tk.Button(
    form,
    text="Add Expense",
    command=add_expense,
    bg="#2563eb",
    fg="white",
    font=("Arial", 11, "bold")
).grid(row=1, column=3, padx=10, pady=10)

table_frame = tk.Frame(root)
table_frame.pack(
    padx=20, pady=5, fill="both", expand=True
)

columns = (
    "ID", "Date", "Description",
    "Category", "Amount"
)

table = ttk.Treeview(
    table_frame,
    columns=columns,
    show="headings"
)

widths = [45, 110, 250, 130, 110]

for col, width in zip(columns, widths):
    table.heading(col, text=col)
    table.column(col, width=width, anchor="center")

scrollbar = ttk.Scrollbar(
    table_frame,
    orient="vertical",
    command=table.yview
)

table.configure(yscrollcommand=scrollbar.set)

scrollbar.pack(side="right", fill="y")
table.pack(side="left", fill="both", expand=True)

buttons = tk.Frame(root, bg="#0f172a")
buttons.pack(pady=15)

for text, command, color in [
    ("Delete Expense", delete_expense, "#dc2626"),
    ("Category Summary", show_summary, "#2563eb"),
    ("Export CSV", export_csv, "#16a34a")
]:
    tk.Button(
        buttons,
        text=text,
        command=command,
        bg=color,
        fg="white",
        font=("Arial", 11, "bold"),
        width=18
    ).pack(side="left", padx=8)

tk.Label(
    root,
    text="Developed by Parkesh S",
    bg="#0f172a",
    fg="#94a3b8"
).pack(pady=10)

root.protocol("WM_DELETE_WINDOW", close_app)

refresh()
root.mainloop()