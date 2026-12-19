"""Helpers to serialize MongoDB BSON documents cleanly into JSON responses."""

from datetime import datetime
from typing import Any
from bson import ObjectId


def serialize_value(value: Any) -> Any:
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, list):
        return [serialize_value(item) for item in value]
    if isinstance(value, dict):
        return {k: serialize_value(v) for k, v in value.items()}
    return value


def serialize_user(user_doc: dict) -> dict:
    return {
        "id": str(user_doc["_id"]),
        "name": user_doc.get("name", ""),
        "email": user_doc.get("email", ""),
        "role": user_doc.get("role", "candidate"),
        "is_active": user_doc.get("is_active", True),
        "preferred_language": user_doc.get("preferred_language", "English"),
        "bio": user_doc.get("bio", ""),
        "created_at": serialize_value(user_doc.get("created_at")),
    }
