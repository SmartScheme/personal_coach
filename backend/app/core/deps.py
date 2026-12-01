import json
import time
from datetime import datetime, timezone
from typing import Optional

from fastapi import Depends, Header, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.security import validate_telegram_init_data
from app.core.timeutil import valid_tz
from app.db.models import User

INIT_DATA_MAX_AGE_SEC = 24 * 3600


async def lock_user(db: AsyncSession, user: User) -> User:
    """Foydalanuvchi qatorini qulflaydi (parallel so'rovlarda XP/streak/boss/paywall poygasidan himoya)."""
    return (
        await db.execute(select(User).where(User.id == user.id).with_for_update().execution_options(populate_existing=True))
    ).scalar_one()


def pro_active(user: User) -> bool:
    """PRO faqat muddati tugamagan bo'lsa amal qiladi (muddat yo'q = cheksiz/qo'lda berilgan)."""
    return user.is_pro and (user.pro_expires_at is None or user.pro_expires_at > datetime.now(timezone.utc))


async def get_current_user(
    x_telegram_init_data: Optional[str] = Header(None),
    x_timezone: Optional[str] = Header(None, max_length=64),
    tg_id: Optional[int] = Query(None, description="Faqat ENVIRONMENT=development da ishlaydi"),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Telegram initData (HMAC) orqali foydalanuvchini aniqlaydi. Boshqa birovning tg_id'sini yuborib bo'lmaydi."""
    if x_telegram_init_data:
        data = validate_telegram_init_data(x_telegram_init_data, settings.TELEGRAM_BOT_TOKEN)
        if not data:
            raise HTTPException(status_code=401, detail="Invalid initData")
        try:
            fresh = time.time() - int(data.get("auth_date", 0)) <= INIT_DATA_MAX_AGE_SEC
            uid = int(json.loads(data["user"])["id"])
        except (KeyError, ValueError, TypeError):
            raise HTTPException(status_code=401, detail="Malformed initData")
        if not fresh:
            raise HTTPException(status_code=401, detail="initData expired")
    elif settings.ENVIRONMENT == "development" and settings.DEV_AUTH_BYPASS and tg_id is not None:
        uid = tg_id
    else:
        raise HTTPException(status_code=401, detail="Missing X-Telegram-Init-Data")

    user = (await db.execute(select(User).where(User.tg_id == uid))).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found. Send /start to the bot first.")
    # Telefon vaqt zonasi (Mini App har so'rovda yuboradi): eslatmalar va "bugun" shu bo'yicha; faqat o'zgarganda yoziladi
    tz = valid_tz(x_timezone)
    if tz and tz != user.timezone:
        user.timezone = tz
        await db.commit()
    await _mark_seen(user.id)
    return user


async def _mark_seen(user_id: int) -> None:
    """Ilova ochilgan vaqt (Redis, 40 kun) — eslatmalar "dietasi" uchun: ilovani ochib turgan odam faol hisoblanadi."""
    from app.core.redis import get_redis

    try:
        await get_redis().set(f"seen:{user_id}", str(int(time.time())), ex=40 * 86400)
    except Exception:  # Redis ishlamasa ham so'rov to'xtamasin
        pass
