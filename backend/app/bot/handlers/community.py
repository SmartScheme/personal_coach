"""Jamoa guruhi: qo'shilganga bir martalik +5 kun PRO, har kuni challenge va kechki "eng faollar" posti."""
import html
import logging
from datetime import date, datetime
from zoneinfo import ZoneInfo
from typing import Optional

from aiogram import F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command
from aiogram.types import ChatMemberUpdated, InlineKeyboardButton, InlineKeyboardMarkup, Message, ReactionTypeEmoji
from sqlalchemy import select

from app.core.config import settings
from app.core.database import async_session_maker
from app.core.redis import get_redis
from app.db.models import User
from app.services.billing import grant_pro
from app.services.card_pay import admin_ids
from app.services.retention_engine import streak_state

log = logging.getLogger(__name__)
router = Router()

GROUP_BONUS_DAYS = 5
WIN_DAYS = 1  # kun challenge'ini bajargan (✅ yozgan) har kimga — kuniga bir marta
IN = {"member", "administrator", "creator", "restricted"}

BONUS = {
    "uz": "🎁 Jamoaga qo'shilganingiz uchun <b>+{d} kun PRO</b> berildi! Guruhda har kuni challenge bor — kuniga bitta, 5 daqiqalik.",
    "ru": "🎁 За вступление в сообщество — <b>+{d} дней PRO</b>! В группе каждый день челлендж — один, на 5 минут.",
    "en": "🎁 Thanks for joining the community — <b>+{d} days of PRO</b>! There's a daily 5-minute challenge in the group.",
}

# Har kuni bittasi (aylanib turadi) — oson, 5–10 daqiqalik, hamma bajara oladigan
CHALLENGES = [
    "💪 <b>30 ta o'tirib-turish</b> (squat). Bajardingizmi — shu postga ✅ yozing!",
    "📸 <b>Bugun 3 mahal ovqatni botda skan qiling.</b> Kechqurun kim bajarganini ko'ramiz — ✅ yozing!",
    "⏱ <b>Plank — 1 daqiqa.</b> Qancha turdingiz? Natijangizni yozing (masalan: 1:10).",
    "💧 <b>2 litr suv.</b> Kechgacha ichib bo'lsangiz — ✅",
    "🏠 <b>10 daqiqalik uy mashqi</b> — botdagi \"Tezkor mashq\". Tugatgan ✅ yozsin!",
    "🍬 <b>Shirinliksiz kun.</b> Shakar, shirin choy, gazli suv — bugun yo'q. Kim bilan? ✅",
    "🚶 <b>8 000 qadam.</b> Kechqurun qadamlaringiz skrinshotini tashlang!",
]


def _group_id() -> int:
    return settings.COMMUNITY_CHAT_ID


def _is_member(status: Optional[str], is_member: Optional[bool]) -> bool:
    return status in IN and (status != "restricted" or bool(is_member))


async def mark_member(tg_id: int, inside: bool) -> Optional[tuple]:
    """Guruhdagi holatini yozadi; birinchi qo'shilishda +5 kun PRO. Bonus berilsa (tg_id, lang) qaytaradi."""
    async with async_session_maker() as session:
        user = (await session.execute(select(User).where(User.tg_id == tg_id).with_for_update())).scalar_one_or_none()
        if not user:
            return None
        prof = dict(user.ai_profile or {})
        prof["in_group"] = inside
        gift = inside and not prof.get("group_bonus")
        if gift:
            prof["group_bonus"] = True  # chiqib-qayta kirib ko'p marta olib bo'lmaydi
            grant_pro(user, GROUP_BONUS_DAYS)
        user.ai_profile = prof
        await session.commit()
        return (user.tg_id, user.lang) if gift else None


async def _gift_message(bot, gift: Optional[tuple]) -> None:
    if not gift:
        return
    tg_id, lang = gift
    try:
        await bot.send_message(tg_id, BONUS.get(lang, BONUS["uz"]).format(d=GROUP_BONUS_DAYS))
    except TelegramAPIError as exc:  # botni bloklagan bo'lishi mumkin
        log.info("group bonus dm to %s failed: %s", tg_id, exc)


@router.my_chat_member()
async def bot_membership(event: ChatMemberUpdated):
    # Guruh ID'sini .env (COMMUNITY_CHAT_ID) ga yozish uchun logga chiqaradi
    log.warning("bot membership changed in chat %s: %s", event.chat.id, event.new_chat_member.status)


@router.chat_member()
async def member_changed(event: ChatMemberUpdated):
    if not _group_id() or event.chat.id != _group_id():
        return
    new, old = event.new_chat_member, event.old_chat_member
    now_in = _is_member(new.status, getattr(new, "is_member", None))
    if now_in == _is_member(old.status, getattr(old, "is_member", None)):
        return
    await _gift_message(event.bot, await mark_member(new.user.id, now_in))


