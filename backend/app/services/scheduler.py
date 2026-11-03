import asyncio
import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from aiogram.exceptions import TelegramAPIError
from sqlalchemy import select

from app.bot.bot_instance import bot
from app.core.config import settings
from app.core.database import async_session_maker
from app.core.redis import get_redis
from app.db.models import User
from app.services.messages import msg
from app.services.progress import transformation
from app.services.retention_engine import detect_muscle_decay_alerts

log = logging.getLogger(__name__)

# Spetsifikatsiya 10-bo'lim, 4-ilgak: tongda / tushlikda / kechqurun
NUDGES = {
    "08:30": {
        "uz": "🥚 Xayrli tong! Nonushtada oqsilni unutma — tuxum, tvorog. Rasmga olib yubor!",
        "ru": "🥚 Доброе утро! Не забудь белок на завтрак — яйца, творог. Сфоткай и отправь!",
        "en": "🥚 Good morning! Hit your protein at breakfast — eggs, cottage cheese. Snap a photo!",
    },
    "14:30": {
        "uz": "🍽 Tushlik vaqti! Kaloriya nazorati: bugun nima yedingiz? Oshingni rasmga ol.",
        "ru": "🍽 Обед! Контроль калорий: что ел сегодня? Сфоткай тарелку.",
        "en": "🍽 Lunch check! Log your meal so we keep calories on track.",
    },
    "20:30": {
        "uz": "🔥 Oloving o'chmoqda, saqlab qol! Bugun mashq yoki ovqat kirit. Kechki oqsil normasini to'ldir.",
        "ru": "🔥 Твой огонь гаснет — спаси серию! Залогируй тренировку или еду. Добери белок.",
        "en": "🔥 Your streak is at risk — save it! Log a workout or meal and finish your protein.",
    },
}


async def _send(tg_id: int, text: str) -> None:
    try:
        await bot.send_message(tg_id, text)
    except TelegramAPIError as exc:  # foydalanuvchi botni bloklagan bo'lishi mumkin
        log.warning("nudge to %s failed: %s", tg_id, exc)
    await asyncio.sleep(0.05)  # Telegram limiti ~30 xabar/sek


async def _run_slot(slot: str, tz: ZoneInfo) -> None:
    today = datetime.now(tz).date()
    if slot == "09:00":  # Kuch va massa: kreatin eslatmasi
        async with async_session_maker() as session:
            lifters = (await session.execute(select(User).where(User.is_onboarded.is_(True), User.archetype_id == "guts_berserk"))).scalars().all()
        for u in lifters:
            await _send(u.tg_id, msg("creatine", u.lang))
        return
    async with async_session_maker() as session:
        users = (await session.execute(select(User).where(User.is_onboarded.is_(True)))).scalars().all()
    for u in users:
        text = NUDGES[slot].get(u.lang, NUDGES[slot]["uz"])
        if slot == "20:30":
            # Bugun faol bo'lmagan va olovi bor foydalanuvchilarga streak signali
            last = u.streak_last_date.astimezone(tz).date() if u.streak_last_date else None
            if u.current_streak_days > 0 and last != today:
                await _send(u.tg_id, text)
            for alert in detect_muscle_decay_alerts(u, u.lang):
                await _send(u.tg_id, alert)
        else:
            await _send(u.tg_id, text)


async def send_transformation_reports() -> None:
    """Obuna tugashiga ~3 kun qolganda: birinchi va oxirgi skan o'rtasidagi o'zgarish."""
    from datetime import timedelta, timezone

    now = datetime.now(timezone.utc)
    async with async_session_maker() as session:
        users = (
            await session.execute(
                select(User).where(User.is_pro.is_(True), User.pro_expires_at >= now + timedelta(days=2), User.pro_expires_at < now + timedelta(days=3))
            )
        ).scalars().all()
        for u in users:
            ch = await transformation(session, u)
            if not ch:
                continue
            await _send(
                u.tg_id,
                msg("report", u.lang, days=ch["days"], bf1=ch["bf_first"], bf2=ch["bf_last"], dbf=ch["bf_change"],
                    m1=ch["match_first"], m2=ch["match_last"], dm=ch["match_change"]),
            )


async def run_scheduler() -> None:
    """Har daqiqada tekshiradi; Redis NX kaliti bir nechta worker bo'lsa ham xabar ikki marta ketmasligini ta'minlaydi."""
    tz = ZoneInfo(settings.TIMEZONE)
    while True:
        try:
            now = datetime.now(tz)
            slot = now.strftime("%H:%M")
            if slot == "10:00" and await get_redis().set(f"report:{now.date()}", "1", nx=True, ex=86400):
                await send_transformation_reports()
            if slot in NUDGES or slot == "09:00":
                key = f"nudge:{now.date()}:{slot}"
                if await get_redis().set(key, "1", nx=True, ex=7200):
                    await _run_slot(slot, tz)
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("scheduler tick failed")
        await asyncio.sleep(30)
