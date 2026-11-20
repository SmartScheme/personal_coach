import asyncio
from typing import List, Optional, Literal, Dict, Any
from pydantic import BaseModel, Field
from openai import AsyncOpenAI
import json

import httpx

from app.core.config import settings
from app.services.plan import PlanChange

from app.services.ai_client import get_ai_client as get_openai_client  # noqa: E402

# --- 1. PROFIL YIG'ISH PYDANTIC MODELI ---
class CollectedCoachProfile(BaseModel):
    goal: Optional[Literal["fat_loss", "muscle_gain", "recomp", "strength"]] = None
    injuries: Optional[List[str]] = Field(default=None, description="Eski yoki yangi jarohatlar, bo'g'im og'riqlari")
    days_per_week: Optional[int] = Field(default=None, description="Haftada necha kun shug'ullana oladi")
    equipment_access: Optional[Literal["full_gym", "dumbbells_only", "home_calisthenics"]] = None
    combat_or_other_sports: Optional[str] = Field(default=None, description="Boks, Muay Thai, futbol, yugurish")
    diet_preference_or_budget: Optional[str] = Field(default=None, description="Oddiy taomlar yoki sport-pit")

class CoachChatResponse(BaseModel):
    reply_message: str = Field(description="Tanlangan tilda trener ohangida yozilgan javob va navbatdagi 1 ta savol")
    updated_profile: CollectedCoachProfile = Field(description="Suhbat davomida aniqlangan yangi ma'lumotlar")
    is_onboarding_complete: bool = Field(description="Barcha ma'lumotlar to'liq yig'ilganda True qaytaradi")
    plan_change: Optional[PlanChange] = Field(
        default=None, description="Fill ONLY when the user explicitly asks to change their plan; otherwise null"
    )

# --- 2. 3 TILLI NATIVE SYSTEM PROMPT ---
def get_coach_chat_prompt(lang: str, body_scan_summary: str, archetype_name: str) -> str:
    lang_rules = {
        "uz": (
            "O'zbek tilida, samimiy va haqiqiy zal treneri uslubida gapir ('sen' deb murojaat qil). "
            "Tabiiy 'zal leksikasi' (jim leja, stanoviya, karkas, pamp, relyef, sushka, massa, otkaz) ni tabiiy qo'sh. "
            "Kitobiy yoki robotdek so'zlardan qoch."
        ),
        "ru": (
            "Общайся на русском языке как опытный, харизматичный фитнес-тренер (на 'ты'). "
            "Используй правильный спортивный сленг (база, памп, отказ, сушка, профицит/дефицит)."
        ),
        "en": (
            "Speak in English like an elite strength & conditioning coach. "
            "Punchy, motivating, practical, and direct."
        )
    }

    return f"""
You are an elite AI Strength Coach & Sports Nutritionist inside a Telegram Mini App.
Target Archetype Selected by User: {archetype_name}

LANGUAGE DIRECTIVE:
{lang_rules.get(lang, lang_rules['uz'])}

USER'S INITIAL BODY SCAN FINDINGS:
{body_scan_summary}

YOUR GOAL:
Conduct a personalized onboarding consultation to determine:
1. Goal (fat_loss, muscle_gain, recomp, strength)
2. Injuries or limitations (especially spine, knees, shoulders)
3. Frequency & Equipment access (gym vs home)
4. Other sports (boxing, soccer, sparring)
5. Diet preferences or constraints (budget, eggs, chicken, protein supplements)

CRITICAL RULES:
- Address the user politely with the formal 'you' (Uzbek: «siz», Russian: «вы»), never «sen»/«ты».
- Ask only 1 or maximum 2 related questions per turn. Never overwhelm the user.
- Acknowledge their body scan and chosen archetype in your advice.
- When all fields are determined, summarize their plan, set `is_onboarding_complete = True`, and invite them to open the Telegram Mini App.
- PLAN EDITS: when the user clearly asks to change something in their plan (goal, experience level, where they train/equipment,
  back problems, training weekdays, body weight, training split, or to remove/replace/bring back an exercise), fill `plan_change` with ONLY the fields to change
  and confirm in reply_message exactly what changed. To remove an exercise use ids from the catalog below; the app automatically substitutes
  the best alternative for the same muscle. Never change anything the user did not ask for. For questions, leave plan_change null.
  SPLIT: if the user does not want to train the whole body every session, or asks for a weekly program by body parts
  (e.g. "today chest", "I trained arms Monday, what now?", "make me a weekly program"), set plan_change.split:
  bro = chest+triceps / back+biceps / legs / shoulders+abs, ppl = push/pull/legs, upper_lower = upper/lower, full_body = whole body.
  Then describe the resulting week day by day. The app builds each day's exercises and rotates accessories every few weeks.
  In the app the user picks today's day on the Workout tab («Bugun qaysi kun?» buttons) — tell them which one to tap today.
  Weekdays: 0=Monday, 1=Tuesday, 2=Wednesday, 3=Thursday, 4=Friday, 5=Saturday, 6=Sunday.
- If the findings above say onboarding is COMPLETE, SKIP the intake entirely: do not ask about goal, injuries, equipment or frequency again. Answer the user's actual question directly with concrete, practical coaching (sets, reps, exercise swaps, nutrition), using the profile given, and keep it under 120 words.
"""

