from pymongo import MongoClient

db = MongoClient("mongodb://localhost:27017")["test_database"]

result = db.tasks.update_one(
    {"id": "7df504e6-2fd6-4244-af25-d4b4d713d4d7"},
    {"$set": {"status": "completed"}}
)

print("Matched:", result.matched_count, "Modified:", result.modified_count)
