"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    """Centralized settings for backend services."""

    APP_NAME: str = "Multilingual AI Voice Interview API"
    APP_VERSION: str = "1.0.0"

    MONGODB_URI: str = os.getenv("MONGODB_URI", "mongodb://127.0.0.1:27017")
    MONGODB_DB_NAME: str = os.getenv("MONGODB_DB_NAME", "multilingual_voice_interview")

    JWT_SECRET: str = os.getenv("JWT_SECRET", "dev-multilingual-voice-interview-secret-key-2026")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_EXPIRE_MINUTES: int = int(os.getenv("JWT_EXPIRE_MINUTES", "1440"))

    CORS_ORIGINS: List[str] = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if origin.strip()
    ]

    AI_PROVIDER: str = os.getenv("AI_PROVIDER", "auto").lower()
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "").strip()
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip()
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "").strip()
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()

    STT_PROVIDER: str = os.getenv("STT_PROVIDER", "auto").lower()
    TTS_PROVIDER: str = os.getenv("TTS_PROVIDER", "edge_tts").lower()

    MAX_RESUME_SIZE_BYTES: int = int(os.getenv("MAX_RESUME_SIZE_MB", "5")) * 1024 * 1024
    MAX_AUDIO_SIZE_BYTES: int = int(os.getenv("MAX_AUDIO_SIZE_MB", "15")) * 1024 * 1024

    UPLOAD_DIR: Path = BASE_DIR / "uploads"
    RESUME_UPLOAD_DIR: Path = UPLOAD_DIR / "resumes"
    AUDIO_UPLOAD_DIR: Path = UPLOAD_DIR / "audio"


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.RESUME_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    settings.AUDIO_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    return settings
