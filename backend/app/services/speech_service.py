"""Multilingual Text-to-Speech (TTS) and Speech-to-Text (STT) services."""

import io
import math
from pathlib import Path
import struct
import uuid
import wave
import edge_tts
import httpx
import speech_recognition as sr

from app.config import get_settings
from app.services.language_config import get_language_meta

ALLOWED_AUDIO_EXTENSIONS = {".wav", ".webm", ".ogg", ".mp3", ".m4a"}


async def synthesize_speech_bytes(text: str, language: str) -> tuple[bytes, str]:
    """
    Generate speech audio bytes (MP3) in the selected language using language-specific neural voices.
    Uses OpenAI TTS if configured and TTS_PROVIDER=openai, else Microsoft Edge Neural TTS (edge-tts).
    """
    lang_meta = get_language_meta(language)
    settings = get_settings()

    if settings.TTS_PROVIDER == "openai" and settings.OPENAI_API_KEY:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                "https://api.openai.com/v1/audio/speech",
                headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                json={
                    "model": "gpt-4o-mini-tts",
                    "voice": "alloy",
                    "input": text,
                },
            )
            resp.raise_for_status()
            return resp.content, "openai_tts"

    voice = lang_meta["tts_voice"]
    communicate = edge_tts.Communicate(text=text, voice=voice)
    audio_buffer = io.BytesIO()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio_buffer.write(chunk["data"])
    audio_bytes = audio_buffer.getvalue()
    if not audio_bytes:
        raise RuntimeError("TTS generated empty audio stream.")
    return audio_bytes, f"edge_tts:{voice}"


def inspect_wav_metrics(wav_bytes: bytes) -> dict:
    """Validate WAV structure and compute duration and RMS volume to detect silence/noise."""
    try:
        with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
            channels = wf.getnchannels()
            sample_width = wf.getsampwidth()
            framerate = wf.getframerate()
            n_frames = wf.getnframes()
            duration = n_frames / float(framerate) if framerate > 0 else 0.0
            raw = wf.readframes(min(n_frames, framerate * 30))

        rms = 0.0
        if sample_width == 2 and len(raw) >= 2:
            count = len(raw) // 2
            samples = struct.unpack(f"<{count}h", raw[: count * 2])
            mean_sq = sum(s * s for s in samples) / max(1, count)
            rms = math.sqrt(mean_sq) / 32768.0

        return {
            "valid_wav": True,
            "channels": channels,
            "sample_rate": framerate,
            "duration_seconds": round(duration, 2),
            "rms_level": round(rms, 4),
            "is_silent": rms < 0.003 or duration < 0.4,
        }
    except Exception:
        return {
            "valid_wav": False,
            "duration_seconds": 0.0,
            "rms_level": 0.0,
            "is_silent": False,
        }


def transcribe_audio_file(
    audio_bytes: bytes,
    filename: str,
    language: str,
    browser_transcript: str = "",
) -> dict:
    """
    Validate, persist, and transcribe candidate audio in the selected language (en / ta / hi).
    Supports Groq Whisper, OpenAI Whisper, SpeechRecognition (Google STT), and browser fallback.
    """
    settings = get_settings()
    lang_meta = get_language_meta(language)
    ext = Path(filename or "recording.wav").suffix.lower()
    if ext not in ALLOWED_AUDIO_EXTENSIONS:
        raise ValueError(f"Unsupported audio format '{ext}'. Supported: {', '.join(sorted(ALLOWED_AUDIO_EXTENSIONS))}")

    if not audio_bytes or len(audio_bytes) < 100:
        raise ValueError("Audio recording is empty. Please speak clearly and try again.")
    if len(audio_bytes) > settings.MAX_AUDIO_SIZE_BYTES:
        raise ValueError("Audio file exceeds maximum size limit.")

    wav_metrics = inspect_wav_metrics(audio_bytes) if ext == ".wav" else {"valid_wav": False, "is_silent": False}

    saved_filename = f"audio_{uuid.uuid4().hex[:12]}{ext}"
    saved_path = settings.AUDIO_UPLOAD_DIR / saved_filename
    saved_path.write_bytes(audio_bytes)
    audio_ref = f"/api/speech/audio/{saved_filename}"

    if wav_metrics.get("is_silent") and not browser_transcript.strip():
        return {
            "transcript": "",
            "audio_reference": audio_ref,
            "stt_provider": "audio_validation",
            "language": lang_meta["name"],
            "metrics": wav_metrics,
            "warning": "No clear speech detected in microphone recording (audio too quiet or too short).",
        }

    # 1. Groq / OpenAI Whisper API (true multilingual audio transcription)
    provider = settings.STT_PROVIDER
    if provider in {"auto", "groq"} and settings.GROQ_API_KEY:
        try:
            with httpx.Client(timeout=45.0) as client:
                resp = client.post(
                    "https://api.groq.com/openai/v1/audio/transcriptions",
                    headers={"Authorization": f"Bearer {settings.GROQ_API_KEY}"},
                    data={"model": "whisper-large-v3", "language": lang_meta["stt_language"]},
                    files={"file": (saved_filename, audio_bytes, "audio/wav" if ext == ".wav" else "audio/webm")},
                )
                resp.raise_for_status()
                text = resp.json().get("text", "").strip()
                if text:
                    return {
                        "transcript": text,
                        "audio_reference": audio_ref,
                        "stt_provider": "groq_whisper_large_v3",
                        "language": lang_meta["name"],
                        "metrics": wav_metrics,
                    }
        except Exception:
            pass

    if provider in {"auto", "openai"} and settings.OPENAI_API_KEY:
        try:
            with httpx.Client(timeout=45.0) as client:
                resp = client.post(
                    "https://api.openai.com/v1/audio/transcriptions",
                    headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                    data={"model": "whisper-1", "language": lang_meta["stt_language"]},
                    files={"file": (saved_filename, audio_bytes, "audio/wav" if ext == ".wav" else "audio/webm")},
                )
                resp.raise_for_status()
                text = resp.json().get("text", "").strip()
                if text:
                    return {
                        "transcript": text,
                        "audio_reference": audio_ref,
                        "stt_provider": "openai_whisper",
                        "language": lang_meta["name"],
                        "metrics": wav_metrics,
                    }
        except Exception:
            pass

    # 2. Language-specific SpeechRecognition for WAV files
    if ext == ".wav" and wav_metrics.get("valid_wav"):
        recognizer = sr.Recognizer()
        try:
            with sr.AudioFile(str(saved_path)) as source:
                recognizer.adjust_for_ambient_noise(source, duration=0.2)
                audio_data = recognizer.record(source)
            text = recognizer.recognize_google(audio_data, language=lang_meta["locale"]).strip()
            if text:
                return {
                    "transcript": text,
                    "audio_reference": audio_ref,
                    "stt_provider": f"google_stt:{lang_meta['locale']}",
                    "language": lang_meta["name"],
                    "metrics": wav_metrics,
                }
        except Exception:
            pass

    # 3. Browser Web Speech API transcript fallback (still stores validated audio recording!)
    if browser_transcript.strip():
        return {
            "transcript": browser_transcript.strip(),
            "audio_reference": audio_ref,
            "stt_provider": f"web_speech_api:{lang_meta['locale']}",
            "language": lang_meta["name"],
            "metrics": wav_metrics,
        }

    return {
        "transcript": "",
        "audio_reference": audio_ref,
        "stt_provider": "unavailable",
        "language": lang_meta["name"],
        "metrics": wav_metrics,
        "warning": "Could not transcribe audio automatically. Please retry speaking or use the text answer box.",
    }
