# backend.py
import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "library.db")

def connect():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    # Users (for login)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        full_name TEXT
    )
    """)
    # Books
    cur.execute("""
    CREATE TABLE IF NOT EXISTS books(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        author TEXT,
        year INTEGER,
        isbn TEXT,
        available INTEGER DEFAULT 1,
        cover_path TEXT
    )
    """)
    # Members
    cur.execute("""
    CREATE TABLE IF NOT EXISTS members(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT,
        phone TEXT
    )
    """)
    # Issued
    cur.execute("""
    CREATE TABLE IF NOT EXISTS issued(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        book_id INTEGER,
        member_id INTEGER,
        date_issued TEXT,
        date_returned TEXT,
        FOREIGN KEY(book_id) REFERENCES books(id),
        FOREIGN KEY(member_id) REFERENCES members(id)
    )
    """)
    conn.commit()
    # create default admin if not exists
    cur.execute("SELECT * FROM users WHERE username='admin'")
    if cur.fetchone() is None:
        cur.execute("INSERT INTO users (username, password, full_name) VALUES (?,?,?)",
                    ("admin", "admin123", "Library Admin"))
        conn.commit()
    conn.close()

# ---- USER / AUTH ----
def verify_user(username, password):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id, username, full_name FROM users WHERE username=? AND password=?", (username, password))
    row = cur.fetchone()
    conn.close()
    return row  # None or (id, username, full_name)

def add_user(username, password, full_name):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("INSERT INTO users (username, password, full_name) VALUES (?,?,?)", (username, password, full_name))
    conn.commit()
    conn.close()

# ---- BOOK OPERATIONS ----
def add_book(title, author, year, isbn, cover_path=None):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("INSERT INTO books (title, author, year, isbn, available, cover_path) VALUES (?,?,?,?,1,?)",
                (title, author, year or None, isbn, cover_path))
    conn.commit()
    conn.close()

def view_books():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT * FROM books")
    rows = cur.fetchall()
    conn.close()
    return rows

def search_books(title="", author="", year="", isbn=""):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""SELECT * FROM books WHERE 
                   title LIKE ? AND author LIKE ? AND (year LIKE ? OR ? = '') AND isbn LIKE ?""",
                ('%'+title+'%', '%'+author+'%', '%'+year+'%', year, '%'+isbn+'%'))
    rows = cur.fetchall()
    conn.close()
    return rows

def delete_book(id):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    # optionally delete cover file? we only remove DB reference
    cur.execute("DELETE FROM books WHERE id=?", (id,))
    conn.commit()
    conn.close()

def update_book(id, title, author, year, isbn, cover_path=None):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("UPDATE books SET title=?, author=?, year=?, isbn=?, cover_path=? WHERE id=?",
                (title, author, year or None, isbn, cover_path, id))
    conn.commit()
    conn.close()

# ---- MEMBER OPS ----
def add_member(name, email, phone):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("INSERT INTO members (name, email, phone) VALUES (?,?,?)", (name, email, phone))
    conn.commit()
    conn.close()

def view_members():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT * FROM members")
    rows = cur.fetchall()
    conn.close()
    return rows

def delete_member(id):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("DELETE FROM members WHERE id=?", (id,))
    conn.commit()
    conn.close()

# ---- ISSUE / RETURN OPS ----
def issue_book(book_id, member_id, date=None):
    date = date or datetime.now().strftime("%Y-%m-%d")
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    # check availability
    cur.execute("SELECT available FROM books WHERE id=?", (book_id,))
    r = cur.fetchone()
    if not r:
        conn.close()
        raise ValueError("Book ID not found")
    if r[0] == 0:
        conn.close()
        raise ValueError("Book not available")
    cur.execute("UPDATE books SET available=0 WHERE id=?", (book_id,))
    cur.execute("INSERT INTO issued (book_id, member_id, date_issued, date_returned) VALUES (?,?,?,NULL)",
                (book_id, member_id, date))
    conn.commit()
    conn.close()

def return_book(issue_id, return_date=None):
    return_date = return_date or datetime.now().strftime("%Y-%m-%d")
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT book_id FROM issued WHERE id=?", (issue_id,))
    r = cur.fetchone()
    if not r:
        conn.close()
        raise ValueError("Issue record not found")
    book_id = r[0]
    cur.execute("UPDATE issued SET date_returned=? WHERE id=?", (return_date, issue_id))
    cur.execute("UPDATE books SET available=1 WHERE id=?", (book_id,))
    conn.commit()
    conn.close()

def view_issued():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
    SELECT issued.id, books.id, books.title, members.id, members.name, issued.date_issued, issued.date_returned
    FROM issued
    INNER JOIN books ON issued.book_id = books.id
    INNER JOIN members ON issued.member_id = members.id
    ORDER BY issued.date_issued DESC
    """)
    rows = cur.fetchall()
    conn.close()
    return rows

def filter_issued(member_name="", book_title="", returned=None):
    # returned: None -> all, True -> returned only, False -> not returned
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    q = """SELECT issued.id, books.id, books.title, members.id, members.name, issued.date_issued, issued.date_returned
           FROM issued
           INNER JOIN books ON issued.book_id = books.id
           INNER JOIN members ON issued.member_id = members.id
           WHERE books.title LIKE ? AND members.name LIKE ?"""
    params = ['%'+book_title+'%', '%'+member_name+'%']
    if returned is True:
        q += " AND issued.date_returned IS NOT NULL"
    elif returned is False:
        q += " AND issued.date_returned IS NULL"
    q += " ORDER BY issued.date_issued DESC"
    cur.execute(q, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---- EXPORTS ----
def books_to_list():
    return view_books()

def members_to_list():
    return view_members()

# initialize DB on import
connect()
