"""Ilhom (inspiration) -> maqsad: matn (personaj/mashhur sportchi) yoki namuna rasm -> eng yaqin tana turi + urg'u mushaklari."""
import base64
from io import BytesIO
from typing import List, Optional

from pydantic import BaseModel, Field

from app.core.config import settings
from app.services.ai_client import get_ai_client
from app.services.programs import ALL_MUSCLES, PROGRAMS


class GoalResult(BaseModel):
    archetype_id: str = Field(description="Eng yaqin tana turi id'si (ro'yxatdan)")
    focus_muscles: List[str] = Field(description="Namunadagi eng ajralib turgan 2-4 mushak (ro'yxatdan)")
    summary: str = Field(description="Foydalanuvchi tilida 1-2 gap: qanday ko'rinish maqsad qilindi va nimaga urg'u beriladi")


async def infer_goal(text: Optional[str], image: Optional[BytesIO], lang: str = "uz") -> GoalResult:
    """Rasm RAM'da qoladi va saqlanmaydi. Rasmdagi odamni aniqlamaymiz — faqat tana tuzilishini tasvirlaymiz."""
    system = (
        "You map a user's inspiration to a realistic fitness goal. Pick the single closest physique type id from: "
        f"{list(PROGRAMS)} (descriptions: toji_fushiguro=lean athletic V-taper; guts_berserk=heavy strength & mass; "
        "baki_hanma=functional fighter; cbum_classic=classic bodybuilding aesthetics, wide shoulders, small waist; "
        "fight_club=shredded lean; athletic_hourglass=female athletic hourglass, glutes/shoulders; toned_lean=female toned slim). "
        f"Pick focus_muscles ONLY from {list(ALL_MUSCLES)}. "
        "If the user names a fictional character, athlete or public figure in text, use general knowledge of their build. "
        "If a photo is given, NEVER identify the person; describe only the visible build (muscle proportions, leanness). "
        "Be realistic and encouraging; no extreme or unsafe goals. "
        f"Write summary strictly in language '{lang}'."
    )
    parts: list = [{"type": "text", "text": (text or "").strip()[:500] or "Use the photo as my target look."}]
    if image is not None:
        b64 = base64.b64encode(image.getvalue()).decode()
        parts.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}", "detail": "low"}})
    resp = await get_ai_client().beta.chat.completions.parse(
        model=settings.AI_VISION_MODEL if image is not None else settings.AI_CHAT_MODEL,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": parts}],
        response_format=GoalResult,
        temperature=0.3,
    )
    res = resp.choices[0].message.parsed
    if res is None:
        raise ValueError("no goal")
    if res.archetype_id not in PROGRAMS:
        res.archetype_id = "cbum_classic"
    res.focus_muscles = [m for m in dict.fromkeys(res.focus_muscles) if m in ALL_MUSCLES][:4]
    res.summary = res.summary[:400]
    return res


def apply_goal(user, goal: GoalResult, text: str, from_photo: bool) -> None:
    """Natijani foydalanuvchiga yozadi (JSONB uchun yangi dict biriktiriladi)."""
    user.archetype_id = goal.archetype_id
    user.ai_profile = {
        **(user.ai_profile or {}),
        "inspiration": {"text": text[:200] or None, "from_photo": from_photo, "focus_muscles": goal.focus_muscles, "summary": goal.summary},
    }
