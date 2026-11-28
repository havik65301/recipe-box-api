import sqlite3
from security import verify_password

# 1. Connect to your SQLite DB
conn = sqlite3.connect("recipes.db")
cursor = conn.cursor()

# 2. Fetch the test user
cursor.execute("SELECT id, username, password_hash FROM users WHERE username = ?", ("testuser",))
row = cursor.fetchone()
conn.close()

print("Row from DB:", row)

user_id, username, stored_hash = row

# 3. Try correct and wrong passwords
print("correct?", verify_password(stored_hash, "TempUserPw!234"))
print("wrong?  ", verify_password(stored_hash, "NotTheRightPw"))