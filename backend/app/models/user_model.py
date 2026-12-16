
from datetime import datetime, timezone
from bson import ObjectId


def create_user_document(username: str, email: str, hashed_password: str):
    return {
        "username": username,
        "email": email.lower(),
        "password": hashed_password,
        "created_at": datetime.now(timezone.utc),
        "is_active": True
    }


def serialize_user(user):
    return {
        "id": str(user["_id"]),
        "username": user["username"],
        "email": user["email"],
        "created_at": user["created_at"]
    }
