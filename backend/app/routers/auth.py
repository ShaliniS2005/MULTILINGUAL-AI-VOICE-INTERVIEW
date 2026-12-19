"""Authentication routes: register, login, current user, profile, password reset."""

from datetime import datetime, timedelta, timezone
import secrets
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.errors import DuplicateKeyError

from app.database import get_database
from app.models.schemas import (
    ForgotPasswordRequest,
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    ResetPasswordRequest,
)
from app.utils.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.utils.serializers import serialize_user

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest):
    db = get_database()
    email = payload.email.lower().strip()

    existing = db.users.find_one({"email": email})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    # First registered user can be candidate by default; admins can be seeded or promoted.
    user_doc = {
        "name": payload.name,
        "email": email,
        "hashed_password": hash_password(payload.password),
        "role": "candidate",
        "is_active": True,
        "preferred_language": "English",
        "bio": "",
        "created_at": datetime.now(timezone.utc),
    }

    try:
        result = db.users.insert_one(user_doc)
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from exc

    user_doc["_id"] = result.inserted_id
    token = create_access_token(
        subject=str(result.inserted_id),
        email=email,
        role=user_doc["role"],
    )
    return {
        "message": "Registration successful.",
        "access_token": token,
        "token_type": "bearer",
        "user": serialize_user(user_doc),
    }


@router.post("/login")
def login(payload: LoginRequest):
    db = get_database()
    email = payload.email.lower().strip()
    user = db.users.find_one({"email": email})

    if not user or not verify_password(payload.password, user.get("hashed_password", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if user.get("is_active") is False:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled. Please contact support.",
        )

    token = create_access_token(
        subject=str(user["_id"]),
        email=email,
        role=user.get("role", "candidate"),
    )
    return {
        "message": "Login successful.",
        "access_token": token,
        "token_type": "bearer",
        "user": serialize_user(user),
    }


@router.get("/me")
def get_me(current_user: dict = Depends(get_current_user)):
    return {"user": serialize_user(current_user)}


@router.put("/profile")
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: dict = Depends(get_current_user),
):
    db = get_database()
    updates = {}
    if payload.name is not None:
        cleaned = payload.name.strip()
        if len(cleaned) < 2:
            raise HTTPException(status_code=400, detail="Name must be at least 2 characters.")
        updates["name"] = cleaned
    if payload.preferred_language is not None:
        updates["preferred_language"] = payload.preferred_language.strip()
    if payload.bio is not None:
        updates["bio"] = payload.bio.strip()

    if updates:
        db.users.update_one({"_id": current_user["_id"]}, {"$set": updates})

    updated = db.users.find_one({"_id": ObjectId(current_user["_id"])})
    return {
        "message": "Profile updated successfully.",
        "user": serialize_user(updated),
    }


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest):
    db = get_database()
    email = payload.email.lower().strip()
    user = db.users.find_one({"email": email})
    if not user:
        # Return generic success message without leaking account existence,
        # while clearly indicating no reset code if testing locally.
        return {
            "message": "If an account exists for that email, a password reset code has been generated.",
            "reset_token": None,
        }

    reset_token = secrets.token_hex(4).upper()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)
    db.users.update_one(
        {"_id": user["_id"]},
        {
            "$set": {
                "reset_token_hash": hash_password(reset_token),
                "reset_token_expires_at": expires_at,
            }
        },
    )
    return {
        "message": "Password reset code generated (valid for 15 minutes).",
        "reset_token": reset_token,
    }


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest):
    db = get_database()
    email = payload.email.lower().strip()
    user = db.users.find_one({"email": email})
    if not user:
        raise HTTPException(status_code=400, detail="Invalid email or reset code.")

    token_hash = user.get("reset_token_hash")
    expires_at = user.get("reset_token_expires_at")
    if not token_hash or not expires_at:
        raise HTTPException(status_code=400, detail="No active password reset request found.")

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if datetime.now(timezone.utc) > expires_at:
        raise HTTPException(status_code=400, detail="Reset code has expired. Please request a new one.")

    if not verify_password(payload.reset_token.strip().upper(), token_hash):
        raise HTTPException(status_code=400, detail="Invalid reset code.")

    db.users.update_one(
        {"_id": user["_id"]},
        {
            "$set": {"hashed_password": hash_password(payload.new_password)},
            "$unset": {"reset_token_hash": "", "reset_token_expires_at": ""},
        },
    )
    return {"message": "Password has been reset successfully. You can now log in."}
