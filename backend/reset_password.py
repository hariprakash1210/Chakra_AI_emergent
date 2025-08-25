from pymongo import MongoClient
import bcrypt

# Connect to DB
db = MongoClient("mongodb://localhost:27017")["test_database"]

# Pick your user email
email = "raja@rajarajan.com"

# Choose a new password
new_password = "new_secret123"

# Hash it with bcrypt (same way as signup does)
password_hash = bcrypt.hashpw(new_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

# Update in DB
result = db.users.update_one(
    {"email": email},
    {"$set": {"password_hash": password_hash}}
)

print("Matched:", result.matched_count, "Modified:", result.modified_count)