@router.message(Command("groupsync"))
async def group_sync(message: Message):
    """Admin: bot guruhga qo'shilishidan oldin kirganlarni topib, bonusini beradi (qayta ishga tushirsa ham ikki marta bermaydi)."""
    if message.from_user.id not in admin_ids() or not _group_id():
        return
    async with async_session_maker() as session:
        ids = (await session.execute(select(User.tg_id))).scalars().all()
    found = gifted = 0
    for tg_id in ids:
        try:
            m = await message.bot.get_chat_member(_group_id(), tg_id)
        except TelegramAPIError:
            continue
        if _is_member(m.status, getattr(m, "is_member", None)):
            found += 1
            gift = await mark_member(tg_id, True)
            gifted += bool(gift)
            await _gift_message(message.bot, gift)
    await message.answer(f"Guruhda {found} ta foydalanuvchi topildi, {gifted} tasiga +{GROUP_BONUS_DAYS} kun PRO berildi.")


def challenge_for(day: date) -> str:
    return CHALLENGES[day.toordinal() % len(CHALLENGES)]


def _bot_button() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🚀 Iron Form AI", url=f"https://t.me/{settings.BOT_USERNAME}")]])


async def post_daily_challenge(bot, today: date) -> None:
    if _group_id():
        await bot.send_message(_group_id(), f"🔥 <b>KUN CHALLENGE'I</b>\n\n{challenge_for(today)}\n\n🎁 Bajargan har kim ✅ yozsin — <b>+{WIN_DAYS} kun PRO</b> (bot hisobidan).",
                               reply_markup=_bot_button())


def _today() -> date:
    return datetime.now(ZoneInfo(settings.TIMEZONE)).date()


DONE_MARKS = ("✅", "✔", "bajardim", "bajarildi", "qildim", "сделал", "сделала", "done")


def is_done_report(message: Message) -> bool:
    text = (message.text or message.caption or "").lower()
    return any(m in text for m in DONE_MARKS)


async def reward_challenge(tg_id: int, day: date) -> str:
    """'won' — +1 kun PRO berildi; 'again' — bugun allaqachon olgan; 'stranger' — botda yo'q."""
    async with async_session_maker() as session:
        user = (await session.execute(select(User).where(User.tg_id == tg_id).with_for_update())).scalar_one_or_none()
        if not user:
            return "stranger"
        if not await get_redis().set(f"chwin:{day}:{tg_id}", "1", nx=True, ex=3 * 86400):
            return "again"
        grant_pro(user, WIN_DAYS)
        await session.commit()
        return "won"


@router.message(F.chat.func(lambda c: c.id == settings.COMMUNITY_CHAT_ID != 0))
async def group_message(message: Message):
    """Guruhdagi barcha xabarlar shu yerda tugaydi (boshqa handlerlarga o'tmaydi); ✅ — challenge bajarildi."""
    if not message.from_user or message.from_user.is_bot or not is_done_report(message):
        return
    result = await reward_challenge(message.from_user.id, _today())
    try:
        if result == "won":
            await message.react([ReactionTypeEmoji(emoji="🔥")])
            await message.reply(f"🎁 +{WIN_DAYS} kun PRO! Ertaga yangi challenge 💪")
        elif result == "stranger" and await get_redis().set(f"chstranger:{_today()}:{message.from_user.id}", "1", nx=True, ex=86400):
            await message.reply("🎁 Mukofot olish uchun botda ro'yxatdan o'ting — keyingi ✅ dan PRO kunlar yoziladi 👇", reply_markup=_bot_button())
    except TelegramAPIError as exc:
        log.info("challenge reply failed: %s", exc)


def leaderboard_text(rows: list) -> Optional[str]:
    """rows: (ism, olov kunlari, bugun yoqilganmi). Faqat guruh a'zolari — guruhdan tashqaridagilar ismi e'lon qilinmaydi."""
    rows = sorted((r for r in rows if r[1] > 0), key=lambda r: -r[1])[:10]
    if not rows:
        return None
    medals = ["🥇", "🥈", "🥉"]
    lines = [f"{medals[i] if i < 3 else f'{i + 1}.'} {html.escape(name)} — 🔥 {days} kun{' ✅' if today else ''}" for i, (name, days, today) in enumerate(rows)]
    return ("🏆 <b>JAMOA OLOVI — TOP 10</b>\n\n" + "\n".join(lines)
            + "\n\n✅ — bugun ham yoqdi. Ro'yxatga kirish uchun bot orqali olovingizni yoqing: ovqat yozing yoki 10 daqiqa mashq qiling 👇")


async def post_leaderboard(bot) -> None:
    if not _group_id():
        return
    async with async_session_maker() as session:
        users = (await session.execute(select(User).where(User.current_streak_days >= 1))).scalars().all()
    rows = []
    for u in users:
        if (u.ai_profile or {}).get("in_group"):
            st = streak_state(u)
            name = (u.full_name or "").split()
            rows.append((name[0][:20] if name else "—", st["days"], st["today"]))
    text = leaderboard_text(rows)
    if text:
        await bot.send_message(_group_id(), text, reply_markup=_bot_button())
