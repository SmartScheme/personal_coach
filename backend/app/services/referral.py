"""Do'st taklifi: har 3 ta do'st sozlashni tugatsa — taklif qilganga 7 kun PRO.

Do'st faqat sozlashni (onboarding) tugatganda hisoblanadi: shunchaki /start bosgan yoki chala akkaunt mukofot bermaydi.
Berilgan mukofotlar soni (referral_rewards) alohida saqlanadi — do'st hisobini o'chirsa ham bir xil 3 talik uchun ikki marta berilmaydi."""
import html
from dataclasses import dataclass
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models import User
from app.services.billing import grant_pro

FRIENDS_PER_REWARD = 3
REWARD_DAYS = 7
MAX_REWARDS = 8  # shortcut: ~2 oy bepul PRO dan keyin to'xtaydi — soxta akkaunt fermasini cheklaydi; kerak bo'lsa oshiring

TEXT = {
    "joined": {
        "uz": "🎉 Do'stingiz <b>{name}</b> qo'shildi! {n}/{need} — yana {left} ta do'st va sizga <b>7 kun PRO</b> sovg'a.",
        "ru": "🎉 Ваш друг <b>{name}</b> присоединился! {n}/{need} — ещё {left} и вам <b>7 дней PRO</b> в подарок.",
        "en": "🎉 Your friend <b>{name}</b> joined! {n}/{need} — {left} more and you get <b>7 days of PRO</b> free.",
    },
    "rewarded": {
        "uz": "🎁 <b>{need} ta do'st qo'shildi — sizga 7 kun PRO berildi!</b> PRO {date} gacha ochiq. Yana {need} ta do'st = yana 7 kun.",
        "ru": "🎁 <b>{need} друга присоединились — вам 7 дней PRO!</b> PRO открыт до {date}. Ещё {need} друга = ещё 7 дней.",
        "en": "🎁 <b>{need} friends joined — you got 7 days of PRO!</b> PRO is open until {date}. {need} more friends = 7 more days.",
    },
    "invite": {
        "uz": "👥 <b>Do'stlarni taklif qiling — PRO bepul!</b>\nHar {need} ta do'st qo'shilsa (sozlashni tugatsa) sizga <b>7 kun PRO</b>. Hozir: {n}/{need}.\n\nSizning havolangiz:\n{link}",
        "ru": "👥 <b>Приглашайте друзей — PRO бесплатно!</b>\nЗа каждых {need} друзей (прошедших настройку) — <b>7 дней PRO</b>. Сейчас: {n}/{need}.\n\nВаша ссылка:\n{link}",
        "en": "👥 <b>Invite friends — get PRO free!</b>\nEvery {need} friends who finish setup = <b>7 days of PRO</b>. Now: {n}/{need}.\n\nYour link:\n{link}",
    },
    "share": {
        "uz": "Men AI murabbiy bilan mashq qilyapman 💪 Shaxsiy reja, ovqat kaloriyasi rasmdan — 1 hafta bepul. Sen ham sinab ko'r:",
        "ru": "Тренируюсь с AI-тренером 💪 Личный план, калории по фото еды — неделя бесплатно. Попробуй и ты:",
        "en": "I'm training with an AI coach 💪 Personal plan, calories from food photos — 1 week free. Try it:",
    },
    "invited_by": {
        "uz": "👋 Sizni do'stingiz <b>{name}</b> taklif qildi.",
        "ru": "👋 Вас пригласил друг <b>{name}</b>.",
        "en": "👋 You were invited by your friend <b>{name}</b>.",
    },
    "button": {"uz": "📤 Do'stga yuborish", "ru": "📤 Отправить другу", "en": "📤 Send to a friend"},
}


def text(key: str, lang: str, **kw) -> str:
    t = TEXT[key]
    return (t.get(lang) or t["uz"]).format(**kw)


def link_for(user: User) -> str:
    return f"https://t.me/{settings.BOT_USERNAME}?start=ref_{user.id}"


