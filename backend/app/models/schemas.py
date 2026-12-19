"""Pydantic validation models for all API endpoints."""

from typing import List, Optional, Literal
from pydantic import BaseModel, EmailStr, Field, field_validator


# --- Authentication ---

class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    confirm_password: str = Field(..., min_length=6, max_length=128)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Full name must be at least 2 characters.")
        return cleaned

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, confirm_password: str, info) -> str:
        password = info.data.get("password")
        if password is not None and confirm_password != password:
            raise ValueError("Password and confirm password do not match.")
        return confirm_password


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    reset_token: str = Field(..., min_length=4)
    new_password: str = Field(..., min_length=6, max_length=128)
    confirm_password: str = Field(..., min_length=6, max_length=128)

    @field_validator("confirm_password")
    @classmethod
    def reset_passwords_match(cls, confirm_password: str, info) -> str:
        new_password = info.data.get("new_password")
        if new_password is not None and confirm_password != new_password:
            raise ValueError("New password and confirm password do not match.")
        return confirm_password


class ProfileUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    preferred_language: Optional[str] = None
    bio: Optional[str] = Field(default=None, max_length=500)


# --- Interviews ---

class CreateInterviewRequest(BaseModel):
    resume_id: str = Field(..., min_length=1)
    job_role: str = Field(..., min_length=2, max_length=120)
    custom_job_description: Optional[str] = Field(default="", max_length=3000)
    language: str = Field(default="English")
    interview_type: Literal["Technical", "HR", "Behavioral", "Mixed"] = "Mixed"
    difficulty: Literal["Beginner", "Intermediate", "Advanced"] = "Intermediate"
    question_count: Literal[5, 10, 15] = 5
    duration_minutes: int = Field(default=15, ge=5, le=90)


class GenerateQuestionsRequest(BaseModel):
    regenerate: bool = False


class SubmitAnswerRequest(BaseModel):
    question_id: str = Field(..., min_length=1)
    answer_text: str = Field(..., min_length=1, max_length=10000)
    audio_reference: Optional[str] = None
    detected_language: Optional[str] = None
    time_spent_seconds: Optional[int] = Field(default=0, ge=0)

    @field_validator("answer_text")
    @classmethod
    def clean_answer_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Answer text cannot be empty.")
        return cleaned


# --- Speech ---

class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=3000)
    language: str = Field(default="English")


# --- Admin ---

class AdminUserUpdateRequest(BaseModel):
    role: Optional[Literal["candidate", "admin"]] = None
    is_active: Optional[bool] = None
