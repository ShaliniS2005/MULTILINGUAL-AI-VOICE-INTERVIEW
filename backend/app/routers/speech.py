"""Speech-to-Text, Text-to-Speech, and recorded audio playback routes."""

from pathlib import Path
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response

from app.config import get_settings
from app.models.schemas import TTSRequest
from app.services.speech_service import synthesize_speech_bytes, transcribe_audio_file
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/speech", tags=["Speech"])


@router.post("/tts")
async def text_to_speech(
    payload: TTSRequest,
    current_user: dict = Depends(get_current_user),
):
    try:
        audio_bytes, provider = await synthesize_speech_bytes(
            text=payload.text,
            language=payload.language,
        )
        return Response(
            content=audio_bytes,
            media_type="audio/mpeg",
            headers={"X-TTS-Provider": provider},
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Neural TTS service unavailable; use browser speech synthesis fallback. ({exc})",
        ) from exc


@router.post("/transcribe")
async def speech_to_text(
    audio: UploadFile = File(...),
    language: str = Form(default="English"),
    browser_transcript: str = Form(default=""),
    current_user: dict = Depends(get_current_user),
):
    audio_bytes = await audio.read()
    try:
        result = transcribe_audio_file(
            audio_bytes=audio_bytes,
            filename=audio.filename or "recording.wav",
            language=language,
            browser_transcript=browser_transcript,
        )
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/audio/{filename}")
def get_recorded_audio(filename: str):
    settings = get_settings()
    safe_name = Path(filename).name
    target = settings.AUDIO_UPLOAD_DIR / safe_name
    if not target.exists():
        raise HTTPException(status_code=404, detail="Audio recording not found.")
    return FileResponse(path=str(target))
