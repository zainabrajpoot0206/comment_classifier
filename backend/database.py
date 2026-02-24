from pymongo import MongoClient, ASCENDING
from datetime import datetime

client = MongoClient("mongodb://localhost:27017")
db = client["comment_app"]

# Collections
users_collection = db["users"]
sessions_collection = db["sessions"]
password_resets_collection = db["password_resets"]

# Simple indexes without TTL (temporary fix)
try:
    # Users collection
    users_collection.create_index("email", unique=True)
    users_collection.create_index("username", unique=True)
    
    # Sessions collection
    sessions_collection.create_index("token", unique=True)
    
    # Password resets collection
    password_resets_collection.create_index("token", unique=True)
    
    print("✅ Basic indexes created successfully")
    
except Exception as e:
    print(f"⚠️ Index creation warning: {e}")