def share_url(user: User) -> str:
    """Telegram'ning "kimga yuborish" oynasi: do'st tanlanadi, matn va havola tayyor."""
    from urllib.parse import quote

    return f"https://t.me/share/url?url={quote(link_for(user), safe='')}&text={quote(text('share', user.lang), safe='')}"


def parse_arg(arg: str) -> Optional[int]:
    """/start ref_<users.id> -> id; boshqa narsa -> None."""
    if arg.startswith("ref_") and arg[4:].isdigit():
        return int(arg[4:])
    return None


async def qualified_count(session: AsyncSession, user_id: int) -> int:
    return (await session.execute(
        select(func.count()).select_from(User).where(User.referred_by == user_id, User.is_onboarded.is_(True))
    )).scalar_one()


def _progress(n: int, rewards: int) -> int:
    return max(0, min(n - rewards * FRIENDS_PER_REWARD, FRIENDS_PER_REWARD))


async def status(session: AsyncSession, user: User) -> dict:
    n = await qualified_count(session, user.id)
    rewards = user.referral_rewards or 0
    return {
        "link": link_for(user),
        "share_url": share_url(user),
        "friends": n,
        "progress": _progress(n, rewards),
        "need": FRIENDS_PER_REWARD,
        "rewards": rewards,
        "reward_days": REWARD_DAYS,
        "maxed": rewards >= MAX_REWARDS,
    }


def share_keyboard(user: User):
    """"Do'stga yuborish" (Telegram ulashish oynasi) + ilovadagi taklif bo'limi."""
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

    rows = [[InlineKeyboardButton(text=text("button", user.lang), url=share_url(user))]]
    if settings.WEBAPP_URL.startswith("https://"):
        rows.append([InlineKeyboardButton(text="🚀 Iron Form AI", web_app=WebAppInfo(url=f"{settings.WEBAPP_URL}/profile#invite"))])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def invite_message(session: AsyncSession, user: User) -> str:
    s = await status(session, user)
    return text("invite", user.lang, n=s["progress"], need=s["need"], link=s["link"])


@dataclass
class Credit:
    referrer_tg: int
    text: str


async def credit_referrer(session: AsyncSession, invitee: User) -> Optional[Credit]:
    """Do'st sozlashni tugatganda, commit'dan oldin chaqiriladi. Taklif qilganga yuboriladigan xabarni qaytaradi.
    Referrer qatori qulflanadi va referral_rewards bilan solishtiriladi: parallel so'rovlar mukofotni ikki marta bermaydi."""
    if not invitee.referred_by:
        return None
    ref = (await session.execute(select(User).where(User.id == invitee.referred_by).with_for_update())).scalar_one_or_none()
    if not ref:
        return None
    await session.flush()  # invitee.is_onboarded hisobga kirsin
    n = await qualified_count(session, ref.id)
    rewards = ref.referral_rewards or 0
    earned = min(n // FRIENDS_PER_REWARD, MAX_REWARDS)
    if earned > rewards:
        ref.referral_rewards = earned
        grant_pro(ref, REWARD_DAYS * (earned - rewards))
        return Credit(ref.tg_id, text("rewarded", ref.lang, need=FRIENDS_PER_REWARD, date=f"{ref.pro_expires_at:%d.%m.%Y}"))
    if rewards >= MAX_REWARDS:
        return None
    p = _progress(n, rewards)
    name = html.escape(invitee.full_name or (f"@{invitee.username}" if invitee.username else "—"))
    return Credit(ref.tg_id, text("joined", ref.lang, name=name, n=p, need=FRIENDS_PER_REWARD, left=FRIENDS_PER_REWARD - p))


async def notify(credit: Optional[Credit]) -> None:
    """Commit'dan keyin yuboriladi; Telegram xatosi foydalanuvchining so'rovini buzmaydi."""
    if not credit:
        return
    import logging

    from app.bot.bot_instance import bot

    try:
        await bot.send_message(credit.referrer_tg, credit.text)
    except Exception as exc:  # bloklangan bot yoki tarmoq xatosi — mukofot allaqachon saqlangan, so'rov buzilmasin
        logging.getLogger(__name__).warning("referral notify to %s failed: %s", credit.referrer_tg, exc)
