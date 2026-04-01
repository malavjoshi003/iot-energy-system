import sqlite3
from werkzeug.security import check_password_hash, generate_password_hash

conn = sqlite3.connect('energy.db')
conn.row_factory = sqlite3.Row

# Show all users
rows = conn.execute('SELECT username, password_hash, role FROM users').fetchall()
print("=== USERS IN DATABASE ===")
for row in rows:
    username = row['username']
    role = row['role']
    test_pw = username + '123'
    ok = check_password_hash(row['password_hash'], test_pw)
    print(f"  User: {username} | Role: {role} | PW check '{test_pw}': {ok}")

print("")

# Re-seed with fresh hashes to guarantee correctness
print("=== RE-SEEDING USERS ===")
users = [
    ("operator", generate_password_hash("operator123"), "user"),
    ("manager",  generate_password_hash("manager123"),  "manager"),
]
for username, pw_hash, role in users:
    conn.execute("DELETE FROM users WHERE username = ?", (username,))
    conn.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)", (username, pw_hash, role))
conn.commit()
print("  Done. Users re-seeded.")

# Verify
rows = conn.execute('SELECT username, role FROM users').fetchall()
print("\n=== VERIFIED USERS ===")
for row in rows:
    print(f"  {row['username']} ({row['role']})")

conn.close()
