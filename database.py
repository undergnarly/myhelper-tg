"""
Database module for MyHelper bot
Handles SQLite database operations
"""
import sqlite3
from datetime import datetime
from typing import Optional, List, Dict, Any
import os


class Database:
    def __init__(self, db_path: str = "data/myhelper.db"):
        """Initialize database connection"""
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.init_database()

    def get_connection(self):
        """Get database connection"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_database(self):
        """Initialize database tables"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Finances table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS finances (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                category TEXT NOT NULL,
                subcategory TEXT,
                description TEXT,
                amount REAL NOT NULL,
                currency TEXT,
                invoice_number TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        """)

        # Ideas table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ideas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                category TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        """)

        # Contacts table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                category TEXT NOT NULL,
                name TEXT NOT NULL,
                phone TEXT,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        """)

        conn.commit()
        conn.close()

    # User operations
    def add_user(self, user_id: int, username: str = None, first_name: str = None, last_name: str = None):
        """Add or update user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO users (user_id, username, first_name, last_name)
            VALUES (?, ?, ?, ?)
        """, (user_id, username, first_name, last_name))
        conn.commit()
        conn.close()

    # Finance operations
    def add_finance(self, user_id: int, category: str, amount: float,
                   subcategory: str = None, description: str = None,
                   currency: str = None, invoice_number: str = None) -> int:
        """Add finance record"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO finances (user_id, category, subcategory, description, amount, currency, invoice_number)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (user_id, category, subcategory, description, amount, currency, invoice_number))
        conn.commit()
        record_id = cursor.lastrowid
        conn.close()
        return record_id

    def get_finances(self, user_id: int, category: str = None, limit: int = 10) -> List[Dict]:
        """Get finance records"""
        conn = self.get_connection()
        cursor = conn.cursor()

        if category:
            cursor.execute("""
                SELECT * FROM finances
                WHERE user_id = ? AND category = ?
                ORDER BY created_at DESC LIMIT ?
            """, (user_id, category, limit))
        else:
            cursor.execute("""
                SELECT * FROM finances
                WHERE user_id = ?
                ORDER BY created_at DESC LIMIT ?
            """, (user_id, limit))

        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def get_finance_summary(self, user_id: int, category: str = None) -> Dict:
        """Get finance summary statistics"""
        conn = self.get_connection()
        cursor = conn.cursor()

        if category:
            cursor.execute("""
                SELECT
                    COUNT(*) as count,
                    SUM(amount) as total,
                    AVG(amount) as average,
                    currency
                FROM finances
                WHERE user_id = ? AND category = ?
                GROUP BY currency
            """, (user_id, category))
        else:
            cursor.execute("""
                SELECT
                    COUNT(*) as count,
                    SUM(amount) as total,
                    AVG(amount) as average,
                    currency
                FROM finances
                WHERE user_id = ?
                GROUP BY currency
            """, (user_id,))

        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    # Ideas operations
    def add_idea(self, user_id: int, category: str, content: str) -> int:
        """Add idea"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO ideas (user_id, category, content)
            VALUES (?, ?, ?)
        """, (user_id, category, content))
        conn.commit()
        idea_id = cursor.lastrowid
        conn.close()
        return idea_id

    def get_ideas(self, user_id: int, category: str = None, limit: int = 10) -> List[Dict]:
        """Get ideas"""
        conn = self.get_connection()
        cursor = conn.cursor()

        if category:
            cursor.execute("""
                SELECT * FROM ideas
                WHERE user_id = ? AND category = ?
                ORDER BY created_at DESC LIMIT ?
            """, (user_id, category, limit))
        else:
            cursor.execute("""
                SELECT * FROM ideas
                WHERE user_id = ?
                ORDER BY created_at DESC LIMIT ?
            """, (user_id, limit))

        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    # Contact operations
    def add_contact(self, user_id: int, category: str, name: str,
                   phone: str = None, description: str = None) -> int:
        """Add contact"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO contacts (user_id, category, name, phone, description)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, category, name, phone, description))
        conn.commit()
        contact_id = cursor.lastrowid
        conn.close()
        return contact_id

    def get_contacts(self, user_id: int, category: str = None, limit: int = 50) -> List[Dict]:
        """Get contacts"""
        conn = self.get_connection()
        cursor = conn.cursor()

        if category:
            cursor.execute("""
                SELECT * FROM contacts
                WHERE user_id = ? AND category = ?
                ORDER BY name LIMIT ?
            """, (user_id, category, limit))
        else:
            cursor.execute("""
                SELECT * FROM contacts
                WHERE user_id = ?
                ORDER BY name LIMIT ?
            """, (user_id, limit))

        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
