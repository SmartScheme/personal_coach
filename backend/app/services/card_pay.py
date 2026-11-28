"""Humo kartaga to'g'ridan-to'g'ri o'tkazma orqali PRO.

Har buyurtmaga o'ziga xos summa beriladi (PRO_PRICE_UZS + 1..999 so'm), shuning uchun bankdan kelgan "kartaga tushdi" xabaridagi
summa qaysi buyurtmaga tegishli ekanini aniq ko'rsatadi. Tasdiqlash ikki yo'l bilan:
  1) avtomatik — bank xabari (SMS Forwarder / bildirishnoma boti) /payments/card/notify ga uzatiladi, summa mos kelsa PRO yoqiladi;
  2) qo'lda — foydalanuvchi "To'ladim" bosganda admin Telegram'da ✅/❌ tugmasini oladi.
Chek rasmiga ishonib PRO berilmaydi: soxta chekni yasash oson, pul kelganini faqat bank xabari yoki admin tasdiqlaydi."""
import random
import re
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models import PaymentOrder, User
from app.services.billing import grant_pro, price_uzs

ORDER_TTL = timedelta(hours=3)  # shu vaqt ichida o'tkazilgan pul buyurtmaga bog'lanadi
OPEN_STATES = ("pending", "claimed")

# 69 037 | 69 037,00 | 69037.00 | 69,037.00 (+ UZS / so'm / сум atrofida)
_AMOUNT = re.compile(r"(?<![\d*])(\d{1,3}(?:[   .,]\d{3})+|\d{4,9})(?:[.,](\d{2}))?(?!\d)")
_CURRENCY = re.compile(r"uzs|so['ʻ‘’`]?m|сум|sum\b", re.I)
_DEBIT = re.compile(r"spisan|списан|oplata|оплат|pokupk|покупк|chiqim|xarid|снят|перевод с карты|otkaz|отказ|отмен", re.I)


def card_enabled() -> bool:
    return bool(settings.HUMO_CARD_NUMBER)


def admin_ids() -> List[int]:
    return [int(x) for x in re.findall(r"\d+", settings.ADMIN_TG_IDS or "")]


def parse_credit_amounts(text: str) -> List[int]:
    """Bank xabaridagi kirim summalari (so'mda). Chiqim/xarid xabarlari e'tiborsiz qoldiriladi."""
    if not text or _DEBIT.search(text) or not _CURRENCY.search(text):
        return []
    out = []
    for whole, _frac in _AMOUNT.findall(text):
        digits = re.sub(r"\D", "", whole)
        if digits and 1000 <= int(digits) <= 100_000_000:
            out.append(int(digits))
    return out


WEEK_MAX_UZS = 20000  # bundan kichik summa — haftalik reja (alohida ustun shart emas: summa rejani bildiradi)


def order_days(order: PaymentOrder) -> int:
    return settings.PRO_WEEK_DAYS if order.amount_tiyin < WEEK_MAX_UZS * 100 else settings.PRO_DAYS


async def create_order(db: AsyncSession, user: User, plan: str = "month") -> PaymentOrder:
    """Foydalanuvchining shu rejadagi ochiq buyurtmasi bo'lsa — o'sha, aks holda yangi o'ziga xos summa bilan."""
    since = datetime.now(timezone.utc) - ORDER_TTL
    rows = (await db.execute(
        select(PaymentOrder).where(PaymentOrder.provider == "card", PaymentOrder.state.in_(OPEN_STATES), PaymentOrder.created_at >= since)
    )).scalars().all()
    week = plan == "week"
    mine = next((o for o in rows if o.user_id == user.id), None)
    if mine and ((order_days(mine) == settings.PRO_WEEK_DAYS) == week or mine.state != "pending"):
        return mine  # "To'ladim" bosilgan buyurtma hech qachon almashtirilmaydi
    if mine:
        mine.state = "cancelled"  # boshqa rejaga o'tdi — eski to'lanmagan buyurtma yopiladi
    used = {o.amount_tiyin for o in rows}
    base = settings.PRO_WEEK_PRICE_UZS if week else price_uzs(user)  # haftalik 9 900; oylik: chegirmada 49 000, aks holda 67 000
    free = [t for t in range(1, 1000) if (base + t) * 100 not in used]
    if not free:
        raise RuntimeError("no free unique amount")
    order = PaymentOrder(user_id=user.id, provider="card", amount_tiyin=(base + random.choice(free)) * 100,
                         created_at=datetime.now(timezone.utc))
    db.add(order)
    await db.flush()
    return order


async def confirm(db: AsyncSession, order: PaymentOrder) -> Optional[User]:
    """Buyurtmani to'langan deb belgilaydi va PRO beradi (bir marta). Qaytaradi: foydalanuvchi yoki None."""
    if order.state not in OPEN_STATES:
        return None
    user = (await db.execute(select(User).where(User.id == order.user_id).with_for_update())).scalar_one_or_none() if order.user_id else None
    order.state = "paid"
    if user:
        grant_pro(user, order_days(order))
    return user


async def match_notification(db: AsyncSession, text: str) -> List[PaymentOrder]:
    """Bank xabaridagi summaga mos ochiq buyurtmalarni tasdiqlaydi (har summa — ko'pi bilan bitta buyurtma)."""
    amounts = parse_credit_amounts(text)
    if not amounts:
        return []
    since = datetime.now(timezone.utc) - ORDER_TTL
    rows = (await db.execute(
        select(PaymentOrder).where(PaymentOrder.provider == "card", PaymentOrder.state.in_(OPEN_STATES), PaymentOrder.created_at >= since,
                                   PaymentOrder.amount_tiyin.in_([a * 100 for a in amounts])).with_for_update()
    )).scalars().all()
    done = []
    for o in rows:
        await confirm(db, o)
        done.append(o)
    return done
