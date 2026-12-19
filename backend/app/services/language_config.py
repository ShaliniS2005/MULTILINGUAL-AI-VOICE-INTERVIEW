"""Extensible multilingual registry for question generation, STT, TTS, and evaluation."""

from typing import Dict, List

SUPPORTED_LANGUAGES: Dict[str, dict] = {
    "English": {
        "code": "en",
        "locale": "en-IN",
        "native_name": "English",
        "tts_voice": "en-IN-NeerjaNeural",
        "tts_voice_alt": "en-US-JennyNeural",
        "stt_language": "en",
        "greeting_template": "Hello {name}! Welcome to your {role} interview. Let's begin with your first question.",
        "closing_template": "Thank you {name}! You have completed all questions. Your evaluation report is ready.",
    },
    "Tamil": {
        "code": "ta",
        "locale": "ta-IN",
        "native_name": "தமிழ்",
        "tts_voice": "ta-IN-PallaviNeural",
        "tts_voice_alt": "ta-IN-ValluvarNeural",
        "stt_language": "ta",
        "greeting_template": "வணக்கம் {name}! உங்கள் {role} நேர்காணலுக்கு வரவேற்கிறோம். முதல் கேள்வியுடன் தொடங்கலாம்.",
        "closing_template": "நன்றி {name}! அனைத்து கேள்விகளையும் முடித்துவிட்டீர்கள். உங்கள் மதிப்பீட்டு அறிக்கை தயாராக உள்ளது.",
    },
    "Hindi": {
        "code": "hi",
        "locale": "hi-IN",
        "native_name": "हिन्दी",
        "tts_voice": "hi-IN-SwaraNeural",
        "tts_voice_alt": "hi-IN-MadhurNeural",
        "stt_language": "hi",
        "greeting_template": "नमस्ते {name}! आपके {role} इंटरव्यू में स्वागत है। आइए पहले प्रश्न से शुरुआत करते हैं।",
        "closing_template": "धन्यवाद {name}! आपने सभी प्रश्न पूरे कर लिए हैं। आपकी मूल्यांकन रिपोर्ट तैयार है।",
    },
}


def normalize_language(language: str) -> str:
    """Resolve a language name or code to a canonical supported language key."""
    if not language:
        return "English"
    cleaned = language.strip().lower()
    for key, meta in SUPPORTED_LANGUAGES.items():
        if cleaned in {key.lower(), meta["code"], meta["locale"].lower()}:
            return key
    raise ValueError(
        f"Unsupported language '{language}'. Supported languages: {', '.join(SUPPORTED_LANGUAGES.keys())}"
    )


def get_language_meta(language: str) -> dict:
    canonical = normalize_language(language)
    return {"name": canonical, **SUPPORTED_LANGUAGES[canonical]}


def list_supported_languages() -> List[dict]:
    return [{"name": key, **meta} for key, meta in SUPPORTED_LANGUAGES.items()]
