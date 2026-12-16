
import os
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient

# Load environment variables from backend/.env
env_path = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(env_path)

# MongoDB configuration
MONGODB_URI = os.getenv("MONGODB_URI")

DATABASE_NAME = os.getenv(
    "DATABASE_NAME",
    "multilingual_interview"
)

# Initialize MongoDB client and database
client = None
database = None

if MONGODB_URI:
    client = MongoClient(
        MONGODB_URI,
        serverSelectionTimeoutMS=5000
    )
    database = client[DATABASE_NAME]


# Check MongoDB connection
def check_database_connection():
    if client is None:
        print("MongoDB URI is missing in environment variables")
        return False

    try:
        client.admin.command("ping")
        print("MongoDB Connected Successfully!")
        return True

    except Exception as error:
        print("MongoDB Connection Failed:", error)
        return False


# Get database instance
def get_database():
    return database


# Create database indexes
def create_database_indexes():
    if database is not None:
        database["users"].create_index(
            "email",
            unique=True
        )
        print("Database indexes created successfully!")
