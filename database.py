# Database construction and connection engines

import sqlite3
from pathlib import Path
from datetime import date, datetime

# set sqlite db path
db_path = Path(__file__).parent / 'finance.db'

# get connection
def get_connection():
    conn = sqlite3.connect(db_path)
    # enables foreign key relationships
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn



# create needed tables if they aren't already there
def create_tables(conn):
    # Creates cursor object
    cursor = conn.cursor()

    conn.execute("PRAGMA foreign_keys = ON")

    # accounts table setup
    cursor.execute("" \
    "CREATE TABLE IF NOT EXISTS accounts (" \
    "id INTEGER PRIMARY KEY AUTOINCREMENT," \
    "account_name TEXT NOT NULL," \
    "institution_name TEXT NOT NULL," \
    "account_last4 TEXT NOT NULL," \
    "account_type TEXT NOT NULL," \
    "added_date TEXT NOT NULL," \
    "last_import_date TEXT," \
    "active INTEGER NOT NULL DEFAULT 1" \
    ")" \
    "")

    # transactions table setup
    cursor.execute("" \
    "CREATE TABLE IF NOT EXISTS transactions (" \
    "id INTEGER PRIMARY KEY AUTOINCREMENT," \
    "account_id INTEGER NOT NULL," \
    "transaction_date TEXT NOT NULL," \
    "description TEXT NOT NULL," \
    "amount INTEGER NOT NULL," \
    "category_id INTEGER," \
    "FOREIGN KEY (category_id) REFERENCES categories (id)," \
    "FOREIGN KEY (account_id) REFERENCES accounts (id)" \
    ")" \
    "")

    # categories table setup
    cursor.execute("" \
    "CREATE TABLE IF NOT EXISTS categories (" \
    "id INTEGER PRIMARY KEY AUTOINCREMENT," \
    "category_name TEXT NOT NULL UNIQUE," \
    "category_type TEXT NOT NULL" \
    ")" \
    "")

    # category_rules table setup
    cursor.execute("" \
    "CREATE TABLE IF NOT EXISTS category_rules (" \
    "id INTEGER PRIMARY KEY AUTOINCREMENT," \
    "category_id INTEGER NOT NULL," \
    "match_text TEXT NOT NULL UNIQUE," \
    "match_type TEXT NOT NULL," \
    "FOREIGN KEY (category_id) REFERENCES categories (id)" \
    ")" \
    "")

    # adjustments table setup
    cursor.execute("" \
    "CREATE TABLE IF NOT EXISTS adjustments (" \
    "id INTEGER PRIMARY KEY AUTOINCREMENT," \
    "adj_date TEXT NOT NULL," \
    "from_category_id INTEGER NOT NULL," \
    "to_category_id INTEGER NOT NULL," \
    "memo TEXT NOT NULL," \
    "amount INTEGER NOT NULL," \
    "FOREIGN KEY (from_category_id) REFERENCES categories (id)," \
    "FOREIGN KEY (to_category_id) REFERENCES categories (id)" \
    ")" \
    "")

    # category_activity view setup, combines transactions with both sides of each adjustment
    # all category reports should read from this so adjustments are never missed
    cursor.execute("""
        CREATE VIEW IF NOT EXISTS category_activity AS
        SELECT transaction_date AS activity_date, description, category_id, amount
        FROM transactions
        UNION ALL
        SELECT adj_date, memo, from_category_id, -amount
        FROM adjustments
        UNION ALL
        SELECT adj_date, memo, to_category_id, amount
        FROM adjustments
    """)

    conn.commit()

def add_account(conn, name, institution, last4, account_type):
    with conn:
        cursor = conn.execute("""
            INSERT INTO accounts (
                account_name, institution_name, account_last4, account_type, added_date
            ) VALUES (?, ?, ?, ?, ?)

        """, (name, institution, last4, account_type, date.today().isoformat()))
    return cursor.lastrowid

