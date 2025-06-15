import json
import sqlite3

# File paths
DATA_JSON = "data.json"
DB_PATH = "users.db"

# Load data from JSON
with open(DATA_JSON, "r") as f:
    data = json.load(f)

subscribers = data.get("subscribers", [])
blocked = data.get("blocked", [])

# Connect to SQLite and ensure table exists
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()
c.execute('''CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    status TEXT CHECK(status IN ('subscribed', 'blocked')) NOT NULL
)''')

# Insert users
for user_id in subscribers:
    c.execute("INSERT OR REPLACE INTO users (id, status) VALUES (?, ?)", (user_id, "subscribed"))

for user_id in blocked:
    c.execute("INSERT OR REPLACE INTO users (id, status) VALUES (?, ?)", (user_id, "blocked"))

conn.commit()
conn.close()

print("✅ Migration complete. Check your admin panel.")
