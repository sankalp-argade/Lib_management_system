# main.py
import tkinter as tk
from tkinter import messagebox, filedialog
from tkinter import ttk
from PIL import Image, ImageTk
import backend
import os
from datetime import datetime
import pandas as pd
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

APP_DIR = os.path.dirname(__file__)

# ----------------- Helper utilities -----------------
def center_window(win, w=1000, h=650):
    sw = win.winfo_screenwidth()
    sh = win.winfo_screenheight()
    x = (sw - w) // 2
    y = (sh - h) // 2
    win.geometry(f"{w}x{h}+{x}+{y}")

# ----------------- Login Window -----------------
class LoginWindow:
    def __init__(self, root):
        self.root = root
        root.title("Library Management — Login")
        center_window(root, 420, 260)
        root.resizable(False, False)

        frm = tk.Frame(root, padx=20, pady=20)
        frm.pack(expand=True, fill=tk.BOTH)

        tk.Label(frm, text="Username").grid(row=0, column=0, sticky="e")
        tk.Label(frm, text="Password").grid(row=1, column=0, sticky="e")

        self.username = tk.StringVar()
        self.password = tk.StringVar()
        tk.Entry(frm, textvariable=self.username).grid(row=0, column=1, pady=8)
        tk.Entry(frm, textvariable=self.password, show="*").grid(row=1, column=1, pady=8)

        tk.Button(frm, text="Login", width=12, command=self.login).grid(row=2, column=0, pady=10)
        tk.Button(frm, text="Register (new user)", width=15, command=self.register).grid(row=2, column=1, pady=10)

    def login(self):
        user = backend.verify_user(self.username.get().strip(), self.password.get().strip())
        if user:
            # open main app
            self.root.destroy()
            main_app = tk.Tk()
            App(main_app, user)
            main_app.mainloop()
        else:
            messagebox.showerror("Login failed", "Invalid username or password")

    def register(self):
        # simple register: create user with given username/password
        uname = self.username.get().strip()
        pwd = self.password.get().strip()
        if not uname or not pwd:
            messagebox.showwarning("Input required", "Enter username and password")
            return
        try:
            backend.add_user(uname, pwd, uname)
            messagebox.showinfo("Success", "User created. Now login.")
        except Exception as e:
            messagebox.showerror("Error", f"Could not create user: {e}")

