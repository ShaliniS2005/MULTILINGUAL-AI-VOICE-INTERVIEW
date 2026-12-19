"""Utility script to create or promote an Admin user in MongoDB."""

import argparse
from datetime import datetime, timezone
from app.database import ensure_indexes, get_database
from app.utils.security import hash_password


def main():
    parser = argparse.ArgumentParser(description="Create or promote an admin user.")
    parser.add_argument("--name", default="Platform Admin")
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    args = parser.parse_args()

    ensure_indexes()
    db = get_database()
    email = args.email.lower().strip()
    existing = db.users.find_one({"email": email})
    if existing:
        db.users.update_one(
            {"_id": existing["_id"]},
            {"$set": {"role": "admin", "is_active": True}},
        )
        print(f"Promoted existing user '{email}' to admin.")
    else:
        db.users.insert_one(
            {
                "name": args.name,
                "email": email,
                "hashed_password": hash_password(args.password),
                "role": "admin",
                "is_active": True,
                "preferred_language": "English",
                "bio": "System Administrator",
                "created_at": datetime.now(timezone.utc),
            }
        )
        print(f"Created admin account '{email}'.")


if __name__ == "__main__":
    main()
