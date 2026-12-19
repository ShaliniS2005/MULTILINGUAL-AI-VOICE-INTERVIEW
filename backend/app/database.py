"""MongoDB client connection, collection helpers, and index initialization."""

from typing import Optional
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.database import Database
from pymongo.errors import PyMongoError

from app.config import get_settings

_client: Optional[MongoClient] = None
_db: Optional[Database] = None


def get_mongo_client() -> MongoClient:
    """Return a singleton MongoClient configured for local MongoDB or Atlas."""
    global _client
    if _client is None:
        settings = get_settings()
        _client = MongoClient(
            settings.MONGODB_URI,
            serverSelectionTimeoutMS=5000,
            connectTimeoutMS=5000,
        )
    return _client


def get_database() -> Database:
    """Return the configured MongoDB database instance."""
    global _db
    if _db is None:
        settings = get_settings()
        _db = get_mongo_client()[settings.MONGODB_DB_NAME]
    return _db


def ensure_indexes() -> None:
    """Create indexes required for query performance and uniqueness."""
    db = get_database()
    db.users.create_index([("email", ASCENDING)], unique=True)
    db.resumes.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    db.interviews.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    db.answers.create_index([("interview_id", ASCENDING), ("question_id", ASCENDING)], unique=True)
    db.results.create_index([("interview_id", ASCENDING)], unique=True)
    db.results.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])


def check_db_health() -> tuple[bool, str]:
    """Ping MongoDB to verify connectivity."""
    try:
        get_mongo_client().admin.command("ping")
        return True, "connected"
    except PyMongoError as exc:
        return False, str(exc)


def close_mongo_client() -> None:
    """Close the MongoClient cleanly on shutdown."""
    global _client, _db
    if _client is not None:
        _client.close()
        _client = None
        _db = None
