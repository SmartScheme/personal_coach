import html
import secrets
from datetime import datetime, timezone

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy import func, select

from app.core.config import settings
from app.core.database import async_session_maker
from app.db.models import User
from app.services.messages import msg

router = Router()

MAX_STUDENTS = 25  # spekdagi B2B tarif: 25 ta shogird


def coach_link(code: str) -> str:
    return f"https://t.me/{settings.BOT_USERNAME}?start=coach_{code}"


async def students_of(session, coach: User):
    return (await session.execute(select(User).where(User.coach_id == coach.tg_id).order_by(User.full_name))).scalars().all()


@router.message(Command("coach"))
async def handle_coach(message: Message):
    async with async_session_maker() as session:
        user = (await session.execute(select(User).where(User.tg_id == message.from_user.id))).scalar_one_or_none()
        if not user:
            await message.answer("/start")
            return
        if not user.is_coach:
            user.is_coach = True
            user.coach_code = secrets.token_urlsafe(6)[:8]
            await session.commit()
        count = (await session.execute(select(func.count()).select_from(User).where(User.coach_id == user.tg_id))).scalar_one()
        text = msg("coach_on", user.lang, link=coach_link(user.coach_code), n=count, max=MAX_STUDENTS)
    await message.answer(text)


@router.message(Command("students"))
async def handle_students(message: Message):
    async with async_session_maker() as session:
        coach = (await session.execute(select(User).where(User.tg_id == message.from_user.id))).scalar_one_or_none()
        if not coach or not coach.is_coach:
            await message.answer(msg("coach_not", coach.lang if coach else "uz"))
            return
        students = await students_of(session, coach)
        lang = coach.lang
        if not students:
            await message.answer(msg("coach_none", lang, link=coach_link(coach.coach_code)))
            return
        now = datetime.now(timezone.utc)
        lines = [msg("coach_header", lang, n=len(students), max=MAX_STUDENTS)]
        for s in students:
            idle = (now - s.streak_last_date).days if s.streak_last_date else None
            status = "—" if idle is None else ("🟢" if idle <= 1 else "🟡" if idle <= 3 else "🔴")
            lines.append(f"{status} {html.escape(str(s.full_name or s.username or s.tg_id))} · 🔥{s.current_streak_days}")
    await message.answer("\n".join(lines))