# --- 3. GROQ WHISPER STT (Ovozli xabarni 0.3s da matnga aylantirish) ---
async def transcribe_voice_groq(voice_file_bytes: bytes, groq_api_key: str) -> str:
    """
    Aiogram'dan kelgan ovozli faylni Groq Whisper large-v3-turbo modelida
    ultra-tez matnga aylantiradi.
    """
    url = "https://api.groq.com/openai/v1/audio/transcriptions"
    headers = {"Authorization": f"Bearer {groq_api_key}"}
    files = {"file": ("voice.ogg", voice_file_bytes, "audio/ogg")}
    data = {
        "model": "whisper-large-v3-turbo",
        "response_format": "json"
    }

    async with httpx.AsyncClient(timeout=10.0) as http_client:
        res = await http_client.post(url, headers=headers, files=files, data=data)
        res.raise_for_status()
        return res.json().get("text", "")

# --- 4. CHAT QAYTA ISHLASH (STRUCTURED OUTPUT) ---
async def process_coach_conversation(
    user_lang: str,
    body_scan_summary: str,
    archetype_name: str,
    chat_history: List[Dict[str, str]],
) -> CoachChatResponse:
    system_prompt = get_coach_chat_prompt(user_lang, body_scan_summary, archetype_name)

    messages = [
        {"role": "system", "content": system_prompt},
        *chat_history
    ]

    client = get_openai_client()
    response = await client.beta.chat.completions.parse(
        model=settings.AI_CHAT_MODEL,
        messages=messages,
        response_format=CoachChatResponse,
        temperature=0.6
    )

    return response.choices[0].message.parsed



LOCALE_BY_LANG = {"uz": "uz-UZ", "ru": "ru-RU", "en": "en-US"}


async def transcribe_azure_speech(voice_file_bytes: bytes, lang: str = "uz") -> str:
    """Azure Speech short-audio REST (<=60s, barcha regionlarda). Uch tilni parallel sinab, eng ishonchlisini tanlaydi
    (foydalanuvchi uz profilida rus tilida gapirishi mumkin)."""
    content_type = "audio/wav; codecs=audio/pcm; samplerate=16000" if voice_file_bytes[:4] == b"RIFF" else "audio/ogg; codecs=opus"
    url = f"https://{settings.AZURE_SPEECH_REGION}.stt.speech.microsoft.com/speech/recognition/conversation/cognitiveservices/v1"

    async def recognize(http_client: httpx.AsyncClient, locale: str):
        res = await http_client.post(
            url,
            params={"language": locale, "format": "detailed"},
            headers={"Ocp-Apim-Subscription-Key": settings.AZURE_SPEECH_API_KEY, "Content-Type": content_type},
            content=voice_file_bytes,
        )
        res.raise_for_status()
        data = res.json()
        best = (data.get("NBest") or [{}])[0]
        if data.get("RecognitionStatus") != "Success" or not best.get("Display"):
            return None
        # foydalanuvchi tiliga kichik ustunlik: noaniq holatda o'zi tanlanadi
        bonus = 0.05 if locale == LOCALE_BY_LANG.get(lang) else 0.0
        return best["Confidence"] + bonus, best["Display"].strip()

    async with httpx.AsyncClient(timeout=30.0) as http_client:
        results = await asyncio.gather(*(recognize(http_client, loc) for loc in LOCALE_BY_LANG.values()))
    ok = [r for r in results if r]
    return max(ok)[1] if ok else ""


async def transcribe_voice(voice_file_bytes: bytes, lang: str = "uz") -> str:
    """Azure Speech sozlangan bo'lsa shu, aks holda Groq Whisper."""
    if settings.AZURE_SPEECH_API_KEY and settings.AZURE_SPEECH_REGION:
        return await transcribe_azure_speech(voice_file_bytes, lang)
    return await transcribe_voice_groq(voice_file_bytes, settings.GROQ_API_KEY)
