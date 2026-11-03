from openai import AsyncOpenAI

from app.core.config import settings

PLACEHOLDERS = {"", "YOUR_OPENAI_KEY", "your_openai_api_key"}


def _api_key() -> str:
    return settings.AI_API_KEY or settings.OPENAI_API_KEY


def ai_configured() -> bool:
    """Haqiqiy AI provayder bormi: kalit yoki o'z endpoint'i (masalan lokal Ollama)."""
    return bool(settings.AI_BASE_URL) or _api_key() not in PLACEHOLDERS


def get_ai_client() -> AsyncOpenAI:
    """OpenAI-mos har qanday provayder: OpenAI, Azure/GitHub Models, Groq, OpenRouter, Ollama."""
    key = _api_key()
    return AsyncOpenAI(
        api_key="ollama" if key in PLACEHOLDERS else key,  # lokal serverlar kalitni tekshirmaydi
        base_url=settings.AI_BASE_URL or None,
        timeout=60.0,
    )
