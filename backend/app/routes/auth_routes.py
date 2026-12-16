
from fastapi import APIRouter, HTTPException, status
from pymongo.errors import DuplicateKeyError

from app.config.database import get_database
from app.schemas.user_schema import UserRegister, UserLogin
from app.utils.security import (
    hash_password,
    verify_password,
    create_access_token
)
from app.models.user_model import create_user_document

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register_user(user: UserRegister):
    db = get_database()

    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    users = db["users"]

    email = user.email.lower()

    if users.find_one({"email": email}):
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    hashed_password = hash_password(user.password)

    user_document = create_user_document(
        user.username,
        email,
        hashed_password
    )

    try:
        result = users.insert_one(user_document)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    return {
        "message": "Registration successful",
        "user_id": str(result.inserted_id),
        "username": user.username,
        "email": email
    }


@router.post("/login")
def login_user(user: UserLogin):
    db = get_database()

    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    users = db["users"]

    existing_user = users.find_one({
        "email": user.email.lower()
    })

    if not existing_user or not verify_password(
        user.password,
        existing_user["password"]
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password"
        )

    if not existing_user.get("is_active", True):
        raise HTTPException(
            status_code=403,
            detail="Account is inactive"
        )

    access_token = create_access_token({
        "sub": str(existing_user["_id"]),
        "email": existing_user["email"]
    })

    return {
        "message": "Login successful",
        "access_token": access_token,
        "token_type": "bearer",
        "username": existing_user["username"]
    }
