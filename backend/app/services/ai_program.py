"""AI shaxsiy haftalik dastur: odamning maqsadi, tajribasi, jihozi, jarohati, kunlari, split tanlovi va skandagi orqada qolgan
mushaklari asosida 170+ mashqlik katalogdan tuziladi. AI javobi qat'iy tekshiriladi (faqat mavjud va ruxsat etilgan mashqlar,
chegaralangan set/takror/dam); yaroqsiz bo'lsa None — shablon dasturlar ishlaydi."""
import logging
import re
from datetime import datetime, timezone
from typing import List, Optional

from pydantic import BaseModel, Field

from app.core.config import settings
from app.services.ai_client import get_ai_client

log = logging.getLogger(__name__)

MIN_SLOTS, MAX_SLOTS = 4, 9
LANG = {"uz": "Uzbek (Latin script)", "ru": "Russian", "en": "English"}


class AISlot(BaseModel):
    exercise_id: str
    sets: int
    reps: str = Field(description="e.g. '6-8', '10-12', '12-15' or '30s' for holds")
    rest_seconds: int


class AIDay(BaseModel):
    name: str = Field(description="Short, energetic day name in the user's language, e.g. 'Ko'krak + tritseps: Kuch'")
    coach_note: str = Field(description="1 short motivating sentence: the focus and the key tip of this day")
    slots: List[AISlot]


class AIProgram(BaseModel):
    title: str = Field(description="Catchy program name in the user's language (max 40 chars)")
    why: str = Field(description="1-2 sentences: why this program fits THIS person (goal, weak muscles, schedule)")
    days: List[AIDay]
    finisher: Optional[str] = None


SYSTEM = """You are an elite strength & physique coach. Build a WEEKLY training program that makes this specific person excited to train —
not a generic beginner template. Rules:
- Use ONLY exercise ids from the catalog given. Each day: {min}-{max} exercises, big compound lifts first, then accessories/isolation.
- Number of days = the person's training days per week. Respect their split preference if given; otherwise pick the best split
  for their days and goal (2-3 days: full body variations; 4: upper/lower; 5-6: push/pull/legs or body-part split).
- Make it rich and varied: different exercise variations across the week (barbell, dumbbell, cable, machine angles); no day repeats another.
- Prioritise the person's lagging muscles (extra sets or an extra exercise) and their goal:
  strength = 3-6 reps for main lifts, longer rest; muscle_gain = 6-12 reps; fat_loss/recomp = 8-15 reps, shorter rest.
- Level: rookie = 3 sets, simpler machines/dumbbells, max 6 exercises; warrior = 3-4 sets; titan = 4-5 sets, heavier compounds.
- Sets 2-6, rest 30-240 seconds, reps like '8-10'. Write day names, coach notes, title and 'why' in {lang}. Be concrete and motivating.
- Language quality matters: use only simple, correct everyday gym words. In Uzbek use exactly these muscle words: ko'krak, yelka, orqa,
  bel, oyoq, son, son orqasi, dumba, boldir, qorin, biseps, tritseps, bilak, trapetsiya. Never invent or guess words. Day name format:
  '<part> — <focus>', e.g. 'Pastki tana — Kuch', 'Yuqori tana — Ko'krak va yelka'. Never mention character, celebrity or brand names."""


def validate(program: AIProgram, allowed_ids: set, days_wanted: int) -> Optional[dict]:
    """AI javobini tozalaydi; yaroqsiz bo'lsa None. Natija ai_profile'ga saqlanadigan oddiy dict."""
    days = []
    for d in program.days[:7]:
        seen, slots = set(), []
        for s in d.slots:
            if s.exercise_id in allowed_ids and s.exercise_id not in seen:
                seen.add(s.exercise_id)
                reps = s.reps.strip() if re.fullmatch(r"\d{1,2}(-\d{1,2})?|\d{1,3}s", s.reps.strip()) else "8-12"
                slots.append({"id": s.exercise_id, "sets": max(2, min(6, s.sets)), "reps": reps, "rest": max(30, min(240, s.rest_seconds))})
        if len(slots) >= MIN_SLOTS:
            days.append({"name": d.name.strip()[:60] or "Mashq kuni", "note": d.coach_note.strip()[:200], "slots": slots[:MAX_SLOTS]})
    if len(days) < max(2, min(days_wanted, 6)) - 1:  # bitta kun tushib qolsa ham qabul; ko'p kun yo'q bo'lsa — yaroqsiz
        return None
    names = [d["name"] for d in days]
    if len(set(names)) != len(names):  # bir xil nomli kunlar "Bugun qaysi kun?" tugmalarini chalkashtiradi
        for i, d in enumerate(days):
            d["name"] = f"{d['name']} {i + 1}"
    return {
        "title": program.title.strip()[:60], "why": program.why.strip()[:300], "finisher": (program.finisher or "").strip()[:120] or None,
        "days": days, "created": datetime.now(timezone.utc).isoformat(),
    }


async def generate(user, pool: list, lagging: List[str], target: str = "athletic") -> Optional[dict]:
    """pool — foydalanuvchiga ruxsat etilgan mashqlar (jihoz, bel, olib tashlanganlar allaqachon hisobga olingan)."""
    p = user.ai_profile or {}
    days_wanted = len(p.get("schedule") or []) or 3
    person = (
        f"Goal: {p.get('goal') or 'recomp'}. Level: {user.athlete_tier.value}. Sex: {p.get('sex', 'male')}. Age: {user.age}. "
        f"Weight: {user.weight_kg} kg. Equipment: {p.get('equipment', 'full_gym')}. Back problems: {p.get('injury') == 'spine'}. "
        f"Training days per week: {days_wanted}. Split preference: {p.get('split') or 'auto'}. "
        f"Target physique: {target}. Lagging muscles from body scan: {', '.join(lagging) or 'unknown'}."
    )
    catalog = "\n".join(f"{e.id}: {e.name_en} [{e.primary_muscle}, {e.equipment}, {'compound' if e.is_compound else 'isolation'}]" for e in pool)
    system = SYSTEM.replace("{min}", str(MIN_SLOTS)).replace("{max}", str(MAX_SLOTS)).replace("{lang}", LANG.get(user.lang, LANG["uz"]))
    resp = await get_ai_client().beta.chat.completions.parse(
        model=settings.AI_CHAT_MODEL,
        temperature=0.7,  # har safar biroz boshqacha — "yangilash" bosilganda zerikarli takror bo'lmasin
        response_format=AIProgram,
        messages=[{"role": "system", "content": system},
                  {"role": "user", "content": person + "\n\nCATALOG (id: name [muscle, equipment, type]):\n" + catalog}],
    )
    parsed = resp.choices[0].message.parsed
    return validate(parsed, {e.id for e in pool}, days_wanted) if parsed else None
