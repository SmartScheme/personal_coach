from datetime import datetime, timedelta, timezone

from aiogram import F, Router
from aiogram.types import LabeledPrice, Message, PreCheckoutQuery
from aiogram.filters import Command
from sqlalchemy import select

from app.core.config import settings
from app.core.database import async_session_maker
from app.db.models import SubscriptionTier, User

router = Router()


@router.message(Command("pro"))
async def handle_pro(message: Message):
    """Telegram Stars orqali PRO obuna invoice'ini yuboradi"""
    await message.answer_invoice(
        title="Peak PRO",
        description=f"{settings.PRO_DAYS} kunlik PRO obuna",
        payload=f"pro:{message.from_user.id}",
        provider_token="",
        currency="XTR",
        prices=[LabeledPrice(label="PRO", amount=settings.PRO_STARS_PRICE)],
    )


@router.pre_checkout_query()
async def handle_pre_checkout(query: PreCheckoutQuery):
    # Faqat o'zi uchun (payload tg_id bilan mos) va to'g'ri summa
    ok = query.invoice_payload == f"pro:{query.from_user.id}" and query.total_amount == settings.PRO_STARS_PRICE
    await query.answer(ok=ok, error_message=None if ok else "Invalid invoice")


@router.message(F.successful_payment)
async def handle_successful_payment(message: Message):
    """To'lov tasdiqlangach PRO yoqiladi; muddat mavjud obunaga qo'shiladi (qayta to'lov kunni yo'qotmaydi)"""
    async with async_session_maker() as session:
        user = (await session.execute(select(User).where(User.tg_id == message.from_user.id))).scalar_one_or_none()
        if not user:
            return
        now = datetime.now(timezone.utc)
        base = user.pro_expires_at if user.pro_expires_at and user.pro_expires_at > now else now
        user.pro_expires_at = base + timedelta(days=settings.PRO_DAYS)
        user.is_pro = True
        user.subscription_tier = SubscriptionTier.PRO
        await session.commit()
    await message.answer("⭐️ PRO faollashtirildi! Cheksiz reja ochildi.")