def list_accounts(conn):
    cursor = conn.cursor()
    accounts = cursor.execute("""
        SELECT * FROM accounts WHERE active = 1
    """)
    return accounts.fetchall()

def replace_transactions(conn, account_id, start, end, rows):
    with conn:
        conn.execute("""
            DELETE FROM transactions WHERE account_id = ? AND transaction_date BETWEEN ? and ?
            """, (account_id, start.isoformat(), end.isoformat())
        )

        for row in rows:
            conn.execute("""
                INSERT INTO transactions (
                    account_id, transaction_date, description, amount
                ) VALUES (?, ?, ?, ?)""", (
                    account_id, 
                    row['date'].isoformat(),
                    row['description'],
                    row['amount'],)
            )

        conn.execute("""
            UPDATE accounts SET last_import_date = ? WHERE id = ?""", (
                date.today().isoformat(),
                account_id,
            ))

def add_category(conn, name, ctype):
    with conn:
        cursor = conn.execute("""
            INSERT INTO categories (
                category_name, category_type
            ) VALUES (?, ?)
""", (name, ctype))
    return cursor.lastrowid

def list_categories(conn):
    cursor = conn.cursor()
    categories = cursor.execute("""
        SELECT * FROM categories ORDER BY category_name ASC
""")
    return categories.fetchall()

def add_rule(conn, cat_id, desc):
    with conn:
        cursor = conn.execute("""
            INSERT INTO category_rules (
                category_id, match_text, match_type
            ) VALUES (?, ?, ?)
""", (cat_id, desc, 'EXACT'))
    return cursor.lastrowid


def list_uncategorized(conn):
    cursor = conn.cursor()
    uncategorized = cursor.execute("""
        SELECT description, COUNT(*) AS times, SUM(amount) as total
        FROM transactions
        WHERE category_id IS NULL
        GROUP BY description
        ORDER BY times DESC
""")
    return uncategorized.fetchall()

def apply_rules(conn):
    with conn:
        conn.execute("""
            UPDATE transactions SET category_id = (
                SELECT category_id
                FROM category_rules
                WHERE transactions.description = category_rules.match_text
            )
""")

# lists the rules for one category, with how often each one matches
def list_rules(conn, cat_id):
    rules = conn.execute("""
        SELECT category_rules.id, match_text, COUNT(transactions.id) AS times
        FROM category_rules
        LEFT JOIN transactions ON transactions.description = category_rules.match_text
        WHERE category_rules.category_id = ?
        GROUP BY category_rules.id
        ORDER BY match_text
    """, (cat_id,))
    return rules.fetchall()

# points an existing rule at a different category
def update_rule(conn, rule_id, cat_id):
    with conn:
        conn.execute("""
            UPDATE category_rules SET category_id = ? WHERE id = ?
        """, (cat_id, rule_id))

# lists months that have activity as YYYY-MM, newest first
def list_months(conn):
    months = conn.execute("""
        SELECT DISTINCT substr(activity_date, 1, 7) AS month
        FROM category_activity
        ORDER BY month DESC
    """)
    return [row['month'] for row in months]

# totals each category for a month, LEFT JOIN keeps uncategorized activity in the results
def category_totals(conn, month):
    totals = conn.execute("""
        SELECT category_activity.category_id, category_name, category_type,
            COUNT(*) AS times, SUM(amount) AS total
        FROM category_activity
        LEFT JOIN categories ON categories.id = category_activity.category_id
        WHERE substr(activity_date, 1, 7) = ?
        GROUP BY category_activity.category_id
        ORDER BY ABS(SUM(amount)) DESC
    """, (month,))
    return totals.fetchall()

# lists the activity behind one category total, IS also matches uncategorized (NULL)
def category_detail(conn, month, cat_id):
    detail = conn.execute("""
        SELECT activity_date, description, amount
        FROM category_activity
        WHERE substr(activity_date, 1, 7) = ? AND category_id IS ?
        ORDER BY activity_date
    """, (month, cat_id))
    return detail.fetchall()