# ----------------- Main App -----------------
class App:
    def __init__(self, root, user):
        self.user = user
        self.root = root
        root.title("Library Management System")
        center_window(root, 1100, 700)
        root.config(bg="#f7f7f7")
        # layout: left panel controls, right notebook for lists/dashboards
        left = tk.Frame(root, width=340, padx=10, pady=10, bg="#f0f0f0")
        left.pack(side=tk.LEFT, fill=tk.Y)

        right = tk.Frame(root, padx=10, pady=10)
        right.pack(side=tk.RIGHT, expand=True, fill=tk.BOTH)

        # --- User Info ---
        tk.Label(left, text=f"User: {self.user[2]}", font=("Arial", 11, "bold"), bg="#f0f0f0").pack(anchor="w")
        tk.Button(left, text="Export Issued PDF", width=25, command=self.export_issued_pdf).pack(pady=6)
        tk.Button(left, text="Export Books -> Excel", width=25, command=self.export_books_excel).pack(pady=6)
        tk.Button(left, text="Export Members -> Excel", width=25, command=self.export_members_excel).pack(pady=6)

        # --- Book form ---
        tk.Label(left, text="Add / Update Book", font=("Arial", 10, "bold"), bg="#f0f0f0").pack(anchor="w", pady=(10,0))
        self.title_var = tk.StringVar(); self.author_var = tk.StringVar()
        self.year_var = tk.StringVar(); self.isbn_var = tk.StringVar(); self.cover_path = None

        tk.Label(left, text="Title", bg="#f0f0f0").pack(anchor="w")
        tk.Entry(left, textvariable=self.title_var, width=30).pack()
        tk.Label(left, text="Author", bg="#f0f0f0").pack(anchor="w")
        tk.Entry(left, textvariable=self.author_var, width=30).pack()
        tk.Label(left, text="Year", bg="#f0f0f0").pack(anchor="w")
        tk.Entry(left, textvariable=self.year_var, width=30).pack()
        tk.Label(left, text="ISBN", bg="#f0f0f0").pack(anchor="w")
        tk.Entry(left, textvariable=self.isbn_var, width=30).pack()

        tk.Button(left, text="Choose Cover Image", width=25, command=self.choose_cover).pack(pady=6)
        tk.Button(left, text="Add Book", width=25, command=self.add_book).pack(pady=3)
        tk.Button(left, text="Update Selected Book", width=25, command=self.update_book).pack(pady=3)
        tk.Button(left, text="Delete Selected Book", width=25, command=self.delete_book).pack(pady=3)

        # --- Issue / Return ---
        tk.Label(left, text="Issue / Return", font=("Arial", 10, "bold"), bg="#f0f0f0").pack(anchor="w", pady=(12,0))
        self.issue_book_id = tk.StringVar(); self.issue_member_id = tk.StringVar(); self.return_issue_id = tk.StringVar()
        tk.Entry(left, textvariable=self.issue_book_id, width=15).pack(pady=(6,0))
        tk.Label(left, text="Book ID (Issue)", bg="#f0f0f0").pack()
        tk.Entry(left, textvariable=self.issue_member_id, width=15).pack()
        tk.Label(left, text="Member ID (Issue)", bg="#f0f0f0").pack()
        tk.Button(left, text="Issue Book", width=25, command=self.issue_book).pack(pady=4)

        tk.Entry(left, textvariable=self.return_issue_id, width=15).pack(pady=(6,0))
        tk.Label(left, text="Issue ID (Return)", bg="#f0f0f0").pack()
        tk.Button(left, text="Return Book", width=25, command=self.return_book).pack(pady=4)

        # --- Right: Notebook for views ---
        nb = ttk.Notebook(right)
        nb.pack(expand=True, fill=tk.BOTH)

        # Books tab
        self.tab_books = tk.Frame(nb)
        nb.add(self.tab_books, text="Books")
        self.setup_books_tab(self.tab_books)

        # Members tab
        self.tab_members = tk.Frame(nb)
        nb.add(self.tab_members, text="Members")
        self.setup_members_tab(self.tab_members)

        # Issued tab / dashboard
        self.tab_issued = tk.Frame(nb)
        nb.add(self.tab_issued, text="Issued / History")
        self.setup_issued_tab(self.tab_issued)

        # initial load
        self.load_books()
        self.load_members()
        self.load_issued()

    # ----- Left helpers -----
    def choose_cover(self):
        path = filedialog.askopenfilename(title="Select cover image",
                                          filetypes=[("Images","*.png *.jpg *.jpeg *.bmp"), ("All files","*.*")])
        if path:
            self.cover_path = path
            messagebox.showinfo("Cover selected", os.path.basename(path))

    def add_book(self):
        try:
            backend.add_book(self.title_var.get().strip(), self.author_var.get().strip(),
                             int(self.year_var.get()) if self.year_var.get().strip() else None,
                             self.isbn_var.get().strip(), self.cover_path)
            messagebox.showinfo("Success", "Book added")
            self.clear_book_form()
            self.load_books()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def update_book(self):
        try:
            sel = self.get_selected_book()
            if not sel:
                messagebox.showwarning("Select", "Select a book in the list to update")
                return
            book_id = sel[0]
            backend.update_book(book_id, self.title_var.get().strip(), self.author_var.get().strip(),
                                int(self.year_var.get()) if self.year_var.get().strip() else None,
                                self.isbn_var.get().strip(), self.cover_path or sel[6])
            messagebox.showinfo("Updated", "Book updated")
            self.clear_book_form()
            self.load_books()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def delete_book(self):
        sel = self.get_selected_book()
        if not sel:
            messagebox.showwarning("Select", "Select a book in the list to delete")
            return
        if messagebox.askyesno("Confirm", f"Delete book '{sel[2]}'?"):
            backend.delete_book(sel[0])
            self.load_books()

    def issue_book(self):
        try:
            backend.issue_book(int(self.issue_book_id.get()), int(self.issue_member_id.get()))
            messagebox.showinfo("Issued", "Book issued successfully")
            self.load_books(); self.load_issued()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def return_book(self):
        try:
            backend.return_book(int(self.return_issue_id.get()))
            messagebox.showinfo("Returned", "Book returned successfully")
            self.load_books(); self.load_issued()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def clear_book_form(self):
        self.title_var.set(""); self.author_var.set(""); self.year_var.set(""); self.isbn_var.set(""); self.cover_path = None

    # ----- Books tab -----
    def setup_books_tab(self, parent):
        top = tk.Frame(parent)
        top.pack(fill=tk.X, pady=6)
        tk.Label(top, text="Search:").pack(side=tk.LEFT, padx=(6,2))
        self.search_entry = tk.Entry(top)
        self.search_entry.pack(side=tk.LEFT, padx=(0,6))
        tk.Button(top, text="Search", command=self.search_books).pack(side=tk.LEFT)
        tk.Button(top, text="Refresh", command=self.load_books).pack(side=tk.LEFT, padx=6)

        # Treeview
        cols = ("ID", "Title", "Author", "Year", "ISBN", "Available", "Cover")
        self.tree_books = ttk.Treeview(parent, columns=cols, show="headings", height=20)
        for c in cols:
            self.tree_books.heading(c, text=c)
            self.tree_books.column(c, anchor="w", width=120)
        self.tree_books.pack(expand=True, fill=tk.BOTH)
        self.tree_books.bind("<<TreeviewSelect>>", self.on_book_select)

        # thumbnail area
        self.thumb_label = tk.Label(parent)
        self.thumb_label.pack(pady=6)

    def load_books(self):
        for i in self.tree_books.get_children():
            self.tree_books.delete(i)
        for b in backend.view_books():
            # b: (id, title, author, year, isbn, available, cover_path)
            self.tree_books.insert("", tk.END, values=(b[0], b[1], b[2], b[3], b[4], "Yes" if b[5] else "No", b[6] or ""))

    def search_books(self):
        txt = self.search_entry.get().strip()
        res = backend.search_books(title=txt, author=txt, year="", isbn="")
        for i in self.tree_books.get_children():
            self.tree_books.delete(i)
        for b in res:
            self.tree_books.insert("", tk.END, values=(b[0], b[1], b[2], b[3], b[4], "Yes" if b[5] else "No", b[6] or ""))

    def on_book_select(self, event):
        sel = self.get_selected_book()
        if not sel: return
        # populate left form
        self.title_var.set(sel[1]); self.author_var.set(sel[2]); self.year_var.set(sel[3] or ""); self.isbn_var.set(sel[4] or "")
        # show thumbnail
        cover = sel[6]
        if cover and os.path.exists(cover):
            try:
                img = Image.open(cover)
                img.thumbnail((160,220))
                self.thumb = ImageTk.PhotoImage(img)
                self.thumb_label.config(image=self.thumb)
            except Exception:
                self.thumb_label.config(image="", text="(cannot open image)")
        else:
            self.thumb_label.config(image="", text="(no cover)")

    def get_selected_book(self):
        sel = self.tree_books.selection()
        if not sel:
            return None
        vals = self.tree_books.item(sel[0])["values"]
        # match to DB structure: we stored cover in the 7th column index 6
        return vals  # list-like (id, title, author, year, isbn, available, cover)

    # ----- Members tab -----
    def setup_members_tab(self, parent):
        frm = tk.Frame(parent, pady=6)
        frm.pack(fill=tk.X)
        tk.Label(frm, text="Name").grid(row=0, column=0); tk.Label(frm, text="Email").grid(row=1, column=0); tk.Label(frm, text="Phone").grid(row=2, column=0)
        self.mem_name = tk.StringVar(); self.mem_email = tk.StringVar(); self.mem_phone = tk.StringVar()
        tk.Entry(frm, textvariable=self.mem_name).grid(row=0, column=1, padx=6)
        tk.Entry(frm, textvariable=self.mem_email).grid(row=1, column=1, padx=6)
        tk.Entry(frm, textvariable=self.mem_phone).grid(row=2, column=1, padx=6)
        tk.Button(frm, text="Add Member", command=self.add_member).grid(row=3, column=0, pady=6)
        tk.Button(frm, text="Refresh", command=self.load_members).grid(row=3, column=1, pady=6)

        cols = ("ID", "Name", "Email", "Phone")
        self.tree_members = ttk.Treeview(parent, columns=cols, show="headings", height=18)
        for c in cols:
            self.tree_members.heading(c, text=c)
            self.tree_members.column(c, width=150)
        self.tree_members.pack(expand=True, fill=tk.BOTH)
        self.tree_members.bind("<Delete>", self.delete_member_event)

    def add_member(self):
        try:
            backend.add_member(self.mem_name.get().strip(), self.mem_email.get().strip(), self.mem_phone.get().strip())
            messagebox.showinfo("Added", "Member added")
            self.mem_name.set(""); self.mem_email.set(""); self.mem_phone.set("")
            self.load_members()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def delete_member_event(self, event=None):
        sel = self.tree_members.selection()
        if not sel: return
        vals = self.tree_members.item(sel[0])["values"]
        if messagebox.askyesno("Confirm", f"Delete member '{vals[1]}'?"):
            backend.delete_member(vals[0])
            self.load_members()

    def load_members(self):
        for i in self.tree_members.get_children(): self.tree_members.delete(i)
        for m in backend.view_members():
            self.tree_members.insert("", tk.END, values=(m[0], m[1], m[2], m[3]))

    # ----- Issued / history tab -----
    def setup_issued_tab(self, parent):
        top = tk.Frame(parent, pady=6)
        top.pack(fill=tk.X)
        tk.Label(top, text="Filter by member").pack(side=tk.LEFT, padx=(6,2))
        self.filter_member = tk.Entry(top); self.filter_member.pack(side=tk.LEFT, padx=6)
        tk.Label(top, text="Filter by book").pack(side=tk.LEFT, padx=(6,2))
        self.filter_book = tk.Entry(top); self.filter_book.pack(side=tk.LEFT, padx=6)
        self.return_filter = tk.StringVar(value="all")
        ttk.Combobox(top, textvariable=self.return_filter, values=["all", "returned", "not returned"], width=14).pack(side=tk.LEFT, padx=6)
        tk.Button(top, text="Apply", command=self.apply_issued_filter).pack(side=tk.LEFT, padx=6)
        tk.Button(top, text="Refresh", command=self.load_issued).pack(side=tk.LEFT, padx=6)

        cols = ("Issue ID", "Book ID", "Book Title", "Member ID", "Member Name", "Date Issued", "Date Returned")
        self.tree_issued = ttk.Treeview(parent, columns=cols, show="headings", height=20)
        for c in cols:
            self.tree_issued.heading(c, text=c)
            self.tree_issued.column(c, width=130)
        self.tree_issued.pack(expand=True, fill=tk.BOTH)

    def load_issued(self):
        for i in self.tree_issued.get_children(): self.tree_issued.delete(i)
        for it in backend.view_issued():
            self.tree_issued.insert("", tk.END, values=it)

    def apply_issued_filter(self):
        member = self.filter_member.get().strip()
        book = self.filter_book.get().strip()
        rf = self.return_filter.get()
        if rf == "all": returned = None
        elif rf == "returned": returned = True
        else: returned = False
        rows = backend.filter_issued(member_name=member, book_title=book, returned=returned)
        for i in self.tree_issued.get_children(): self.tree_issued.delete(i)
        for it in rows:
            self.tree_issued.insert("", tk.END, values=it)

    # ----- Exports -----
    def export_books_excel(self):
        try:
            data = backend.books_to_list()
            df = pd.DataFrame(data, columns=["id","title","author","year","isbn","available","cover_path"])
            path = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel","*.xlsx")], title="Save books as")
            if path:
                df.to_excel(path, index=False)
                messagebox.showinfo("Done", f"Books exported to {path}")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def export_members_excel(self):
        try:
            data = backend.members_to_list()
            df = pd.DataFrame(data, columns=["id","name","email","phone"])
            path = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel","*.xlsx")], title="Save members as")
            if path:
                df.to_excel(path, index=False)
                messagebox.showinfo("Done", f"Members exported to {path}")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def export_issued_pdf(self):
        try:
            rows = backend.view_issued()
            path = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF","*.pdf")], title="Save issued report")
            if not path:
                return
            c = canvas.Canvas(path, pagesize=letter)
            w, h = letter
            c.setFont("Helvetica-Bold", 14)
            c.drawString(36, h-36, "Issued Books Report")
            c.setFont("Helvetica", 10)
            y = h-60
            c.drawString(36, y, "ID  | Book Title (ID) | Member (ID) | Issued | Returned")
            y -= 16
            for r in rows:
                line = f"{r[0]:<3} | {r[2]} ({r[1]}) | {r[4]} ({r[3]}) | {r[5]} | {r[6] or '-'}"
                if y < 60:
                    c.showPage(); y = h-60
                c.drawString(36, y, line[:120])
                y -= 14
            c.save()
            messagebox.showinfo("Saved", f"PDF saved to {path}")
        except Exception as e:
            messagebox.showerror("Error", str(e))

# ----------------- Start app -----------------
if __name__ == "__main__":
    root = tk.Tk()
    LoginWindow(root)
    root.mainloop()
