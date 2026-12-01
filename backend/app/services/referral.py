"""Do'st taklifi (ikki tomonlama): do'st sozlashni tugatsa — taklif qilganga +3 kun PRO, do'stning o'ziga ham +3 kun (trial ustiga).

Do'st faqat sozlashni (onboarding) tugatganda hisoblanadi: shunchaki /start bosgan yoki chala akkaunt mukofot bermaydi.
Berilgan mukofotlar soni (referral_rewards) alohida saqlanadi — do'st hisobini o'chirsa ham bir xil do'st uchun ikki marta berilmaydi."""
import html
from dataclasses import dataclass
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models import User
from app.services.billing import grant_pro

FRIENDS_PER_REWARD = 1
REWARD_DAYS = 3
MAX_REWARDS = 20  # shortcut: 60 kun bepul PRO dan keyin to'xtaydi — soxta akkaunt fermasini cheklaydi; kerak bo'lsa oshiring

TEXT = {
    "joined": {
        "uz": "🎉 Do'stingiz <b>{name}</b> qo'shildi!",
        "ru": "🎉 Ваш друг <b>{name}</b> присоединился!",
        "en": "🎉 Your friend <b>{name}</b> joined!",
    },
    "rewarded": {
        "uz": "🎁 Do'stingiz <b>{name}</b> qo'shildi — sizga <b>+{days} kun PRO</b>! PRO {date} gacha ochiq. Har yangi do'st = yana {days} kun.",
        "ru": "🎁 Ваш друг <b>{name}</b> присоединился — вам <b>+{days} дня PRO</b>! PRO открыт до {date}. Каждый новый друг = ещё {days} дня.",
        "en": "🎁 Your friend <b>{name}</b> joined — you got <b>+{days} days of PRO</b>! PRO is open until {date}. Every new friend = {days} more days.",
    },
    "invite": {
        "uz": "👥 <b>Do'st taklif qiling — PRO bepul!</b>\nHar bir do'stingiz qo'shilsa (sozlashni tugatsa) sizga <b>+{days} kun PRO</b>, do'stingizga ham <b>+{days} kun</b> sovg'a. Hozirgacha: {n} ta do'st.\n\nSizning havolangiz:\n{link}",
        "ru": "👥 <b>Приглашайте друзей — PRO бесплатно!</b>\nЗа каждого друга (прошедшего настройку) — <b>+{days} дня PRO</b>, и другу тоже <b>+{days} дня</b>. Сейчас: {n}.\n\nВаша ссылка:\n{link}",
        "en": "👥 <b>Invite friends — get PRO free!</b>\nEvery friend who finishes setup = <b>+{days} days of PRO</b> for you and <b>+{days} days</b> for them. So far: {n}.\n\nYour link:\n{link}",
    },
    "share": {
        "uz": "Men AI murabbiy bilan mashq qilyapman 💪 Shaxsiy reja, ovqat kaloriyasi rasmdan — 1 hafta bepul + mendan +3 kun sovg'a. Sen ham sinab ko'r:",
        "ru": "Тренируюсь с AI-тренером 💪 Личный план, калории по фото еды — неделя бесплатно + 3 дня от меня. Попробуй и ты:",
        "en": "I'm training with an AI coach 💪 Personal plan, calories from food photos — 1 week free + 3 days from me. Try it:",
    },
    "invited_by": {
        "uz": "👋 Sizni do'stingiz <b>{name}</b> taklif qildi — sozlashni tugatsangiz, 1 haftalik bepul PRO ustiga yana <b>+3 kun</b> sovg'a 🎁",
        "ru": "👋 Вас пригласил друг <b>{name}</b> — пройдите настройку, и к бесплатной неделе PRO добавится ещё <b>+3 дня</b> 🎁",
        "en": "👋 You were invited by your friend <b>{name}</b> — finish setup and get <b>+3 days</b> on top of the free PRO week 🎁",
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
    return text("invite", user.lang, n=s["friends"], days=REWARD_DAYS, link=s["link"])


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
    if not ref or ref.id == invitee.id:
        return None
    tier = invitee.subscription_tier
    grant_pro(invitee, REWARD_DAYS)  # do'stga ham sovg'a: bir marta (faqat birinchi sozlashda chaqiriladi), referrer limitiga bog'liq emas
    invitee.subscription_tier = tier  # trial bo'lsa trial bo'lib qolsin
    await session.flush()  # invitee.is_onboarded hisobga kirsin
    n = await qualified_count(session, ref.id)
    rewards = ref.referral_rewards or 0
    earned = min(n // FRIENDS_PER_REWARD, MAX_REWARDS)
    if earned > rewards:
        ref.referral_rewards = earned
        grant_pro(ref, REWARD_DAYS * (earned - rewards))
        name = html.escape(invitee.full_name or (f"@{invitee.username}" if invitee.username else "—"))
        return Credit(ref.tg_id, text("rewarded", ref.lang, name=name, days=REWARD_DAYS * (earned - rewards), date=f"{ref.pro_expires_at:%d.%m.%Y}"))
    if rewards >= MAX_REWARDS:
        return None
    name = html.escape(invitee.full_name or (f"@{invitee.username}" if invitee.username else "—"))
    return Credit(ref.tg_id, text("joined", ref.lang, name=name))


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
