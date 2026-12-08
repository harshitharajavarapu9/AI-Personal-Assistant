
from pathlib import Path
import sqlite3


# =====================================
# DATABASE PATH
# =====================================

DB_PATH = (
    Path(__file__).resolve().parent.parent
    / "assistant.db"
)


# =====================================
# DATABASE CONNECTION
# =====================================

def get_connection():

    conn = sqlite3.connect(DB_PATH)

    conn.row_factory = sqlite3.Row

    # Enable foreign key support
    conn.execute("PRAGMA foreign_keys = ON")


    # =================================
    # USERS TABLE
    # =================================

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)


    # =================================
    # TASKS TABLE
    # =================================

    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            due_date TEXT DEFAULT '',
            priority TEXT DEFAULT 'Medium',
            status TEXT DEFAULT 'Pending',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            user_id INTEGER,
            FOREIGN KEY (user_id)
                REFERENCES users(id)
                ON DELETE CASCADE
        )
    """)


    # =================================
    # DATABASE MIGRATION
    # =================================

    columns = conn.execute(
        "PRAGMA table_info(tasks)"
    ).fetchall()

    column_names = [
        column["name"] for column in columns
    ]

    # Add user_id to an existing tasks table
    if "user_id" not in column_names:

        conn.execute("""
            ALTER TABLE tasks
            ADD COLUMN user_id INTEGER
        """)


    # =================================
    # INDEX FOR FASTER SEARCH
    # =================================

    conn.execute("""
        CREATE INDEX IF NOT EXISTS
        idx_tasks_user_id
        ON tasks(user_id)
    """)


    conn.commit()

    return conn
