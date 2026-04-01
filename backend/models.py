import sqlite3
from werkzeug.security import generate_password_hash
from config import DATABASE_PATH


def get_db():
    """Get a database connection with row factory."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't exist."""
    conn = get_db()
    cursor = conn.cursor()

    # Migrate users table if it lacks full_name
    cursor.execute("PRAGMA table_info(users)")
    columns = [row["name"] for row in cursor.fetchall()]
    
    if "full_name" not in columns:
        # Recreate users table to apply new schema
        cursor.execute("DROP TABLE IF EXISTS users")
        
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT,
            email TEXT UNIQUE NOT NULL,
            mobile_number TEXT,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('user', 'manager')),
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS energy_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            temperature REAL,
            humidity REAL,
            current REAL,
            power REAL,
            voltage REAL,
            device_status TEXT DEFAULT 'ON'
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS login_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            role TEXT,
            login_time DATETIME DEFAULT CURRENT_TIMESTAMP,
            logout_time DATETIME,
            ip_address TEXT,
            device TEXT,
            status TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


def seed_users():
    """Seed/refresh default users on every startup for guaranteed correctness."""
    conn = get_db()
    cursor = conn.cursor()

    users = [
        ("System Operator", "operator@system.com", "1234567890", generate_password_hash("operator123"), "user"),
        ("System Manager", "manager@system.com",  "0987654321", generate_password_hash("manager123"),  "manager"),
    ]

    for name, email, mobile, pw_hash, role in users:
        # Always update password hash to prevent stale/corrupted hash issues
        cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
        existing = cursor.fetchone()
        if existing:
            cursor.execute(
                "UPDATE users SET full_name = ?, mobile_number = ?, password_hash = ?, role = ? WHERE email = ?",
                (name, mobile, pw_hash, role, email),
            )
        else:
            cursor.execute(
                "INSERT INTO users (full_name, email, mobile_number, password_hash, role) VALUES (?, ?, ?, ?, ?)",
                (name, email, mobile, pw_hash, role),
            )

    conn.commit()
    conn.close()

