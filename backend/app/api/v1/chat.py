import json
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field

from app.bot.handlers.onboarding import coach_reply
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.ratelimit import rate_limit
from app.core.redis import get_redis
from app.db.models import User
from app.services.limits import consume_free, limit_text
from app.services.tts import synthesize

router = APIRouter()


class ChatIn(BaseModel):
    text: str = Field(min_length=1, max_length=1000)


@router.get("/history")
async def history(user: User = Depends(get_current_user)):
    """Bot bilan umumiy suhbat tarixi (Redis, oxirgi 20 xabar)."""
    try:
        rows: List[dict] = [json.loads(x) for x in await get_redis().lrange(f"coach:{user.tg_id}", -20, -1)]
    except Exception:
        rows = []
    return {"messages": rows}


@router.post("/send", dependencies=[Depends(rate_limit("coach_chat", 15))])
async def send(body: ChatIn, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Murabbiy javobi; foydalanuvchi so'rasa reja ham o'zgaradi (javobda plan_updated=True)."""
    if not await consume_free(user, "chat"):
        raise HTTPException(status_code=402, detail=limit_text("chat", user.lang))
    before = (dict(user.ai_profile or {}), user.athlete_tier, user.weight_kg)
    reply = await coach_reply(user, body.text.strip(), db, count_free=False)
    return {"reply": reply, "plan_updated": before != (dict(user.ai_profile or {}), user.athlete_tier, user.weight_kg)}


@router.get("/tts", dependencies=[Depends(rate_limit("tts", 40))])
async def tts(text: str = Query(..., min_length=1, max_length=200), user: User = Depends(get_current_user)):
    """Jonli kamera ko'rsatmasini foydalanuvchi tilida ovozga aylantiradi (o'zbekcha neyron ovoz)."""
    try:
        audio = await synthesize(text.strip(), user.lang)
    except Exception:
        raise HTTPException(status_code=503, detail="TTS unavailable")
    return Response(content=audio, media_type="audio/mpeg", headers={"Cache-Control": "private, max-age=86400"})
