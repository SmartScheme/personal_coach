"""Azure neyron ovoz (o'zbek, rus, ingliz): jonli murabbiy ko'rsatmalari uchun qisqa mp3; Redis'da keshlanadi."""
import base64
import hashlib
from xml.sax.saxutils import escape

import httpx

from app.core.config import settings
from app.core.redis import get_redis

VOICES = {"uz": ("uz-UZ", "uz-UZ-MadinaNeural"), "ru": ("ru-RU", "ru-RU-SvetlanaNeural"), "en": ("en-US", "en-US-JennyNeural")}
CACHE_SEC = 30 * 86400


async def synthesize(text: str, lang: str) -> bytes:
    locale, voice = VOICES.get(lang, VOICES["uz"])
    key = f"tts:{lang}:{hashlib.sha1(text.encode()).hexdigest()}"
    try:
        cached = await get_redis().get(key)
        if cached:
            return base64.b64decode(cached)
    except Exception:
        pass
    if not settings.AZURE_SPEECH_API_KEY:
        raise RuntimeError("TTS not configured")
    ssml = f"<speak version='1.0' xml:lang='{locale}'><voice name='{voice}'>{escape(text)}</voice></speak>"
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.post(
            f"https://{settings.AZURE_SPEECH_REGION}.tts.speech.microsoft.com/cognitiveservices/v1",
            content=ssml.encode(),
            headers={
                "Ocp-Apim-Subscription-Key": settings.AZURE_SPEECH_API_KEY,
                "Content-Type": "application/ssml+xml",
                "X-Microsoft-OutputFormat": "audio-24khz-48kbitrate-mono-mp3",
                "User-Agent": "peak-coach",
            },
        )
    r.raise_for_status()
    try:
        await get_redis().set(key, base64.b64encode(r.content), ex=CACHE_SEC)
    except Exception:
        pass
    return r.content
